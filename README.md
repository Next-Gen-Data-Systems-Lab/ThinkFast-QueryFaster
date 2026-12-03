# ThinkFast-QueryFaster

Some queries need every matching article in a collection, such as "French comedy films of the 1960s". There are two ways to answer them with a language model on a GPU:

- **Scan:** a decision model reads every article and says yes or no.
- **Agent:** an LLM searches the collection with a shell and search indexes, and decides which articles match.

This project measures what each costs in GPU time, where inside the inference engine that time goes, and how many matches each finds.

![The agent costs about a tenth of the scan; at its default cut-off the scan finds more matches](docs/figures/headline.svg)

## In short

- **With reasoning, the agent costs about a tenth of the scan and finds as many matches for the same number of answers.**
  - Cost: 21 to 26 GPU-seconds per query with 12 searches at a time, against 255 for the scan with 32 requests at a time. At equal concurrency, for BM25, the scan costs 12 times as much at 12 at a time and 15 times at 32.
  - Recall: the agent recalls 52.5 to 60.8% of the listed matches with 8 to 9 answers per query. When the scan answers the same number of articles per query, taking its highest-scored ones, it recalls 51.8 to 61.0%.
  - At its default cut-off the scan recalls 72%, but it then answers 37.5 articles per query on average (median 8, one query 1,328).
- **Without reasoning, the agent is cheaper still but finds fewer matches.** It costs 3.4 to 7.4 GPU-seconds and recalls 41 to 53%. At the same number of answers the scan recalls 9 to 16 points more.
- **The agent's cost is almost all writing.** With reasoning, output is 18% of the tokens the GPU computes but 86% of its GPU time. The GPU writes one token per request per pass, but reads thousands of input tokens in one pass.
- **The agent is cheap on GPU time, not fast.** Run alone it costs 135 GPU-seconds, and the scan only 2.9 times more. With 12 at a time, a search still takes 246 to 297 seconds, about as long as the scan's 256 seconds per query.
- **The agent and the scan miss different matches.** With reasoning and a search index, the scan's answers on just the articles the agent's searches returned recall 55.4 to 61.3%, close to the agent's 56.5 to 60.8%. Taking either one's answers recalls 68.5 to 72.1% with 11 to 12 answers per query.
- **Vector search needs a one-time index that costs almost as much as a scan.**
  - Embedding the collection took 190 seconds of GPU time (wall time on an otherwise idle GPU, so an upper bound). Over 100 queries that is 1.9 GPU-seconds each; for a single query it is close to the scan's 255.
  - Embedding the agent's search queries takes at most 0.2 seconds per query.
  - Neither is in the agent's costs above.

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
2. **Time every forward pass on the GPU itself.** A forward pass, or pass, is one run of the model through all its layers for every request the engine is serving at that moment. In a pass, each request either reads a chunk of its input or writes one token of its reply. A plugin (`thinkfast/passes.py`) puts CUDA events between the parts of each pass. It records who was in the pass and how many tokens each request read or wrote. Recording slows the engine by 0.57%.
3. **Label every token with what the agent was doing.** Input is labelled by its position in the prompt: instructions, tool output, the agent's own last reply, or recomputed conversation. Output is reasoning if unconstrained, an action if constrained to the JSON schema, and discarded if the reply could not be parsed.
4. **Split shared passes fairly.** A pass serves about 11 requests at once. Each pays an equal share of the pass's fixed cost plus the cost it adds, following the rule of [StepSplit](https://arxiv.org/abs/2611.13802) (arXiv:2611.13802, not re-verified).
5. **Check the records against independent sources.** All 172,629 passes of five check runs match vLLM's own per-pass log. Every request's token counts match what the client received, and the per-request totals match vLLM's request timers.

| Item       | Value                                                                                                                                                                                                                                              |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Task       | Find every matching article. CRUMB film and book queries; 100 result queries with 8.3 listed matches each, 47 more to choose settings.                                                                                                             |
| Collection | 10,000 whole Wikipedia articles: all 1,120 listed matches of the 147 queries, plus 8,880 others. Matches are denser than in Wikipedia as a whole. |
| Agent      | Qwen3.5-9B with a shell alone, or with BM25, vector search or both. Reasoning on and off. 12 searches at a time, three repeats, replies of at most 8,192 tokens.                                                                                   |
| Scan       | One request per article, 32 at a time: `Does this article match the query "<query>"?`. JEV-9B (Qwen3.5-9B with a trained adapter), and Qwen3.5-9B as a zero-shot reference. An article is an answer when the probability of yes is at least 0.5. |
| Cost       | GPU-seconds per query at steady state (while all searches are live), excluding model loading, index building, and the embedding model that serves vector search (not instrumented). |
| Settings   | Chosen on the 47 practice queries: the reply limit, the prompts, the decision model (JEV-9B over Kev-9B) and the scan's concurrency. |
## Results

### Why the agent's cost is almost all writing

![Output is about 1% of the agent's tokens but 86% of its GPU time](docs/figures/tokens-against-time.svg)

- **Writing is limited by memory.** Every pass must read the model's 15.9 GB of weights, however few tokens it produces.
  - At the H200's 4.8 TB/s that read alone takes at least 3.3 ms. Measured, a pass has a fixed cost of about 5 ms. What makes up the other 1.7 ms was not broken down; that would need a kernel profile.
  - With about 11 searches sharing a pass, each output token costs 0.95 ms.
- **Reading is limited by arithmetic.** Thousands of input tokens share one pass, so each costs about 0.034 ms. Cached input needs no pass at all.
- **So one output token costs as much as 28 input tokens.** With reasoning, output is 1.2% of all prompt and output tokens, or 18% of the tokens the GPU computes once cached input is left out. Either way, counting tokens ranks the agent's costs in the wrong order.

### What the cache does

vLLM keeps the keys and values of recent prompts in GPU memory. When a prompt starts with the same tokens as an earlier one, those tokens come from this cache and need no pass. vLLM reports how many tokens each request took from the cache, and the pass records agree with that count for every request.

- **The agent reuses its own conversation.** At every step it sends its whole conversation again, and the cache avoids computing what the previous step already computed. With reasoning, 1.62 million of the 1.72 million prompt tokens per query come from the cache.
- **The scan has nothing to reuse within a query.** Each article is read once, so its cache never hits: zero cached tokens in both scans, with the cache on for the Qwen3.5-9B scan.
- **So neither plan pays twice for the same work, and both pay for every token they compute.** Without the cache, the agent would compute its conversation again at every step. At 0.034 ms per token that would add roughly 55 GPU-seconds per query and more than double its cost. That figure is arithmetic, not measured.
- **The cache reuses only whole blocks of 576 tokens.** The last, partly filled block of each prompt is computed again at the next step, about 300 tokens per step. The agent's first prompt (273 to 412 tokens) is shorter than a block, so the instructions are never shared between searches.
- **The cache held up at 12 searches at a time.** No request was pushed out of memory, and 0.5% of steps found part of their conversation evicted. More searches at once or less memory would evict more and raise the agent's cost. The cache was not checked in the 32-at-a-time runs.
- **The scan could reuse work across queries, but this was not tested.** The article comes before the question in the scan's prompt, so stored keys and values would let later queries skip reading it again. For all 10,000 articles that is 8.4 million tokens at 32 KB each, about 275 GB, twice the H200's memory. The comparison assumes each query arrives on its own.

### Where the agent's GPU time goes

![Most of the agent's GPU time goes to writing, not to reading](docs/figures/gpu-by-activity.svg)

- **With reasoning, the agent's thinking takes 70% of its GPU time:** 15 to 17 of its 21 to 26 GPU-seconds per query. The search tools matter far less. The four setups differ by at most 4.5 GPU-seconds per query.
- **Without reasoning, 43% of the GPU time goes to replies that are never used.** In 1.2% of replies the model keeps writing until it hits the 8,192-token limit. The reply is cut off before its action is complete, so no tool runs and every token in it is wasted. One such reply costs more than an average whole search, so this share depends on how many happen in a repeat. It ranges from 11% to 76%.
  - The 8,192-token limit is a setting, chosen on the practice queries because a 1,024-token limit cut off long commands. A lower limit, or stopping a reply that repeats itself, would shrink this waste. Neither was tested.
- **Sub-agents take a large share once a search index is available.** With reasoning, they take 5% of the GPU time with the shell alone and 14 to 28% with an index. Without reasoning, 1% and 40 to 52%.
- **Two smaller costs come from how vLLM works:**
  - **Recomputing part of the conversation (2 to 3% with reasoning, 4 to 7% without).** vLLM caches a conversation in blocks of 576 tokens and reuses only full blocks. At each step, the tokens in the last, partly filled block are computed again, about half a block on average.
  - **One extra pass per reply (0.2 to 0.5%).** After a reply's last token, vLLM runs the model once more for that reply, and the output of that pass is not used.

### Where the time goes inside the inference engine

![Where the agent's GPU time goes inside the inference engine](docs/figures/engine.svg)

- **86% of the agent's GPU time is in passes that only write output,** over all runs. In these passes about 11 searches each produce one token.
  - This is a different measure from the 86% spent writing with reasoning, above. That one counts writing wherever it happens, including passes that also read input.
- **Inside such a pass, 91% is the model's layers.** Scoring all 248,320 vocabulary words takes 6%, mostly reading the 2 GB output matrix. The structured-output mask costs 0.1%.
- **With reasoning, a written token's GPU time is split almost evenly between two memory reads:**

  - **Its share of the fixed cost per pass (48%):** about 5 ms per pass, shared by every request in it. This includes reading the weights.
  - **Its context (44%):** reading its conversation's cached keys and values, 10 ns per token of context. Reading them at the H200's full bandwidth would take 6.8 ns.
  - **The rest (8%)** is work the pass does for each request.

  This split comes from a three-constant model fitted to 4.1 million passes, not from timing the kernels. It predicts a pass's duration within 1.4 to 2.9%.
- **The CPU is never the bottleneck for the agent.** The engine loop spends 2.8 ms per pass while the GPU spends 8.5 ms, and the GPU sits idle 0.1 to 0.2% of the time.
- **The forward pass is timed as one piece.** Splitting it by layer type (attention, linear attention, feed-forward) would need a kernel profile, which was not run.

### How sharing the GPU changes the comparison

![Run alone, the agent loses most of its advantage](docs/figures/batching.svg)

A pass carries a **batch**: the requests the engine is serving at that moment. vLLM rebuilds the batch before every pass. A request joins when its prompt arrives and leaves when its reply ends.

"At a time" is how many searches, or scan requests, run at once. The batch is a little smaller than that, because a search waiting for a tool has no request in the engine.

| At a time | Agent: GPU-s per query | Agent: requests per pass | Scan: GPU-s per query | Scan: tokens per pass |
| --------- | ---------------------- | ------------------------ | --------------------- | --------------------- |
| 1         | 135                    | 1.0                      | 393                   | 834                   |
| 12        | 23                     | 11.1                     | 267                   | 3,332                 |
| 32        | 17                     | 31.0                     | 255                   | 7,377                 |

The agent here is BM25 with reasoning, and the scan is JEV-9B.

- **A pass costs about 5 ms however little is in it,** mostly because it must read all the weights. A pass where one request writes one token takes 6.0 ms. A pass where 12 requests each write one token takes 11.0 ms.
- **The agent writes one token per pass, so it needs other requests to share that cost.** Its GPU time per written token falls from 5.8 ms alone to 0.9 ms at 12 at a time and 0.6 ms at 32. Its cost per query falls 8-fold from 1 to 32 at a time.
- **The scan fills a pass on its own.** One article, about 830 tokens, is read in a single pass, so even alone the fixed cost is spread over many tokens. Alone it costs 54% more than at 32 at a time. That extra is taken to come from the CPU issuing small passes too slowly, which was inferred, not tested.
- **Sharing makes each search cheaper on the GPU but slower to finish.** A search takes 155 seconds alone, 268 at 12 at a time and 448 at 32.
- **So the two plans can only be compared at a stated concurrency.** At equal concurrency, the agent is 2.9 times cheaper than the scan alone, 12 times at 12 at a time, and 15 times at 32. The break-even collection size is about 660 to 3,400 articles, depending on concurrency. That assumes the agent's cost and recall do not change with the size of the collection, which was not tested, since only one size was run.

### Where the agent loses recall

![With an index and no reasoning, the agent records matches before seeing their text](docs/figures/recall-lost.svg)

Each listed match is placed in the first group that holds it, using the step log (`thinkfast/lost.py`). The grouping rests on what the agent and its sub-agents were shown:

- **Body shown:** at least one line of the article's text appeared in shell output. A line counts if its first 60 characters appear there and no other article has that line. One line is enough, for example a single `grep` hit, so "shown" does not mean the agent read the whole article.
- **Only id or title shown:** the article's id appeared in output, but none of its text did. This covers a search result line (score and title), a file name from `grep -l`, or a title from `head -1`.
- **Returned, never shown:** a search returned it below the 20 lines shown, and it appeared nowhere else.
- **Never returned or shown.**

Recorded matches are split by timing: recorded after some body text had been shown, or recorded before any was shown. Steps are logged in the order they ran, sub-agents included.

The numbers below are for the setups with a search index. Each is a share of the listed matches.

- **With reasoning, the agent records 35 to 39% of its matches before seeing their text.** It records 56.5 to 60.8%: 35 to 39 points after body text was shown, and 21 to 22 points before any was shown.
- **With reasoning, 34 to 42% of what it misses had its text shown and was left out.** Of the 39 to 44 points it misses:
  - 15 to 17 points had body text shown and were not recorded.
  - 8 to 14 points were shown only as an id or title.
  - 2 to 3 points were returned below the 20 lines shown and never shown.
  - 12 to 16 points were never returned or shown.
- **Without reasoning, the agent records 86 to 91% of its matches before seeing their text.** It records 49 to 53%, of which 42 to 48 points were recorded before any body text was shown. Another 20 to 23 points were shown only as an id or title and left out. Body text was shown for 2 to 3 points it left out.
  - This holds with an index only. With the shell alone and no reasoning, more matches were recorded after body text was shown (23 points) than before (18).
- **These groups do not say why a match was left out.** A match shown only by its title may have been judged from the title and rejected. A match whose text was shown may have been rejected, or not followed up. Whether the agent or CRUMB's label is right for these matches was not checked.
- **The text check can miss text.** For 122 of the 831 listed articles, only one or two lines are long enough and unique enough to check, so text shown from them is less likely to be detected.
- **Recall must be compared at the same number of answers.** At its default cut-off of 0.5, the scan answers 37.5 articles per query on average (median 8, one query 1,328). The agent answers 8 to 9 with reasoning and 11 to 17 without. Giving the scan the agent's number of answers on each query, taking its highest-scored articles:
  - With reasoning, the scan recalls 51.8 to 61.0%, against the agent's 52.5 to 60.8%. Within each setup the two are 0.2 to 1.7 points apart.
  - Without reasoning, the scan recalls 9 to 16 points more than the agent.
  - Recall rises with more answers. The tables also report a lower cut-off, set on the practice queries to keep 95% of their matches. There the scan recalls 93% with 290 answers per query.
- **The agent and JEV-9B find different matches.** The scan scored every article, so its answers can be applied to just the articles the agent's searches returned.
  - With reasoning, that recalls about as much as the agent alone. By setup: BM25 55.4% against the agent's 57.1%, vector 56.0% against 60.8%, both 61.3% against 56.5%.
  - Without reasoning, it recalls 9 to 13 points more than the agent.
  - Taking either one's answers recalls 68.5 to 72.1%, against 72.1% for the full scan. With reasoning that takes 11 to 12 answers per query.
  - Running JEV-9B on the 71 to 132 articles returned per query would add about 1.8 to 3.4 GPU-seconds. This combination is worked out from the scan's answers and was not run as one system.

### The cost model

The GPU time of one query can be written as a sum of a few terms, each tied to one cost inside the engine. The symbols are defined in the table below. Values are for the runs with reasoning, at 12 searches at a time.

$$C_{\text{scan}} = N \cdot L \cdot g_{\text{scan}}$$

$$C_{\text{agent}} = \underbrace{T_{\text{in}} \cdot g_{\text{in}}}_{\text{reading}} + \underbrace{T_{\text{out}} \cdot \left( \frac{f}{n} + a + c \cdot K \right)}_{\text{writing}}$$

| Symbol            | Meaning                                                                         | Value         | Source                           |
| ----------------- | ------------------------------------------------------------------------------- | ------------- | -------------------------------- |
| $N$               | articles in the collection                                                      | 10,000        | data                             |
| $L$               | tokens in one scan prompt (article and question), mean                          | 839           | measured                         |
| $g_{\text{scan}}$ | GPU time per scan input token                                                   | 30.5 µs       | measured mean                    |
| $T_{\text{in}}$   | input tokens the agent computes per query (tokens served from the cache excluded) | 92,988      | measured                         |
| $g_{\text{in}}$   | GPU time per computed agent input token                                         | 0.035 ms      | measured mean                    |
| $T_{\text{out}}$  | output tokens the agent writes per query                                        | 20,957        | measured                         |
| $f$               | fixed time of a pass, mostly reading the model weights once                     | 5.0 ms        | fitted                           |
| $n$               | requests in a pass, mean                                                        | 11.1          | measured                         |
| $a$               | time a pass spends on each request in it, apart from its context                | 0.07 ms       | fitted                           |
| $c$               | time to read one token of a request's cached context                            | 10 ns         | fitted                           |
| $K$               | context length of a request when it writes a token, mean                        | 43,500 tokens | measured                         |

**Scan.** Every token costs about the same, because the scan's passes are full of input and the GPU is limited by arithmetic. The fixed time of its passes is only 3% of the total. So $C_{\text{scan}} = 10{,}000 \times 839 \times 30.5\ \mu\text{s} = 255$ GPU-seconds, as measured. Since $g_{\text{scan}}$ is the scan's own mean, this formula restates the measurement rather than testing it. What it shows is that the scan's cost grows in proportion to the size of the collection.

**Agent, reading.** $92{,}988 \times 0.035\ \text{ms} = 3.2$ GPU-seconds.

**Agent, writing.** Each output token needs one pass of its own. The term in brackets is the GPU time of one output token, made of three parts:

- $f/n = 5.0 / 11.1 = 0.45$ ms: every pass reads the weights once, and the $n$ requests in it share that time.
- $a = 0.07$ ms: the work the pass does for this request.
- $c \cdot K = 10\ \text{ns} \times 43{,}500 = 0.43$ ms: reading this request's cached keys and values, one entry for every earlier token of its conversation.

That is 0.95 ms per output token, and $20{,}957 \times 0.95\ \text{ms} = 19.9$ GPU-seconds.

**Total.** $3.2 + 19.9 = 23.1$ GPU-seconds, against 23.2 measured (mean of the four setups at full load).

**How the constants were obtained.** $f$, $a$ and $c$ come from a least-squares fit of the duration of the agent's passes that only write: duration $= f + a \cdot n + c \cdot$ (total context of the requests in the pass).

**What the agreement shows.** Most inputs ($n$, $K$, $T_{\text{in}}$, $T_{\text{out}}$, $g_{\text{in}}$) are measured on the same runs, so 23.1 against 23.2 is close to an in-sample check. Two tests use data the fit did not see:

- **Across repeats.** Constants fitted on one repeat predict another repeat's passes within 1.7 to 4.1%, and its total within 2.1%.
- **Across concurrency.** The same constants give the cost of one output token for BM25 with reasoning at other concurrencies:
  - At 32 at a time ($n = 31$, $K = 37{,}216$): 0.60 ms predicted, 0.603 ms measured.
  - Alone ($n = 1$, $K = 36{,}684$): 5.44 ms predicted, 5.80 ms measured, so the model is 6% low.

All numbers are in [docs/analysis/2026-11-28-breakdown-tables.md](docs/analysis/2026-11-28-breakdown-tables.md).

## Limits

- One model family, one GPU, one engine version and one collection size.
- Three repeats per agent setup. The README gives means. The tables give each repeat and 95% intervals, and some differences between setups fall within the spread of the repeats: vector with reasoning recalls 56.6 to 63.9% across repeats.
- The equal-concurrency runs are one run each, with one agent setup; the scans among them use 5 queries.
- The vector setups' embedding model (Qwen3-Embedding-8B) shares the GPU but was not instrumented, so its cost is known only as wall time.
  - Building the index: 189 to 190 seconds per run, with nothing else working on the GPU.
  - Each search step, including the query's embedding: a median of 21 to 25 ms, at most 0.2 seconds per query in total.
  - Its passes may also slow the agent's passes slightly; this was not measured.
- Two causes are inferred, not tested:
  - vLLM's CUDA-graph size limit is taken to explain the cost of the scan's small passes.
  - JEV-9B's unmerged adapter is taken to explain why it is 26% slower than the base model. At the base model's speed the scan would cost 203 GPU-seconds instead of 255, which would shrink the agent's advantage by a fifth.
- A pass's time is split among its requests by one rule: an equal share of the fixed cost, plus the cost each request adds. Shares by activity depend on this rule, and no other rule was tried.
- Recall is measured against CRUMB's lists, which are incomplete, so precision is not reported.
- The engine is timed per part of a forward pass, not per kernel or layer.

## How this fits earlier work

- [Splitwise](https://arxiv.org/abs/2311.18677) (ISCA 2024) found that prompt processing is compute-bound and token generation memory-bound. This study measures both per pass, for agents.
- A [study of coding agents](https://arxiv.org/abs/2604.22750) finds that input tokens drive an agent's cost. Counting all tokens, including cached input, this agent agrees (98.8% input). So it does counting only the tokens the GPU computes (82% input). By GPU time it is the opposite.
- [The Reasoning Tax](https://arxiv.org/abs/2608.26235) (TPCTC 2026) reports that internal thinking often dominates inference spend. Here it is 70% of the GPU time.
- [Harness-1](https://arxiv.org/abs/2606.02373) scores the evidence a search agent finds separately from what it reports. The same gap appears here.
