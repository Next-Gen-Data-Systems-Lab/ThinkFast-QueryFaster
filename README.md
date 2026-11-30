# ThinkFast-QueryFaster

Some queries need every matching article in a collection. This project measures the GPU time an LLM search agent spends on such a query, where inside the inference engine that time goes, and how it compares with a decision model that reads every article.

## What was run

| Item                   | Value                                                                                                                                                                                                                                                                                                             |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Task                   | Find every article that matches a query. CRUMB film and book queries.                                                                                                                                                                                                                                             |
| Collection             | 10,000 whole Wikipedia articles.                                                                                                                                                                                                                                                                                  |
| Queries                | 100 result queries with 831 listed matches (8.3 per query). 47 other queries were used to choose settings.                                                                                                                                                                                                        |
| Agent                  | Qwen3.5-9B with a shell, alone or with BM25 search, vector search, or both. Reasoning off and on. Three repeats, 12 searches at a time.                                                                                                                                                                           |
| Agent sampling         | The model card's values: temperature 0.7, top-p 0.8, top-k 20 with reasoning off; 1.0, 0.95, 20 with reasoning on. No fixed seed, hence the repeats. Replies are at most 8,192 tokens.                                                                                                                            |
| Scan                   | One request per article, 32 at a time, asking `Does this article match the query "<query>"?`. JEV-9B (Qwen3.5-9B with a trained adapter) and Qwen3.5-9B itself as a reference. Nothing is sampled: the probability of yes is read from the model's scores, and an article is an answer when it is at least 0.5. |
| Equal-concurrency runs | JEV-9B scan at 1 and 12 at a time (5 queries each); BM25 agent with reasoning at 1 and 32 at a time (100 queries, one run each).                                                                                                                                                                                  |
| Engine, hardware       | vLLM 0.33.0 on one H200. Every forward pass is recorded inside the engine (`thinkfast/passes.py`); recording slows the engine by 0.57%.                                                                                                                                                                         |
| Cost                   | GPU-seconds per query, excluding model loading and index building.                                                                                                                                                                                                                                                |

Agent costs are at steady state, that is, while all of a run's searches are live. A run's last few searches share the GPU with fewer others and would otherwise inflate the number.

## Results

### Cost and recall

| System                       | GPU-s per query | Elapsed s per query | Recall | Articles answered per query |
| ---------------------------- | --------------- | ------------------- | ------ | --------------------------- |
| JEV-9B scan                  | 255.4           | 256                 | 0.721  | 37.5                        |
| Qwen3.5-9B scan              | 202.9           | 203                 | 0.679  | 16.7                        |
| Agent, reasoning on: shell   | 25.6            | 297                 | 0.525  | 8.6                         |
| Agent, reasoning on: BM25    | 22.9            | 268                 | 0.571  | 8.3                         |
| Agent, reasoning on: vector  | 23.1            | 274                 | 0.608  | 9.1                         |
| Agent, reasoning on: both    | 21.1            | 246                 | 0.565  | 8.2                         |
| Agent, reasoning off: shell  | 7.4             | 81                  | 0.410  | 10.8                        |
| Agent, reasoning off: BM25   | 4.2             | 38                  | 0.492  | 17.2                        |
| Agent, reasoning off: vector | 3.4             | 30                  | 0.530  | 17.3                        |
| Agent, reasoning off: both   | 3.4             | 34                  | 0.513  | 17.2                        |

- **With reasoning, the agent costs 10 to 12 times less GPU time than the JEV-9B scan and finds fewer matches** (recall 0.53 to 0.61 against 0.72).
- **It is cheaper because it reads few articles, not because it is fast.** Judging one given article costs the agent's model 37.5 ms without reasoning and 233.4 ms with it, against 25.5 ms for JEV-9B.
- **The agent loses matches it has seen.** Its index searches return 0.73 to 0.83 of the listed matches; its final answers hold 0.49 to 0.61.
- **An index adds recall at no extra cost.** With reasoning, mean recall is 0.04 to 0.08 higher with an index than with the shell alone.
- **The scan answers far more articles:** 37.5 per query for 8.3 listed matches. With a cut-off that keeps 95% of the practice queries' matches instead of 0.5, JEV-9B reaches 0.93 recall with 290 answers per query.
- **JEV-9B's scan is 26% slower than the Qwen3.5-9B scan** on almost the same number of tokens. JEV-9B is the same model with an adapter that the server applies on every pass. The scan was not rerun with the adapter merged into the weights, so the adapter as the cause is inferred.

### Where the agent's GPU time goes

| Reasoning | Tokens: cached / new input / output | GPU time: input / reasoning / tool calls / discarded replies |
| --------- | ----------------------------------- | ------------------------------------------------------------ |
| on        | 93.4% / 5.4% / 1.2%                 | 14.0% / 69.9% / 13.0% / 2.9%                                 |
| off       | 88.0% / 10.5% / 1.5%                | 20.6% / 0% / 35.7% / 43.2%                                   |

- **Output is 1.2% of the tokens and 86% of the GPU time.** Cached input needs no forward pass, so counting tokens says little about cost.
- **Without reasoning, 34 to 48% of the GPU time is thrown away.** It goes to the 1.2% of replies that run to the 8,192-token limit and are not carried out. The share varies from 11% to 76% between repeats.
- **Two smaller costs follow simple rules.** The cache keeps whole blocks of 576 tokens, so each step recomputes half a block on average (2 to 3% of the GPU time). vLLM runs one extra pass after the last token of every reply (0.2%).
- **Sub-agents** do 5 to 28% of the work with reasoning, depending on the setup.

### What a forward pass costs

- **Generating is bound by memory.** A pass that only generates tokens for n requests takes about 5.0 ms + n × (0.07 ms + 9.6 ns × context tokens). The fixed 5.0 ms is 1.4 to 1.6 times the 3.31 ms needed to read the weights once; the context cost is 1.3 to 1.5 times the time to read one token's keys and values.
- **Reading input is bound by computation.** In a full scan pass an input token costs 24 to 30 microseconds, 1.7 to 2.2 times the H200's arithmetic limit.
- **So an output token costs about 28 input tokens at this load:** 0.95 ms against about 0.03 ms. Of the 0.95 ms, 0.46 ms is the pass's fixed cost shared among 11 requests and 0.42 ms is the request's own context. The ratio falls with larger batches and shorter contexts.
- **Checks.** The formula predicts a pass's duration within 1.4 to 2.9%, and within 1.7 to 4.1% with another repeat's constants. It reproduces the cost of a search (23.1 against 23.2 GPU-s). At other concurrency it predicts the BM25 agent's cost per output token within 2% at 32 at a time and 5.4% too low at 1.

### Where the agent's elapsed time goes

With reasoning, a search takes 246 to 297 s at 12 at a time. Output tokens take 82% of it, since each waits for one pass (10.6 ms). Waiting behind other searches' input takes 8.8% and tools 5.9%.

### Same number of requests at a time

Batching changes both costs, so both systems were also run at equal concurrency (JEV-9B scan; BM25 agent with reasoning).

| Requests at a time | Scan, GPU-s per query | Agent, GPU-s per query | Scan ÷ agent | Scan, elapsed s | Agent, elapsed s |
| ------------------ | --------------------- | ---------------------- | ------------- | --------------- | ---------------- |
| 1                  | 392.8                 | 135.0                  | 2.9           | 442             | 155              |
| 12                 | 266.9                 | 22.9                   | 12            | 268             | 268              |
| 32                 | 255.4                 | 16.9                   | 15            | 256             | 448              |

- **The agent depends on batching far more than the scan.** Alone, every output token pays its pass's whole fixed cost: 5.80 ms against 0.905 ms at 12. The agent costs about 8 times more at 1 than at 32; the scan costs 54% more.
- **The agent at 1 is one run with a wide spread.** 135.0 GPU-s is the mean of 100 searches, with a 95% interval of 110 to 165, so the ratio is 2.4 to 3.6.
- **The scan gains little beyond 12 at a time.** A pass then already holds 3,332 tokens, and it can never hold more than 8,192, about nine articles.
- **Without batching the scan is held back by the CPU.** A pass of up to 256 tokens takes 17.6 ms and one of 513 to 2,048 tokens about 50 ms, however little it holds, and 91% of the passes hold at most 2,048 tokens. The engine's own timer shows the CPU needs that long to issue the pass. vLLM replays a recorded CUDA graph only for passes of up to 512 tokens, which fits the jump at 513; this cause is read from its source and was not tested by changing the limit.
- **Elapsed time goes the other way for the agent:** a search is fastest alone.

### Break-even collection size

The scan's cost grows with the collection; the agent's is assumed not to. The two cost the same at (agent GPU-s) ÷ (scan GPU-s per article): 830 to 1,000 articles for the main runs, and 3,400, 860 and 660 articles at 1, 12 and 32 requests at a time. Below that size the scan is cheaper. Only one collection size was measured.

The numbers are in [docs/analysis/2026-11-28-breakdown-tables.md](docs/analysis/2026-11-28-breakdown-tables.md).

## How this fits earlier work

- **Two regimes.** [Splitwise](https://arxiv.org/abs/2311.18677) (ISCA 2024) describes the prompt phase as compute-intensive and token generation as memory-bound. This study measures both per pass.
- **Generation above the memory floor.** A [2026 preprint](https://arxiv.org/abs/2605.30571) finds that generation for one request on an H100 reaches 27% of its memory floor and points to CPU-side launch cost. Here a one-request pass takes 5.5 ms before any context cost, about 60% of the floor; vLLM replays a CUDA graph for these passes.
- **Tokens against cost.** A [study of coding agents](https://arxiv.org/abs/2604.22750) finds that input tokens, not output tokens, drive an agent's cost. By tokens this agent agrees (98.8% input); by GPU time it is the opposite, because cached input needs no pass.
- **Reasoning.** [The Reasoning Tax](https://arxiv.org/abs/2608.26235) (TPCTC 2026) reports that inference spend is often dominated by internal thinking. Here reasoning is 70% of the GPU time.
- **Seen but not reported.** [Harness-1](https://arxiv.org/abs/2606.02373) (preprint) scores the evidence a search agent finds separately from the evidence it selects for its final output. The same gap appears here.
- **Adapter cost does not match.** A [2026 preprint](https://arxiv.org/abs/2609.04526) reports that serving an adapter unmerged costs 5.6% on input, in one run of a different setup. The 26% here is much larger and is not explained.

## Limits

- One model family, one GPU, one engine version, one collection size.
- The equal-concurrency runs are one run each, with one agent setup; the scans among them use 5 queries.
- Two causes are inferred, not tested: the CUDA graph limit behind the scan's small-pass cost, and the adapter behind JEV-9B's 26%.
- The break-even sizes assume the agent's cost does not grow with the collection.

## Setup

```bash
pixi install          # laptop: analysis and unit tests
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

| Job on one H200                                              | Wall-clock time |
| ------------------------------------------------------------ | --------------- |
| Two agent setups, reasoning off and on, 100 queries          | 1.8 to 2.4 h    |
| JEV-9B scan, 100 queries                                     | 7.2 h           |
| Qwen3.5-9B scan, 100 queries                                 | 5.7 h           |
| One-article check, 5 queries, 300 articles                   | 11 min          |
| BM25 agent at 1 at a time, reasoning off and on, 100 queries | 5.0 h           |

## Analysis

```bash
pixi run python -m thinkfast.breakdown --agents rec_r1 rec_r2 rec_r3 \
    --scans rec_jev rec_qwen --classify rec --cutoff-from practice2 \
    --levels match_c1_jev match_c12_jev match_c1:search_bm25 match_c32:search_bm25   # the tables
pixi run python -m thinkfast.check_passes 2026 rec_r1:search_bm25      # pass records against vLLM's own counts
pixi run python -m thinkfast.overhead 2026 classify ovh1_1on,ovh1_3on ovh1_2off,ovh1_4off
```

## Documents

- [Research plan](docs/design/2026-11-20-research-plan.md): the design and every decision, with its reason.
- [Breakdown tables](docs/analysis/2026-11-28-breakdown-tables.md): the current results.
- `paper/main.tex`: the write-up, with the cost model.
- [Earlier report](docs/analysis/2026-11-26-analysis-report.md) and [cost model](docs/analysis/2026-11-26-cost-model.md): the runs of 2026-11-25, made before passes were recorded. Their scan recall uses a different cut-off (0.95 recall on the practice queries), so it does not match the table above. The code that produced them was removed; `results/rec.code-081cd0f2161b.tgz` holds it.
