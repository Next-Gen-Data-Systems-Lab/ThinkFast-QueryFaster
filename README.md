# ThinkFast-QueryFaster

Some queries need every matching article in a collection, such as "French comedy films of the 1960s". There are two ways to answer them with a language model on a GPU:

- **Scan:** a decision model reads every article and says yes or no.
- **Agent:** an LLM searches the collection with a shell and search indexes, and decides which articles match.

This project measures what each costs in GPU time, where inside the inference engine that time goes, and how many matches each finds.

![The agent is about 10 times cheaper than the scan and finds fewer matches](docs/figures/headline.svg)

## In short

- **The agent is 10 to 12 times cheaper than the scan** (21 to 26 against 255 GPU-seconds per query) **but finds fewer matches** (52 to 61% against 72%).
- **The agent's cost is almost all writing.** Output is 1.2% of its tokens but 86% of its GPU time, because the GPU produces output one token per step but reads input thousands of tokens at a time.
- **The agent is only cheap when many searches share the GPU.** Run alone, it costs 135 GPU-seconds and the scan only 2.9 times more.
- **The agent finds most matches and then drops them.** Its searches return 73 to 81% of the matches; its final answers keep 56 to 61%.

## How it was measured

```mermaid
flowchart LR
    Q["100 queries<br/>10,000 Wikipedia articles"] --> S["Scan<br/>JEV-9B judges every article"]
    Q --> A["Agent<br/>Qwen3.5-9B with a shell,<br/>BM25 and vector search"]
    S --> E
    A --> E
    A --> L["Agent's step log<br/>actions and tool output"]
    subgraph E["vLLM on one H200 GPU"]
        P["Plugin times every forward pass<br/>on the GPU with CUDA events"]
    end
    P --> R["Pass records<br/>which requests, how many tokens,<br/>how long on the GPU"]
    R --> J["Join by request id<br/>label every token: reasoning,<br/>action, tool output, ..."]
    L --> J
    J --> D["Split shared passes<br/>equal share of the fixed cost<br/>plus each request's own cost"]
    D --> T["GPU time per query,<br/>by activity"]
```

1. **Run both plans on the same engine and GPU.** vLLM 0.33.0 on one H200, the same 9B base model for both.
2. **Time every forward pass on the GPU itself.** A plugin (`thinkfast/passes.py`) puts CUDA events between the parts of each pass. It records who was in the pass and how many tokens each request read or wrote. Recording slows the engine by 0.57%.
3. **Label every token with what the agent was doing.** Input is labelled by its position in the prompt: instructions, tool output, the agent's own last reply, or recomputed conversation. Output is reasoning if unconstrained, an action if constrained to the JSON schema, and discarded if the reply could not be parsed.
4. **Split shared passes fairly.** A pass serves about 11 requests at once. Each pays an equal share of the pass's fixed cost plus the cost it adds, following the rule [StepSplit](https://arxiv.org/abs/2611.13802) uses to split a pass's energy between its requests, applied here to GPU time.
5. **Check the records against independent sources.** All 172,629 passes of five check runs match vLLM's own per-pass log. Every request's token counts match what the client received, and the per-request totals match vLLM's request timers.

| Item | Value |
| --- | --- |
| Task | Find every matching article. CRUMB film and book queries; 100 result queries with 8.3 listed matches each, 47 more to choose settings. |
| Collection | 10,000 whole Wikipedia articles. |
| Agent | Qwen3.5-9B with a shell alone, or with BM25, vector search or both. Reasoning on and off. 12 searches at a time, three repeats, replies of at most 8,192 tokens. |
| Scan | One request per article, 32 at a time: `Does this article match the query "<query>"?`. JEV-9B (Qwen3.5-9B with a trained adapter), and Qwen3.5-9B as a zero-shot reference. An article is an answer when the probability of yes is at least 0.5. |
| Cost | GPU-seconds per query at steady state (while all searches are live), excluding model loading and index building. |

## Results

### Why the agent's cost is almost all writing

![Output is about 1% of the agent's tokens but 86% of its GPU time](docs/figures/tokens-against-time.svg)

- **Writing is limited by memory.** Every pass must read the model's 15.9 GB of weights, about 5 ms, however few tokens it produces. With about 11 searches sharing a pass, each output token costs 0.95 ms.
- **Reading is limited by arithmetic.** Thousands of input tokens share one pass, so each costs about 0.034 ms. Cached input needs no pass at all.
- **So one output token costs as much as 28 input tokens.** Counting tokens ranks the agent's costs in the wrong order.

### Where the agent's GPU time goes

![Most of the agent's GPU time goes to writing, not to reading](docs/figures/gpu-by-activity.svg)

- **With reasoning, reasoning alone is 70% of the GPU time.** Choosing a better index changes the cost by at most 4.5 GPU-seconds; reasoning adds 15 to 17.
- **Without reasoning, 43% of the GPU time is thrown away.** It goes to the 1.2% of replies that run to the 8,192-token limit and cannot be parsed. One such reply costs more than a whole average search, so this share swings from 11% to 76% between repeats.
- **Smaller costs follow simple rules.** The cache reuses whole blocks of 576 tokens, so each step recomputes about half a block (2 to 3% of GPU time). vLLM runs one extra pass after every reply (0.2%).

### Where the time goes inside the inference engine

![Where the agent's GPU time goes inside the inference engine](docs/figures/engine.svg)

- **86% of the agent's GPU time is in passes that only write output.** In these passes about 11 searches each produce one token.
- **Inside such a pass, 91% is the model's layers.** Scoring all 248,320 vocabulary words takes 6%, mostly reading the 2 GB output matrix. The structured-output mask costs 0.1%.
- **The layers' time is split almost evenly between two memory reads:**
  - **Fixed cost per pass (48%):** reading the weights, about 5 ms per pass shared by every request in it.
  - **Context (44%):** each request reading its conversation's cached keys and values, 10 ns per token of context.

  This split comes from a three-constant model fitted to 4.1 million passes, not from timing the kernels. It predicts a pass's duration within 1.4 to 2.9%.
- **The CPU is never the bottleneck for the agent.** The engine loop spends 2.8 ms per pass while the GPU spends 8.5 ms, and the GPU sits idle 0.1 to 0.2% of the time.
- **The forward pass is timed as one piece.** Splitting it by layer type (attention, linear attention, feed-forward) would need a kernel profile, which was not run.

### How batching changes the comparison

![Run alone, the agent loses most of its advantage](docs/figures/batching.svg)

- **The agent needs company to be cheap.** Alone, every output token pays a pass's whole fixed cost (5.8 ms instead of 0.9 ms). The agent costs 8 times more at 1 at a time than at 32.
- **The scan barely cares.** Its passes are already full of input at 12 at a time. Alone, it costs 54% more, because small passes are held up by the CPU issuing work rather than by the GPU.
- **So the two plans can only be compared at a stated concurrency.** The break-even collection size is about 660 to 3,400 articles depending on concurrency, assuming the agent's cost does not grow with the collection.

### Where the agent loses recall

![The agent's searches find the matches; its answers drop many of them](docs/figures/recall-lost.svg)

- **The agent's searches already return as many matches as the scan finds,** but 12 to 24 percentage points are lost when the agent decides which retrieved articles are matches.
- **That judging step is the job a decision model does.** Running JEV-9B over the 71 to 132 articles the agent retrieves would cost 1.8 to 3.4 GPU-seconds; this combination was not run.

### The cost model in one line each

- **Scan:** articles × tokens per article × 30.5 µs per input token. This gives 255 GPU-seconds, as measured.
- **Agent:** input tokens × 0.035 ms, plus output tokens × (5.0 ms ÷ requests per pass + 0.07 ms + 10 ns × context length). This gives 23.1 against the measured 23.2 GPU-seconds per search.

All numbers are in [docs/analysis/2026-11-28-breakdown-tables.md](docs/analysis/2026-11-28-breakdown-tables.md).

## Limits

- One model family, one GPU, one engine version and one collection size.
- The equal-concurrency runs are one run each, with one agent setup; the scans among them use 5 queries.
- Two causes are inferred, not tested. vLLM's CUDA-graph size limit is taken to explain the cost of the scan's small passes. JEV-9B's unmerged adapter is taken to explain why it is 26% slower than the base model.
- Recall is measured against CRUMB's lists, which are incomplete, so precision is not reported.
- The engine is timed per part of a forward pass, not per kernel or layer.

## How this fits earlier work

- [Splitwise](https://arxiv.org/abs/2311.18677) (ISCA 2024) found that prompt computation is compute-intensive and token generation memory-intensive. This study measures both per pass, for agents.
- A [study of coding agents](https://arxiv.org/abs/2604.22750) on SWE-bench Verified finds that input tokens drive an agent's cost. By tokens this agent agrees (98.8% input); by GPU time it is the opposite.
- [The Reasoning Tax](https://arxiv.org/abs/2608.26235) (accepted at TPCTC 2026) reports that internal thinking often dominates inference spend. Here it is 70% of the GPU time.
- [Harness-1](https://arxiv.org/abs/2606.02373) trains a search agent whose harness keeps the candidates it finds apart from the set it curates, and reports the curated set's recall. Here the two are compared: the agent's searches return more matches than it records.

## Setup

```bash
pixi install          # laptop: analysis, figures and unit tests
pixi install -e gpu   # Linux with CUDA: vLLM and the runs
pixi run test
```

## Running

`jobs/run_job.sh` starts the servers, runs the unit tests and then the stages; `jobs/gpu_job.sub` submits it to HTCondor. Each stage is one of:

```bash
python -m thinkfast.run search   --name <run> --split eval --queries 100 --concurrency 12 [--thinking] [--indexes bm25 vector]
python -m thinkfast.run decide   --name <run> --split eval --queries 100 --concurrency 32 --model jev|qwen
python -m thinkfast.run classify --name <run> --split eval --queries 5 --concurrency 32 --docs data/collection/check_docs.txt [--thinking]
```

Each run writes its settings, per-step records and pass records to `results/`.

| Job on one H200 | Wall-clock time |
| --- | --- |
| Two agent setups, reasoning off and on, 100 queries | 1.8 to 2.4 h |
| JEV-9B scan, 100 queries | 7.2 h |
| Qwen3.5-9B scan, 100 queries | 5.7 h |
| One-article check, 5 queries, 300 articles | 11 min |
| BM25 agent at 1 at a time, reasoning off and on, 100 queries | 5.0 h |

## Analysis

```bash
pixi run python -m thinkfast.breakdown --agents rec_r1 rec_r2 rec_r3 \
    --scans rec_jev rec_qwen --classify rec --cutoff-from practice2 \
    --levels match_c1_jev match_c12_jev match_c1:search_bm25 match_c32:search_bm25 \
    > docs/analysis/2026-11-28-breakdown-tables.md                          # the tables, about 3 minutes
pixi run python -m thinkfast.figures docs/analysis/2026-11-28-breakdown-tables.md docs/figures   # the figures
pixi run python -m thinkfast.check_passes 2026 rec_r1:search_bm25          # pass records against vLLM's own counts
pixi run python -m thinkfast.overhead 2026 classify ovh1_1on,ovh1_3on ovh1_2off,ovh1_4off
```

## Documents

- [Research plan](docs/design/2026-11-20-research-plan.md): the design and every decision, with its reason.
- [Breakdown tables](docs/analysis/2026-11-28-breakdown-tables.md): every number above.
- `paper/main.tex`: the write-up, with the cost model.
