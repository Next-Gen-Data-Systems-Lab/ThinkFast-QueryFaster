# ThinkFast-QueryFaster

ThinkFast-QueryFaster measures the GPU cost and recall of finding every article that matches a query such as “French comedy films of the 1960s.” An exhaustive scan scores every article. A search agent uses shell commands, BM25, vector search, or a combination of these tools to decide which articles to return.

## Whole-article evaluation

The evaluation used 100 CRUMB film and book queries over 10,000 Wikipedia articles on one H200 running vLLM 0.33.0. The scans scored one query at a time with up to 32 article requests in flight. The Qwen3.5-9B agents ran with reasoning enabled and up to 12 searches in flight. Each index contained one entry per whole article.

| Plan | Run | Model GPU-s per query | Listed recall | Mean answers per query |
| --- | --- | ---: | ---: | ---: |
| JEV-9B scan | `rec_jev` | 255.4 | 72.1% | 37.5 |
| Qwen3.5-9B scan | `rec_qwen` | 202.9 | 67.9% | 16.7 |
| Shell agent | `rec_r1_search_on` | 25.8 | 48.7% | 5.3 |
| BM25 agent | `wa_r1_search_bm25_on` | 27.0 | 53.1% | 7.5 |
| Vector agent | `wa_r1_search_vector_on` | 25.1 | 59.6% | 8.8 |
| BM25 and vector agent | `wa_r1_search_both_on` | 24.0 | 59.6% | 8.5 |
| Vector agent with JEV-9B reranking | `wrr_r1_search_vector_jev_on` | 23.8 | 62.8% | 7.9 |

The table uses the first completed run of each agent configuration and every answer it recorded, including the partial outputs of two BM25 searches that hit the step limit. The scans return every article scoring at least 0.5. Listed recall averages the fraction of CRUMB-listed matches recovered per query. CRUMB's match lists are incomplete.

The four agents without reranking used 24–27 model GPU-seconds per query. The two scans used 203–255 and recovered a larger share of listed matches. Reranking includes the model GPU time spent judging vector results inside the agent. Its 3.2-point recall gain over the Vector agent in the runs shown has a paired 95% interval of −3.1 to +9.5 points.

Model GPU-seconds per query are the sum of CUDA-event timings for the run divided by 100. The measure includes the run's tail and excludes model loading, index construction and embedding. The separate whole-article index build kept the GPU busy for about 194 seconds, or 1.9 seconds per query over 100 queries. On a 1,000-article sample, grouping 10 or 100 available queries by article reduced JEV-9B scan GPU time by factors of 2.6 and 3.0 through prefix-cache reuse.

The local report is at `paper/main.pdf` in workspaces that have the manuscript artifacts. See the [research plan](docs/design/2026-11-20-research-plan.md) for workload construction, model revisions and run settings.

## Reproduce the analysis

Install the local environment from the lockfile and inspect the command-line interface from the repository root.

```sh
pixi install --frozen
pixi run --frozen python -m thinkfast.run --help
```

With the prepared collection at `data/collection/` and the CRUMB query labels at `data/crumb/queries.jsonl`, print per-query recall and answer counts for the saved Shell run.

```sh
pixi run --frozen python -m thinkfast.run report --name rec_r1_search_on
```

`pixi run --frozen python -m thinkfast.run build` rebuilds the collection from the prepared `data/crumb/docs.parquet` and `data/crumb/queries.jsonl` inputs. The dataset files are stored outside Git.

The GPU job uses the Linux CUDA environment and expects local copies of `data/` and `tests/`. The submit file selects the CHTC H200 GPU Lab nodes, and the job script provisions the model servers and records the run settings. See [the HTCondor submit file](jobs/gpu_job.sub) and [the job runner](jobs/run_job.sh).

The checkout includes selected run settings, per-query summaries and agent answers. Recomputing the full comparison requires the local run archive with per-article scores, step logs and GPU pass traces. See [the results inventory](results/README.md).

## Earlier experiments

The sections below record the chunk-based retrieval experiments, the reasoning-disabled runs, matched-answer comparisons and the fitted cost diagnostics. They use different run settings or summaries from the whole-article table above. The full scans and controlled cache experiment also inform the current evaluation.

### How it was measured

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
4. **Split shared passes.** A pass serves about 11 requests at once. The local attribution rule gives each request an equal share of the fitted fixed cost plus a share based on its token work. The full-run total counts each measured pass once.
5. **Check the records against independent sources.** All 172,629 passes of five check runs match vLLM's own per-pass log. Every request's token counts match what the client received, and the per-request totals match vLLM's request timers.

| Item        | Value |
| ----------- | ----- |
| Task        | Find every matching article. CRUMB film and book queries; 100 result queries with 8.3 listed matches each, 47 more to choose settings. |
| Gold lists  | CRUMB grades each listed match 2 or 1. All count as matches: 592 of grade 2 and 239 of grade 1 over the result queries. Counting grade 2 only gives the same conclusions (tables below). |
| Collection  | 10,000 whole Wikipedia articles: all 1,120 listed matches of the 147 queries, plus 8,880 articles drawn at random from CRUMB's other articles. Matches are denser than in Wikipedia as a whole, and most other articles are off-topic, which makes keyword search easier. |
| Agent       | Qwen3.5-9B with a shell alone, or with BM25, vector search or both. Reasoning on and off. 12 searches at a time, three repeats, replies of at most 8,192 tokens. Its server gets 78% of GPU memory, leaving room for the embedding model. |
| Scan        | One request per article, 32 at a time: `Does this article match the query "<query>"?`. JEV-9B (Qwen3.5-9B with a trained adapter), and Qwen3.5-9B zero-shot. An article is an answer when the probability of yes is at least 0.5. The scan's server gets 90% of GPU memory. |
| Cost        | GPU-seconds per query. **As run:** the run's GPU time divided by its queries. **At full load:** every pass's fixed cost is charged as if the pass held as many requests as an average pass did while all 12 searches were still running. This removes the cost of the run's tail, when few searches remain and passes are nearly empty. It is a counterfactual, and the scan, whose passes are full throughout, is not re-rated. Both exclude model loading, index building and the embedding model; the last two are measured separately (see "In short"). |
| Settings    | Chosen on the 47 practice queries: the reply limit, the prompts, the decision model (JEV-9B over Kev-9B) and the scan's concurrency. |

### Why the agent's cost is almost all writing

![Output is about 1% of the agent's tokens but 86% of its GPU time](docs/figures/tokens-against-time.svg)

- **Writing is limited by memory.** Every pass must read the model's 15.9 GB of weights, however few tokens it produces.
  - At the H200's 4.8 TB/s that read alone takes at least 3.3 ms. The fitted fixed cost of a pass is about 5 ms. What makes up the other 1.7 ms was not broken down; that would need a kernel profile.
  - With about 11 searches sharing a pass, each output token costs 0.95 ms.
- **Reading is limited by arithmetic.** Thousands of input tokens share one pass, so each costs about 0.035 ms. Cached input needs no pass at all.
- **So one output token costs as much as 27 input tokens.** With reasoning, output is 1.2% of all prompt and output tokens, or 18% of the tokens the GPU computes once cached input is left out. Either way, counting tokens ranks the agent's costs in the wrong order.

### What the cache does

vLLM keeps the keys and values of recent prompts in GPU memory. When a prompt starts with the same tokens as an earlier one, those tokens come from this cache and need no pass. vLLM reports how many tokens each request took from the cache, and the pass records agree with that count for every request.

- **The agent reuses its own conversation.** At every step it sends its whole conversation again, and the cache avoids computing what the previous step already computed. With reasoning, 1.62 million of the 1.72 million prompt tokens per query come from the cache.
- **The scan has nothing to reuse within a query.** Each article is read once, and the prompts share only a few tokens before the article, far less than one 576-token block. The cache was on in both scans (vLLM's default for JEV-9B) and took zero of their 839 million prompt tokens. The same article returns in the next query, but by then one query's 8.4 million tokens have passed through a cache that holds 3.0 million.
- **So neither plan pays twice for the same work, and both pay for every token they compute.** Without the cache, the agent would compute its conversation again at every step. At 0.035 ms per token that would add roughly 57 GPU-seconds per query and more than double its cost. That figure is arithmetic, not measured.
- **The cache reuses only whole blocks of 576 tokens.** The last, partly filled block of each prompt is computed again at the next step, about 300 tokens per step. The agent's first prompt (273 to 412 tokens) is shorter than a block, so the instructions are never shared between searches.
- **The cache held up at 12 searches at a time.**
  - No request was pushed out of memory.
  - 0.5% of steps (435 of 80,177) took fewer tokens from the cache than the whole blocks of their previous prompt. Only 0.2% fell short by more than one block.
  - More searches at once or less memory would evict more and raise the agent's cost. The cache was not checked in the 32-at-a-time runs.
- **The scan can reuse work across queries when it has several queries in hand.** The article comes before the question in the scan's prompt. Keeping all 10,000 articles cached would take about 275 GB, twice the H200's memory, but asking several queries about one article back to back needs only the articles in flight. This cuts the scan's GPU time by 2.6 to 3.0 times (see "The scan with the cache"). The main comparison assumes each query arrives on its own.

### Where the agent's GPU time goes

![Most of the agent's GPU time goes to writing, not to reading](docs/figures/gpu-by-activity.svg)

- **With reasoning, the agent's thinking takes 70% of its GPU time:** 15 to 17 of its 21 to 26 GPU-seconds per query at full load. The search tools matter far less. The four setups differ by at most 4.5 GPU-seconds per query.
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

  This split comes from a three-constant model fitted to 4.1 million passes, not from timing the kernels, so it depends on the fit (see the cost model below). The model predicts a pass's duration within 1.4 to 2.9%.
- **The CPU is not the bottleneck for the agent at 12 at a time.** The engine loop spends 2.8 ms per pass while the GPU spends 8.5 ms. The GPU sits idle 0.1 to 0.2% of the time with reasoning, and 0.4 to 0.6% without.
- **The forward pass is timed as one piece.** Splitting it by layer type (attention, linear attention, feed-forward) would need a kernel profile, which was not run.

### Inside the scan's passes

The scan reads each article once and writes a single answer token, so its passes are almost all reading. With 32 requests at a time, a pass holds 9.2 requests on average, and 95% of passes hold 4,097 to 8,192 tokens.

| Part of a pass         | Agent, passes that only write | JEV-9B scan | Zero-shot scan |
| ---------------------- | ----------------------------- | ----------- | -------------- |
| Model layers           | 90.6%                         | 98.7%       | 99.3%          |
| Scoring the vocabulary | 6.0%                          | 0.2%        | 0.3%           |
| Sampling               | 2.4%                          | 0.2%        | 0.2%           |
| Preparing the pass     | 0.9%                          | 0.8%        | 0.2%           |

- **Almost all of a scan pass is the model's layers.** Scoring the vocabulary and sampling happen once per request, for its one answer token, so their cost is spread over the whole article.
- **The scan is limited by arithmetic, and runs at about half the GPU's peak.**
  - At the H200's peak of 989 TFLOPS, the model's weight arithmetic for one token takes at least 14.0 µs. JEV-9B takes 30.5 µs per token, 46% of peak, and the zero-shot model 24.1 µs, 58%.
  - The floor leaves out attention over the prompt, which is small for prompts of about 840 tokens, so the true share of peak is somewhat higher.
  - Where the rest of the time goes would need a kernel profile.
- **The fixed cost of a pass is 3% of the scan's time.** A line through its passes gives 6.3 ms per pass plus 29.6 µs per token. With 1,137 passes per query, the fixed part is 7.2 of its 255 GPU-seconds.
- **JEV-9B is 26% slower than the same model without its adapter.**
  - Both read the same tokens on the same engine, and 96% of the difference lies in the model's layers.
  - JEV-9B is served with its adapter not merged into the weights, which adds work to every adapted layer in every pass. That is the likely cause, but a merged version was not tested.
- **Run alone, the scan is limited by launching passes instead** (see the next section).

### The scan with the cache

The scan above handles one query at a time, and its cache never hits. Queries asked about the same article share everything before the query's own words: 866 of 889 tokens on average. So if a group of queries is in hand, each article can be judged for the group's first query and then for the others, which take the article from the cache.

**The run (`cache1`).**
- **Pairs:** 1,000 random articles (`data/cache_sample.txt`) judged for all 100 result queries, so 100,000 pairs per setting.
- **Settings:** queries in groups of 1, 10 and 100. A group of 1 is the scan as run above.
- **Repeats:** each setting twice, in the order 1, 10, 100, 100, 10, 1. Each setting ran on a freshly started server, on `gpu5001`.
- **The cache between groups:** it was emptied after each group. In the whole collection one query's articles are 8.4 million tokens, more than the cache's 3.0 million, so no article survives from one group to the next.
- **Requests:** 64 at a time.

| Queries per group | Prompt tokens from the cache | Tokens computed | GPU time per pair | GPU-seconds, 100,000 pairs (two repeats) | Requests per pass | GPU time per computed token |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1   | 0.0%  | 87.2 M | 26.1 ms | 2,612 and 2,614 | 9.6  | 30.0 µs |
| 10  | 61.3% | 33.7 M | 10.2 ms | 1,019 and 1,020 | 19.0 | 30.3 µs |
| 100 | 67.5% | 28.3 M | 8.7 ms  | 874 and 875     | 17.2 | 30.9 µs |

- **The cache takes the share predicted, so its working is understood.**
  - The cache reuses only whole 576-token blocks. Only 40% of articles fill one, but those hold most of the tokens.
  - Counting whole blocks per article predicted 62% with groups of 10 and 68% with groups of 100, before the run. The measured shares were 61.3% and 67.5%.
  - The same count matches the measured cached tokens for 999 of the 1,000 articles.
- **GPU time follows the tokens computed.** Groups of 10 cut the GPU time by 2.6 times and groups of 100 by 3.0 times; the tokens computed fall by 2.6 and 3.1 times.
  - The cost per computed token rises by only 3%. The likely reason is that each pass holds more requests, and each adds work of its own: scoring its one answer token and reading its cached keys and values. A kernel profile would confirm this.
  - With groups of 100, the passes hold about 4,850 of the 8,192 tokens allowed per pass, against 7,880 with groups of 1. The later `flight1` and `flight2` comparison tested 64, 128 and 256 requests in flight at group sizes of 10 and 100. The cache hit rates held steady and GPU time was lowest at 64. See the [research plan](docs/design/2026-11-20-research-plan.md).
- **Decision scores are stable across schedules.** Relative to the first ungrouped repeat, the other ungrouped repeat changes 9 decisions at the 0.5 threshold. The four grouped runs change 9 to 13 decisions each out of 100,000. Mean absolute probability differences are 0.00036 to 0.00037 across these comparisons.
- **Groups of 1 reproduce the original scan.** They take 26.1 ms per pair against 25.5 ms in the full scan, because the sample's prompts are longer (872 tokens against 839 on average). Per token the two agree: 30.0 and 30.5 µs.
- **Over the whole collection the saving would be slightly smaller.**
  - The same block count, applied to all 10,000 articles, gives 59.7% of prompt tokens from the cache with groups of 10 and 65.7% with groups of 100.
  - At the measured cost per computed token, the scan would cost 102 GPU-seconds per query with groups of 10 and 89 with groups of 100, against 255 as run.
  - The agent with reasoning (21 to 26 GPU-seconds at full load) would then be 3.9 to 4.9 times cheaper with groups of 10, and 3.4 to 4.2 times with groups of 100, instead of 9.8 to 12.1.
  - These are projections from the sample, not a full scan.
- **Grouping needs the queries in hand together.**
  - A group of 100 is a batch of queries known in advance.
  - A group of 10 is closer to queries arriving a few at a time, each waiting for the rest of its group.
  - The agent needs no such grouping. It already reuses its own conversation through the cache, whatever other queries are running.
  - The zero-shot Qwen3.5-9B scan was not run with the cache.

### How sharing the GPU changes the comparison

![Run alone, the agent loses most of its advantage](docs/figures/batching.svg)

A pass carries a **batch**: the requests the engine is serving at that moment. vLLM rebuilds the batch before every pass. A request joins when its prompt arrives and leaves when its reply ends.

"At a time" is how many searches, or scan requests, run at once. The batch is a little smaller than that, because a search waiting for a tool has no request in the engine.

| At a time | Agent: GPU-s per query, full load | Agent: as run | Agent: requests per pass | Scan: GPU-s per query | Scan: tokens per pass |
| --------- | --------------------------------- | ------------- | ------------------------ | --------------------- | --------------------- |
| 1         | 135                               | 135           | 1.0                      | 393                   | 834                   |
| 12        | 23                                | 26            | 11.1                     | 267                   | 3,332                 |
| 32        | 17                                | 22            | 31.0                     | 255                   | 7,377                 |

The agent here is BM25 with reasoning, and the scan is JEV-9B. The runs at 1 and 32 at a time are one run each; the scans at 1 and 12 at a time use 5 queries.

- **A pass costs about 5 ms however little is in it,** mostly because it must read all the weights. A pass where one request writes one token takes 6.0 ms. A pass where 12 requests each write one token takes 11.0 ms.
- **The agent writes one token per pass, so it needs other requests to share that cost.**
  - Its GPU time per written token falls from 5.8 ms alone to 0.9 ms at 12 at a time and 0.6 ms at 32.
  - Its cost per query falls 8-fold from 1 to 32 at a time at full load, and 6-fold as run.
  - The 95% intervals at 12 and 32 at a time overlap (20.4 to 25.5 and 13.5 to 21.0 GPU-seconds), so the gain beyond 12 is not established.
- **Alone, the scan is held back by launching passes, not by the GPU.**
  - Most of its passes then hold one article. For passes under 2,048 tokens, the CPU takes about as long to launch a pass (median 16 to 50 ms) as the GPU takes to run it (18 to 52 ms).
  - So alone it costs 54% more than at 32 at a time. How much depends on engine settings that were not varied; why launching takes this long was not tested.
- **Sharing makes each search slower but the GPU more productive.** One search takes 155 seconds alone, 268 at 12 at a time and 448 at 32. At 12 at a time the GPU finishes a query every 26 to 28 seconds.
- **So the two plans can only be compared at a stated concurrency.**
  - At equal concurrency the JEV-9B scan costs 2.9 times as much as the agent alone. At 12 at a time it costs 12 times as much at full load (10 as run), and at 32 at a time 15 times (11.5 as run).
  - The break-even collection size is about 660 to 3,400 articles, depending on concurrency. That assumes the agent's cost and recall do not change with the size of the collection, which was not tested, since only one size was run.

### Where the agent loses recall

![With an index and no reasoning, the agent records matches before seeing their text](docs/figures/recall-lost.svg)

Each listed match is placed in the first group that holds it, using the step log (`thinkfast/lost.py`). The grouping rests on what the agent and its sub-agents were shown:

- **Body shown:** at least one line of the article's text appeared in shell output. A line counts if its first 60 characters appear there and no other article has that line. One line is enough, for example a single `grep` hit, so "shown" does not mean the agent read the whole article.
- **Only id or title shown:** the article's id appeared in output, but none of its text did. This covers a search result line (score and title), a file name from `grep -l`, or a title from `head -1`. At most 4 points of listed matches had their id appear only in long listings of more than 50 ids.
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
- **The text check can miss text.** Of the 819 distinct listed articles, 121 have only one or two lines long enough and unique enough to check, so text shown from them is less likely to be detected.

### The agent's answers against the scans'

- **Recall is compared at the same number of answers.**
  - At its cut-off of 0.5, JEV-9B answers 37.5 articles per query on average (median 8, one query 1,328) and the zero-shot scan 16.7 (median 8). The agent answers 8 to 9 with reasoning and 11 to 17 without.
  - Each scan takes its highest-scored articles up to the agent's per-query answer count, breaking ties by descending article ID. This retrospective comparison uses the count observed in each agent search.
- **Most differences at matched answer counts are unresolved.** The zero-shot scan leads BM25 by 3.6 points, with a 95% interval of +0.9 to +6.2. The table gives scan minus agent in recall points over the evaluation queries.

  | Setup  | Agent | JEV-9B | JEV-9B minus agent  | Zero-shot | Zero-shot minus agent |
  | ------ | ----- | ------ | ------------------- | --------- | --------------------- |
  | Shell  | 52.5% | 51.8%  | −0.8 (−4.3 to +2.8) | 52.7%     | +0.2 (−2.7 to +3.1)   |
  | BM25   | 57.1% | 58.8%  | +1.7 (−1.5 to +4.8) | 60.7%     | +3.6 (+0.9 to +6.2)   |
  | Vector | 60.8% | 61.0%  | +0.2 (−3.9 to +4.2) | 62.7%     | +1.9 (−1.6 to +5.4)   |
  | Both   | 56.5% | 58.2%  | +1.6 (−1.7 to +5.0) | 59.3%     | +2.8 (−0.2 to +5.9)   |

  The zero-shot scan is the stronger and the cheaper baseline: it recalls more than JEV-9B in every setup and costs 203 GPU-seconds instead of 255.
- **Without reasoning, the scans recall 9 to 19 points more,** and every interval excludes zero.
- **Searches that record nothing count as zero for both.** With reasoning there are 45 of 300 with the shell alone and 9 to 16 with an index; without reasoning, 51 and 1 to 7.
- **Counting only matches of grade 2 gives the same picture:** with reasoning the agent recalls 54.0 to 63.0%, JEV-9B 53.9 to 63.5% and the zero-shot scan 55.1 to 66.2%.
- **The agent records matches that JEV-9B rejects.** With reasoning and an index, 7.6 to 8.5 points of listed matches are recorded by the agent but fall below JEV-9B's cut-off. JEV-9B's answers or the agent's together recall 79.7 to 80.5%, with all of JEV-9B's 37.5 answers per query.
- **Checking the agent's retrieved articles with JEV-9B adds nothing at a matched budget.**
  - JEV-9B's answers on just the articles the agent's searches returned recall 55.4%, 56.0% and 61.3% (BM25, vector, both), against the agent's 57.1%, 60.8% and 56.5%.
  - Joined with the agent's answers, they recall 68.5 to 72.1% with 11 to 12 answers per query. But JEV-9B alone, given that many answers, recalls 68.5 to 71.2%.
  - Running JEV-9B on the 71 to 132 returned articles would cost about 1.8 to 3.4 GPU-seconds per query; this combination is worked out from the scan's answers, not run as one system.
- **A lower cut-off trades answers for recall.** Set on the practice queries to keep 95% of their matches, it gives JEV-9B 93% recall with 290 answers per query.

All of these come from `python -m thinkfast.lost`, in [docs/analysis/2026-12-02-lost-matches.md](docs/analysis/2026-12-02-lost-matches.md).

### JEV-9B inside the vector search tool

These results come from three repeats on the 100 result queries (`rr_r1` to `rr_r3`, jobs 26589, 26590 and 26598, 2026-12-03) and a control (`rr_ctl`, job 26597). The control runs on the same server and checkpoint without reranking. Both are compared with the three vector runs without reranking (`final_r1` to `final_r3`).

- **What changes.** After each vector search, JEV-9B judges each distinct article among the returned chunks against the user's query. It uses the scan's prompt and judges each article once per query. The agent then sees one line per article: JEV-9B's probability of a match, file:line of the best chunk, and the title, most probable first. The agent still decides what to record.
- **Serving.** One vLLM server runs both models. It serves JEV-9B's text checkpoint as the agent's model, because its language weights are identical to Qwen3.5-9B's, and switches JEV-9B's adapter on per request. The embedding model runs as before.
- **JEV-9B gives the same answers inside the search as in its scan.**
  - Before each run's searches, 1,000 pairs of the scan were judged again all at once. The largest change was 0.009 to 0.015, and every pair had the scan's exact prompt tokens.
  - During the searches, all 37,219 judgements were compared with the scan's probability for the same pair. The largest change was 0.042, the mean 0.001, and none changed by more than 0.05.
- **Serving JEV-9B's checkpoint changes nothing by itself.** The control recalls 52.0% without reasoning and 58.3% with it: −0.7 (−5.2 to +3.8) and −2.4 (−7.0 to +2.1) points against the mean of the three runs without reranking.
- **Without reasoning, reranking raises recall by 11.7 points. With reasoning, the gain is smaller and not clearly above zero.** Points of recall, 95% intervals over the 100 queries:

  | | Without reasoning | With reasoning |
  | --- | --- | --- |
  | Recall, reranked (three repeats) | 61.3, 64.0, 65.8% | 62.5, 64.2, 61.3% |
  | Recall, control | 52.0% | 58.3% |
  | Recall, the three runs without it | 52.9, 50.5, 54.8% | 60.3, 61.0, 61.1% |
  | Mean of reranked minus control | +11.7 (+6.5 to +16.9) | +4.4 (−1.0 to +9.7) |
  | Same, first 10 answers only | +13.3 (+8.8 to +17.8) | +6.2 (+1.3 to +11.2) |
  | Mean of reranked minus mean of the three | +11.0 (+6.5 to +15.5) | +1.9 (−1.1 to +5.0) |
  | Largest difference between two reranked repeats | 4.5 | 2.9 |

- **Without reasoning, the agent comes close to the scan at the same number of answers.** Agent minus JEV-9B's scan when both give the same number of answers: −5.0 (−9.0 to −1.0) for the mean of the reranked repeats, against −14.1 for the control and −10.2 to −15.6 for the three runs without reranking. With reasoning, reranked it is +2.8 (−0.2 to +5.7), against −3.8 for the control.
- **The agent records fewer articles, and more of them match.**
  - Without reasoning, it recorded 14.6, 16.4 and 20.0 articles per query, and 52 to 56% matched, against 17.3 and 40% for the control.
  - With reasoning, it recorded 7.1 to 8.2 and 71 to 74% matched, against 9.6 and 64% for the control.
  - It searched less: 5.3 to 6.3 vector searches per query without reasoning against 7.8 for the control, and 4.0 to 4.2 with reasoning against 7.4.
- **JEV-9B judged 70 to 80 articles per query without reasoning and 47 to 50 with it.** Of their prompt tokens, 36 to 37% came from the cache without reasoning (4.2 to 4.6 of 11.6 to 12.9 million) and 20 to 24% with it, because another search had already judged the same article for the same query.
- **Without reasoning, the judge's 2.3 GPU-seconds per query is the whole extra cost of a typical query.** Language-model GPU time per query, every pass serving the agent or JEV-9B, from `python -m thinkfast.reranked`:

  | | Mean | Median | JEV-9B's part (mean) |
  | --- | --- | --- | --- |
  | Without reasoning, reranked | 7.82, 6.72, 16.05 | 3.36, 3.28, 3.26 | 2.36, 2.30, 2.53 |
  | Without reasoning, control | 4.17 | 0.95 | 0 |
  | With reasoning, reranked | 35.17, 28.06, 24.98 | 21.21, 21.56, 16.68 | 2.03, 2.24, 2.02 |
  | With reasoning, control | 31.78 | 18.02 | 0 |

  - Without reasoning, the median reranked query costs 2.3 GPU-seconds more than the control's, the judge's share. JEV-9B's part is its requests' share of the passes they ran in. It agrees within 3 to 6% with their computed prompt tokens at the scan's 30.5 µs per token.
  - Means are set by a few queries. In `rr_r3`, one query took 828 GPU-seconds: the agent wrote 190,000 tokens on it, 23 replies cut off at the length limit. Without that query the mean is 7.85.
  - With reasoning, the agent's own time varies between repeats by more than the judge adds, so the cost difference is not measurable.
- **What is still open.** With reasoning, the recall gain over the control is +4.4 points and its interval includes zero; it is +6.2 (+1.3 to +11.2) in the first 10 answers.
- **The practice run agreed.** On the 47 practice queries (`prjev1`), recall rose by 12.8 points without reasoning (+3.1 to +22.5) and 3.8 with it (−4.8 to +12.4).

### Retrieval, then judging

A retriever picks K articles per query, and a decision model judges only those; they are kept in order of probability. This is `ret1` (job 26595, 2026-12-03): BM25 and vector search over the agents' own indexes, K = 50 to 500, one query at a time with the cache emptied after each, on the 100 result queries.

Systems are compared at the same number of answers: on each query, every system gives as many answers as the agent setup recorded there (mean over its three repeats, rounded; 8.2 to 9.1 per query on average). The agents keep all their answers, so their full GPU time is the cost of what is compared.

- **Vector search then JEV-9B uses about a tenth of the language-model GPU time at the reported answer counts.** The table gives pipeline minus agent in recall points, with 95% intervals over the 100 queries. The agents recall 52.5% (Shell), 57.1% (BM25), 60.8% (Vector) and 56.5% (Both) at 24 to 27 GPU-seconds per query as run.

  | Pipeline | Shell | BM25 | Vector | Both | GPU-s per query |
  | --- | --- | --- | --- | --- | --- |
  | Vector top 50, then JEV-9B | +0.5 (−4.5 to +5.4) | +4.8 (+0.3 to +8.9) | +0.7 (−4.0 to +5.2) | +4.5 (+0.1 to +8.7) | 2.6 |
  | Vector top 100, then JEV-9B | +1.6 (−3.4 to +6.4) | +6.2 (+1.8 to +10.2) | +2.8 (−1.8 to +7.2) | +6.4 (+1.7 to +10.9) | 5.1 |
  | BM25 top 100, then JEV-9B | −3.5 (−7.6 to +0.6) | −2.2 (−6.7 to +2.0) | −6.7 (−11.8 to −1.6) | −3.0 (−8.1 to +1.8) | 6.3 |
  | Full JEV-9B scan | +2.0 (−2.4 to +6.2) | +5.5 (+1.2 to +9.6) | +2.3 (−2.4 to +6.8) | +5.6 (+1.5 to +9.5) | 255 |

  - Against the Shell and Vector agents the difference is within a few points either way; against the BM25 and Both agents the pipeline is ahead.
  - The intervals come from query-to-query variation, not run-to-run: rerunning the same judge on the same queries would barely narrow them.
- **Cost and latency of each pipeline.**

  | System | GPU-s per query | Latency, one query alone |
  | --- | --- | --- |
  | Agents (Shell, BM25, Vector, Both), reasoning on | 24 to 27 | 155 s or more |
  | BM25 top 50 / 100 / 200 / 500, then JEV-9B | 3.1, 6.3, 12.9, 30.9 | 3.1, 6.4, 13.0, 30.9 s |
  | Vector top 50 / 100 / 200 / 500, then JEV-9B | 2.6, 5.1, 9.8, 23.1 | 2.7, 5.2, 9.9, 23.1 s |
  | Vector top 500, then Qwen3.5-9B | 18.4 | 18.4 s |
  | Full JEV-9B scan / full Qwen3.5-9B scan | 255, 203 | |

  - Vector search also needs its index: 183 GPU-busy seconds once (1.8 per query over 100 queries) and 4.9 ms per query embedding. BM25 takes 6 ms of CPU per query. Latency is retrieval plus judging, measured apart.
  - Retrieval sets the ceiling. Of the listed matches, BM25's top 50, 100, 200, 500 hold 55.4, 63.9, 70.7, 81.4%; vector search's hold 78.2, 86.9, 92.5, 96.6%.
- **A fixed 10 answers is not used for the cost comparison.** Cutting each system to its 10 most probable answers gives the pipelines 66.2 to 70.6% (vector) against the agents' first 10 recorded answers, 46.8 to 54.8%. But the agents were asked to find every match, and in the indexed setups 20 to 37% of what they wrote came after their 10th answer (10 to 15% for the shell alone); charging their full runs against 10 answers overstates their cost, and an agent told to stop at 10 was not run. The analysis keeps this view (`top 10` in the JSON) for reference only.
- **The full scans' per-token rate gives every setting's GPU time within 0.9%.** The estimate charges each candidate's prompt tokens, as recorded in the full scan, at that scan's GPU seconds per token (30.5 µs for JEV-9B); it uses nothing from the judging runs. Against the measured GPU time it is within 0.9% in all 11 settings (e.g. 3.06 and 3.06; 23.27 and 23.08). Recall equals what the full scans' probabilities give for the same candidates, within 0.3 points.
  - Only four of these were written down before the runs: JEV-9B on BM25's top 50, 100, 200, 500 at 3.1, 6.3, 13.0 and 30.9 GPU-seconds (research plan, 2026-12-03), measured 3.06, 6.34, 12.95 and 30.88. The vector and Qwen3.5-9B estimates were computed afterwards, by the same rule from the same full scans, and were not recorded before the runs.
- **The judges give the same probabilities as in their full scans.** Of 280,000 pairs, all had the scan's exact prompt tokens and none took a token from the cache. One moved by more than 0.05 (Qwen3.5-9B, 0.269 to 0.321); 66 decisions flipped at 0.5, all within 0.05 of it.

All of these come from `python -m thinkfast.retrieved`, in `docs/analysis/2026-12-03-retrieved.json`.

### The cost model

The GPU time of one query can be written as a sum of a few terms, each tied to one cost inside the engine. The symbols are defined in the table below. Values are for the runs with reasoning, at 12 searches at a time, at full load.

$$C_{\text{scan}} = N \cdot L \cdot g_{\text{scan}}$$

$$C_{\text{agent}} = \underbrace{T_{\text{in}} \cdot g_{\text{in}}}_{\text{reading}} + \underbrace{T_{\text{out}} \cdot \left( \frac{f}{n} + a + c \cdot K \right)}_{\text{writing}}$$

| Symbol            | Meaning                                                                           | Value         | Source        |
| ----------------- | --------------------------------------------------------------------------------- | ------------- | ------------- |
| $N$               | articles in the collection                                                        | 10,000        | data          |
| $L$               | tokens in one scan prompt (article and question), mean                            | 839           | measured      |
| $g_{\text{scan}}$ | GPU time per scan input token                                                     | 30.5 µs       | measured mean |
| $T_{\text{in}}$   | input tokens the agent computes per query (tokens served from the cache excluded) | 92,988        | measured      |
| $g_{\text{in}}$   | GPU time per computed agent input token                                           | 0.035 ms      | measured mean |
| $T_{\text{out}}$  | output tokens the agent writes per query                                          | 20,957        | measured      |
| $f$               | fixed time of a pass, including reading the model weights once                    | 5.0 ms        | fitted        |
| $n$               | requests in a pass, mean                                                          | 11.1          | measured      |
| $a$               | time a pass spends on each request in it, apart from its context                  | 0.07 ms       | fitted        |
| $c$               | time to read one token of a request's cached context                              | 10 ns         | fitted        |
| $K$               | context length of a request when it writes a token, mean                          | 43,500 tokens | measured      |

**Scan.** Every token costs about the same, because the scan's passes are full of input and the GPU is limited by arithmetic. The fixed time of its passes is only 3% of the total. So $C_{\text{scan}} = 10{,}000 \times 839 \times 30.5\ \mu\text{s} = 255$ GPU-seconds, as measured. Since $g_{\text{scan}}$ is the scan's own mean, this formula restates the measurement rather than testing it. What it shows is that the scan's cost grows in proportion to the size of the collection.

**Agent, reading.** $92{,}988 \times 0.035\ \text{ms} = 3.2$ GPU-seconds.

**Agent, writing.** Each output token needs one pass of its own. The term in brackets is the GPU time of one output token, made of three parts:

- $f/n = 5.0 / 11.1 = 0.45$ ms: every pass has a fixed time, and the $n$ requests in it share it.
- $a = 0.07$ ms: the work the pass does for this request.
- $c \cdot K = 10\ \text{ns} \times 43{,}500 = 0.43$ ms: reading this request's cached keys and values, one entry for every earlier token of its conversation.

That is 0.95 ms per output token, and $20{,}957 \times 0.95\ \text{ms} = 19.9$ GPU-seconds.

**Total.** $3.2 + 19.9 = 23.1$ GPU-seconds, against 23.2 measured (mean of the four setups at full load).

**How the constants were obtained.** $f$, $a$ and $c$ come from a least-squares fit of the duration of the agent's passes that only write: duration $= f + a \cdot n + c \cdot$ (total context of the requests in the pass). Fitted per run, $f$ ranges from 4.8 to 5.3 ms.

**What the agreement shows, and what it does not.**

- **It is close to in-sample.** Most inputs ($n$, $K$, $T_{\text{in}}$, $T_{\text{out}}$, $g_{\text{in}}$) are measured on the same runs, so 23.1 against 23.2 checks little.
- **Across repeats it holds.** Constants fitted on one repeat predict another repeat's passes within 1.7 to 4.1%, and its total within 2.1%.
- **Across concurrency the check is weaker than it looks.**
  - At 32 at a time the model gives 0.60 ms per output token, and 0.603 ms is measured. Alone it gives 5.44 ms against 5.80 ms, 6% low.
  - But the measured values are themselves at full load, re-rated with each run's own fitted $f$, so this is not independent.
  - Alone, the 6% hides two errors that cancel: the fixed part is 7% low and the context part 23% high.
- **One constant per term is a simplification.** Fitted separately for passes with 1 to 12 requests, the fixed time ranges from 5.4 to 5.8 ms and the cost per context token from 7.4 to 10.6 ns. So the 48/44 split of a written token's time depends on the fit.

All numbers are in [docs/analysis/2026-11-28-breakdown-tables.md](docs/analysis/2026-11-28-breakdown-tables.md) and [docs/analysis/2026-12-02-lost-matches.md](docs/analysis/2026-12-02-lost-matches.md).

## Limits

- One model family, one GPU, one engine version and one collection size.
- Three repeats per agent setup. The README gives means. The tables give each repeat and 95% intervals, and some differences between setups fall within the spread of the repeats: vector with reasoning recalls 56.6 to 63.9% across repeats.
- The equal-concurrency runs are one run each, with one agent setup; the scans among them use 5 queries.
- The vector setups' embedding model (Qwen3-Embedding-8B) shares the GPU but was not instrumented in the agent runs. Its cost was measured separately, with it alone on the GPU, from NVML's busy time.
  - NVML counts the GPU as busy whenever any kernel runs, so its busy time is an upper bound on the work done.
  - In the agent runs, building the index took 189 to 190 seconds of wall time, once in each of the three jobs.
  - The embedding model's passes may slow the agent's passes slightly; this was not measured.
- Two causes are inferred, not tested:
  - Why launching the scan's small passes takes as long as running them.
  - JEV-9B's unmerged adapter is taken to explain why it is 26% slower than the base model. At the base model's speed the scan would cost 203 GPU-seconds instead of 255, which would shrink the agent's advantage by a fifth.
- "At full load" is a counterfactual that removes the cost of each run's tail. The as-run numbers are given beside it.
- A pass's time is split among its requests by one rule: an equal share of the fixed cost, plus the cost each request adds. Shares by activity depend on this rule, and no other rule was tried.
- Recall is measured against CRUMB's lists, which are incomplete, so precision is not reported.
- The engine is timed per part of a forward pass, not per kernel or layer.

## How this fits earlier work

- [Splitwise](https://arxiv.org/abs/2311.18677) (ISCA 2024) found that prompt processing is compute-bound and token generation memory-bound. This study measures both per pass, for agents.
- A [study of coding agents](https://arxiv.org/abs/2604.22750) finds that input tokens drive an agent's cost. Counting all tokens, including cached input, this agent agrees (98.8% input). So it does counting only the tokens the GPU computes (82% input). By GPU time it is the opposite.
- [The Reasoning Tax](https://arxiv.org/abs/2608.26235) (TPCTC 2026) reports that internal thinking often dominates inference spend. Here it is 70% of the GPU time.
- [Harness-1](https://arxiv.org/abs/2606.02373) scores the evidence a search agent finds separately from what it reports. Here, with reasoning and an index, 15 to 17 points of the listed matches had their text shown to the agent and were not recorded.
