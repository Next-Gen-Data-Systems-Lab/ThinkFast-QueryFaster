# Research Plan: Cost of an LLM Agent versus a Decision Model

## 1. Question

Some queries need every matching article in a collection.

- A **decision model** reads one article with the query and returns the probability that it matches.
- An **agent** is a general language model that searches the collection with tools and reports the matches it finds.

Where does the agent's GPU time go, and how do its time and recall compare with a decision model that reads every article?

1. **Totals.** Time and recall of each system.
2. **Cost model.** The agent's time and GPU cost from the bytes and FLOPs its work needs, checked on queries not used to build it, and against the GPU's limit.
3. **Best case.** The lowest agent cost per article read under that model. Calculated, not run.
4. **Speed ratio.** Articles a decision model handles in the time the agent model handles one.

## 2. Setup

| Item | Decision |
|---|---|
| Dataset | CRUMB: film and book queries, each with a list of matching Wikipedia articles. |
| Collection | 10,000 whole articles, the same for every system and query: all 1,120 articles that match any query, plus 8,880 random ones. |
| Queries | 100 for results; 47 others for choosing settings. |
| Agent | Qwen3.5-9B, in four setups (section 3), each run with thinking off and with thinking on. |
| Search indexes | BM25, and vector search with Qwen3-Embedding-8B. Both rank chunks of the articles. |
| Decision models | JEV-9B and Kev-9B. The answer is yes when the probability of yes is at least 0.5 (section 7, Decision models). |
| Reference | Qwen3.5-9B used as a decision model. It shows what JEV-9B and Kev-9B add over the untrained model. |
| Engine, hardware | vLLM 0.33.0 on one H200, on our own server. |
| Cost | GPU-seconds per query, excluding model loading and index building (section 7, Analysis). |

## 3. Method

**Decision model.** One request per article, for all 10,000 articles, for every query.

**Agent.** One conversation per query. The agent gets the query, starts in the directory of article files, and decides how to search.

| Setup | Tools |
|---|---|
| Shell | Shell commands. |
| BM25 | Shell commands and BM25 search. |
| Vector | Shell commands and vector search. |
| Both | Shell commands, BM25 search and vector search, as two separate tools. |

In every setup the agent has the shell, and it decides for itself whether to open an article and whether it matches.

- **Allowed:** any shell command, including ripgrep and its own Python programs; writing files in its own working directory; starting sub-agents.
- **Not allowed:** internet access; changing the article files; reading anything else in the project.
- **Replies:** structured outputs force each reply into one of these forms.

| Reply | Effect |
|---|---|
| `{"action": "bash", "command": "..."}` | Runs the command and returns its output. |
| `{"action": "search", "index": "...", "query": "...", "k": N}` | Ranks every chunk against the query, saves the k best to a file the agent can read, and shows the first 20. |
| `{"action": "match", "ids": [...]}` | Records those articles as matches. |
| `{"action": "agent", "task": "..."}` | Starts a sub-agent and returns its report. |
| `{"action": "finish"}` | Ends the search. |

- **Search:** the agent writes each search query itself and can rewrite it and search again as often as it likes. It also chooses k. Chunks ranked below k are not returned, so finding every match is left to the agent: it can raise k, search again, or check the saved list with shell commands.
- **Sub-agent:** the same model in a new conversation, with the same tools. It sees only the task, can record matches, and ends with a report. It cannot start sub-agents.
- **Limits:** on command time, output length, steps and conversation size (section 7).
- An article never recorded counts as no.

**Speed ratio.** The agent model gets one article per conversation and answers yes or no. Its time per article is divided by the decision model's.

## 4. Measurements

| Per | Saved |
|---|---|
| Agent step | Start time. Waiting seconds. Reading (prefill) seconds and input tokens, new and cached. Writing (decode) seconds and output tokens, reasoning and reply. Command and search seconds. Which agent or sub-agent took the step, its reasoning, its reply, and the text returned to it. For a search: the index, query, k and the chunks returned. |
| Decision-model request | Waiting and reading seconds, input tokens, probability of yes. |
| Query | Recall and the number of articles answered yes. For the agent: steps, searches, sub-agents started, how the search ended, and the share of listed matches that its searches returned. |
| Run | Prompts, limits, sampling settings, model and code versions, machine, a checksum of the collection, and index building time. |

## 5. Cost model

Full statement, checks and related work: [cost model](../analysis/2026-11-26-cost-model.md).

The engine works in **passes**. One pass runs the model once over a batch: it reads new input tokens for some requests and writes one token for each of the others.

`pass_seconds = θ_c × FLOPs ÷ peak_compute + θ_m × bytes ÷ memory_bandwidth + g × masks`

`engine_seconds(step) = Σ over the passes the step is in [ pass_seconds ] + s`

`gpu_seconds(step) = its own FLOPs and bytes, plus an equal share of each pass's weight read`

`least_seconds = Σ over modules max( bytes ÷ memory_bandwidth, FLOPs ÷ peak_compute )`

| What a pass does | Bytes moved | FLOPs |
|---|---|---|
| Runs the weight matrices | 2 per parameter, once per pass | 2 per parameter, per token processed |
| Full attention | 32,768 per context token of each writing request | 131,072 per pair of tokens compared |
| Linear-attention state | 103.0 million per request | not counted |

- **Four fitted constants,** one set for every agent run: `θ_c` and `θ_m` are the engine's slowdown against the GPU's peak compute and memory bandwidth; `g` is the seconds to build one reply-format mask, which the engine does for every request writing its reply, in every pass; `s` is the rest of the engine's time per request.
- **Everything else is given:** the model's shapes and the GPU's two rates.
- **A step's passes carry other requests' work too.** Their number, their context, how many are writing a reply, and their reading are worked out from the times every step entered and left the engine.
- **Speed of light:** the same counts at the GPU's peak rates, taking the larger of the two limits for each module (Quail's rule).
- Sub-agents' steps are summed with the agent's. Queue and command seconds are measured, not modelled.
- **Checks:** fitted on two repeats and tested on the third (median error must be 25% or less); fitted on one thinking mode and tested on the other; tested on scans and one-article conversations that were never used to fit; compared with simpler models; each term left out in turn.

## 6. Limitations

- One dataset, model family, GPU, engine version and collection size.
- CRUMB's lists are incomplete, because they come from Wikipedia categories. Precision is therefore not reported; recall is counted on the listed matches.
- One embedding model and one chunk size.

## 7. Decisions

Every setting and choice. "Not tuned" means the value was picked once and never adjusted on results.

### Data

| Decision | Value | Reason |
|---|---|---|
| Source | CRUMB on Hugging Face (`jfkback/crumb`), task `set_operation_entity_retrieval`, revision `fba1e85a7e72`. | Pinned so the data cannot change. |
| Listed matches | Articles CRUMB labels 1 or 2 for the query. | Both labels mean the article matches. |
| Practice queries | All 47 CRUMB validation queries that have a listed match. | |
| Result queries | 100 drawn from CRUMB's evaluation queries, in proportion to domain (films, books) and number of listed matches (1-2, 3-9, 10 or more). Random seed 839. | Budget; keeps the mix of query types. |
| Collection size | 10,000 articles: the 1,120 listed matches of the 147 queries and 8,880 fillers. | Chosen to save time. |
| Fillers | The first 8,880 of a random order (seed 839) of CRUMB articles that are not a listed match of any CRUMB query and whose title is not an answer to these queries in the original QUEST data. | A filler should not be an unlisted match. |
| Article text | CRUMB's `document_content`, unchanged. No cleaning, no truncation. | No article is cut. |
| Article files | One read-only file per article, `<id>.txt`, title on the first line. | |
| Where this is done | Queries and fillers were drawn by `src/findall/data.py` at git commit `39e080f`; `thinkfast/data.py` keeps the 10,000. | |

### Agent

| Decision | Value | Reason |
|---|---|---|
| Model | `Qwen/Qwen3.5-9B`, revision `c20223623576`. | |
| Sampling, thinking off | Temperature 0.7, top-p 0.8, top-k 20. | Model card's values for this mode. |
| Sampling, thinking on | Temperature 1.0, top-p 0.95, top-k 20. | Model card's values for this mode. |
| Presence penalty | Not set. The model card suggests 1.5. | Replies must repeat ids and command names. Not tuned. |
| Reply length | At most 8,192 tokens, reasoning included. A reply cut at the limit is not carried out; the agent is told and continues. | In the first practice run a 1,024-token limit that ended the search stopped 11 of 47 shell searches, mostly on long id lists and commands. |
| Reply format | JSON, forced by the engine's structured outputs. | |
| Prompts | In `thinkfast/search.py`; saved with every run. | |
| Strategy | None given. The prompt says "Search however you think best." | The agent is autonomous. |
| Commands | Run by `bash` in the articles directory, with no input; errors are shown with the output. | |
| Command time limit | 60 seconds. | mini-swe-agent's value. Not tuned. |
| Output cut | 100,000 bytes per command. | Longer than any article (longest 96,598 bytes), shorter than several at once. |
| Step limit | 250 per query, sub-agents' steps included. | mini-swe-agent's value. Not tuned. |
| Conversation limit | 220,000 of the model's 262,144 tokens. | Leaves room for the next reply. |
| History | Never cleared or summarised. | Keeps the engine's cached prefix valid. |
| Sub-agents | One at a time. They cannot start sub-agents. They share the step limit and the recorded matches. | |
| Recorded ids | A trailing `.txt` is removed. Repeated and unknown ids are ignored; unknown ids are counted, and the agent is told how many. | In the first practice run up to 44 ids per run were mistyped. |
| Only recorded articles count | The prompt says so, and a sub-agent's report is followed by the number of matches recorded so far. | In the first practice run with thinking on, 6 to 20 of 47 searches finished with nothing recorded; most had named their matches only in their reasoning. |
| Sandbox | Every command runs inside bubblewrap: no network, no view of other processes, and of the project only the article files (read-only) and the agent's work folder. | No internet; the agent cannot read results or reach the model server. |
| Sandbox side effect | `/proc` is empty inside, so `ps`, `/dev/stdin` and `<(...)` do not work. Pipes, files, here-documents, ripgrep and Python do. | The CHTC machines refuse to mount a new `/proc`; the machine's own would expose other processes. |

### Search indexes

| Decision | Value | Reason |
|---|---|---|
| Chunks | Whole lines, up to 2,000 characters per chunk; a longer line is its own chunk. 23,766 chunks; the longest is 4,015 characters. | About 500 tokens, a common passage size. Not tuned. |
| Chunk text | Chunks after an article's first start with its title. | A late chunk may not name its article. |
| BM25 | `bm25s` 0.3.16 with its defaults: k1 1.5, b 0.75, Lucene scoring. Words are lowercased; one-letter words and English stop words are dropped; no stemming. | Library defaults. Not tuned. |
| Embedding model | `Qwen/Qwen3-Embedding-8B`, revision `1d8ad4ca9b3d`; 4,096 dimensions; input limit set to 8,192 tokens. | Common in 2026 papers. Not compared with others. |
| Query for embedding | Prefixed with the model card's instruction: "Given a web search query, retrieve relevant passages that answer the query". Chunks get no prefix. | Model card. |
| Vector ranking | Cosine similarity against every chunk; exact, no approximate index. | The collection is small. |
| k | Chosen by the agent in each search. No upper limit; below 1 becomes 1. | |
| Search result | One line per chunk: score, file:line, title. All k are saved to a file; the first 20 are shown. | Not tuned. |

### Decision models

| Decision | Value | Reason |
|---|---|---|
| Question | `Does this article match the query "<query>"?` | |
| JEV-9B | `autotrust/JEV-9B`, revision `7ac669b8fb47`. Probability of yes from its two option tokens, with the model's own bias and calibration temperature. Input limit 40,960 tokens. | The longest article is 31,893 tokens. |
| Kev-9B | `jaredpalmer/kev-9b`, revision `db029f08b290`, on its own server (code at commit `051142bf849c`). | |
| Cut-off | 0.5: an article is a match when the model's probability of yes is at least 0.5, that is, the model's own yes or no. Changed on 2026-11-28 from the rule in the next row. | The user's decision ("I want to use the yes/no model... I feel like that is better"). It uses the model as intended and needs no tuning on our data. On the result queries it gives recall 0.721 with 37.5 answers per query for JEV-9B, and 0.679 with 16.7 for Qwen3.5-9B. |
| Cut-off, reported as an alternative | The highest probability that keeps 95% of the practice queries' listed matches. Set on the practice run and applied unchanged to the result queries. | Was the main rule until 2026-11-28; kept to show the trade: recall 0.931 with 290 answers for JEV-9B, 0.953 with 195 for Qwen3.5-9B. Not tuned beyond this rule. |
| Cut-off values of the alternative | JEV-9B 0.1039, Kev-9B 0.0883, Qwen3.5-9B 0.0260. From run `practice2`: 47 practice queries, 303 listed matches. | |

### Engine and hardware

| Decision | Value | Reason |
|---|---|---|
| Engine | vLLM 0.33.0 with prefix caching and per-request metrics on. | |
| GPU memory | 78% to the agent model in every setup; 15% to the embedding model, started second. | Same agent server in all setups. |
| Caching between runs | Each run has its own cache key. | One run cannot reuse another's cached prompts. |
| Conversations at once, agent | 12. | The engine's cache holds 2,783,236 tokens, which fits 12 conversations at the 220,000-token limit. |
| Requests at once, decision models | 32 for all three, chosen from 32, 64, 128 and 256. | Tested on 300 articles and 5 practice queries: the first query, with nothing cached, took the same time at every setting (Qwen 5.9 to 6.1 s, JEV 7.1 to 7.2 s, Kev 28 to 30 s). More requests only waited longer in the queue. |
| Request timeout | 600 seconds; a failed connection is retried up to 3 times. | |
| Hardware | One NVIDIA H200 at CHTC, 8 CPUs, 96 GB memory. | |
| Software | Container `ghcr.io/prefix-dev/pixi:0.84.2`; packages pinned in `pixi.lock`. | |

### Analysis

| Decision | Value | Reason |
|---|---|---|
| Recall | Listed matches recorded, divided by listed matches in the collection. | |
| GPU-seconds per query, decision model | Seconds to scan the 10,000 articles for one query. | The GPU serves one query at a time, 32 requests at once. |
| GPU-seconds per query, agent | The run's busy seconds divided by its queries. Busy means at least one request is in the engine. Also reported: the cost model's GPU-seconds at the sharing each run had, and with 12 conversations always sharing. | Replaces "the search's seconds divided by 12" (2026-11-26). Step start times showed 3 to 11 requests in the engine, not 12, and that reading is not shared. The measured number includes the uneven end of a run; the model's does not. |
| Embedding calls | A vector search's embedding call is counted as command time, not GPU time. | It takes 0.02 seconds, at most 0.2 seconds per query. |
| Speed ratio | Run seconds per article, with 32 at once on both sides. | |
| Agent repeats | Each agent setup is run 3 times on the result queries (runs `final_r1`, `final_r2`, `final_r3`). The mean and the range are reported. | The agent samples its replies. Between two practice rounds the same setup's mean recall moved by up to 0.12. |
| Decision-model repeats | One run (`final`). | The probability does not depend on sampling. |
| Cost model | Seconds of a step in the engine = θ_c × FLOPs ÷ peak compute + θ_m × bytes ÷ memory bandwidth + g × masks + s, over every pass the step is in (section 5). The third version of 2026-11-26: it replaces a three-constant version without masks, which replaced a six-constant formula, which replaced the first four-constant one. | The user asked for a model fit for publication. Its inputs are physical and it also predicts scans. An independent review of the three-constant version found that θ_c absorbed a cost that only format-constrained tokens have; the mask term removes that. |
| Model target | A step's seconds in the engine: prefill plus decode seconds, as the engine reports them. The server's time outside the engine is measured and reported, not modelled. | The earlier target, request seconds minus queue seconds, mixed the server's own work into the engine's. |
| Model fit | Least squares, with no value allowed below zero. One set of constants from all 24 agent runs. 95% intervals from 200 resamples of whole runs. | Searches in one run share the engine, so they are not independent; runs are. |
| Model error | Constants fitted on two repeats, error measured on the runs of the third. Reported per run, per step, and as model ÷ measured seconds per run. | The first check, every second query of the same run, tested nothing: a test step shared its passes with fitted steps, and its error equalled the fitted error. |
| Model checks | Also: fitted on one thinking mode and tested on the other; fitted without one setup and tested on it; scans and one-article runs, never fitted; each term left out in turn; the charged GPU-seconds against busy seconds. | |
| Adapter-served model | JEV-9B gets its own compute slowdown, set from its 10,000-article scan (2.13; Qwen3.5-9B's scan gives 1.65). | With the agent's constants JEV-9B's scans come out 25% low; its adapter adds only 1 to 2% of FLOPs. With its own constant its other scans are 0.92 to 1.00 of measured. |
| Check runs (submitted 2026-11-26) | The first 30 result queries, thinking off and on. On the H200: Vector setup at 4, 12 and 24 conversations at once (`recheck4`, `recheck12`, `recheck24`), and the one-article and scan runs on 300 articles at 32 (`recheck32`). On an L40S: BM25 setup at 6 conversations (`recheckL6`) and the 300-article runs at 32 (`recheckL32`). None is used to fit. | The review's largest gaps: one load level and one GPU. |
| Second GPU | NVIDIA L40S: 48 GB, 864 GB/s memory bandwidth, 362 TFLOPS dense 16-bit (NVIDIA's specification). | The only other GPU model at CHTC with the CUDA 13 driver, enough memory, and a machine open to all users (gpu4006). |
| Second GPU, setup | BM25, 6 conversations at once. | The embedding model does not fit beside the agent's model in 48 GB. The card's cache holds about 390,000 tokens, against 2,783,236 on the H200, so 12 thinking conversations of about 31,000 tokens each would not fit. |
| Pass logging | The check runs start the agent's server with `--enable-logging-iteration-details`, which logs every pass: requests and tokens read and written, and a time. `thinkfast/trace.py` reads the lines. | A direct measurement of passes, which the model otherwise infers. The flag was confirmed in the vLLM 0.33.0 source. Its effect on speed is checked by repeating the 12-conversation setup with it on. |
| Job options added | `ENGINE` (one more flag for the agent's server), `GPU` and `GPUMEM` (which GPU model a job asks for). Defaults give the earlier behaviour. | For the check runs. |
| Check runs, outcome (2026-11-26) | Jobs 23973 to 23978 finished clean on gpu5001 (H200) and zliu-chtcgpu5000 (L40S). On the H200 the model gives 0.95 to 1.03 of the measured seconds at 4, 12, 24 and 32 at once, nothing refitted. On the L40S it is 6% to 15% high with the H200's constants, and its scan is 23% low. | Tables: `docs/analysis/2026-11-26-tables.md`. |
| The logged pass time is not used | The analysis counts the logged passes in 10-second windows and compares the model's seconds for them with the seconds the engine was busy. The time on each log line is not used as a pass's length. | In the vLLM 0.33.0 source (`vllm/v1/engine/core.py`, `step_with_batch_queue`) the time is the wait for a pass's result, started after the next pass is queued. In the logs a 4,255-token reading pass shows 0.03 ms, and writing passes average less than one read of the weights takes. |
| Constants are per GPU | The model keeps four constants. On another GPU the memory slowdown `θ_m` is refitted from agent runs on that GPU and the other three are kept. A scan there also needs `θ_c` from a scan. | On the L40S, `θ_m` from the other three runs (1.27 against 1.49 on the H200) brings each run within 2% (0.7% to 2.8% per search). The L40S scan is 22% to 24% low with that alone and implies `θ_c` = 2.08 against 1.70. |
| A shared per-pass constant, tried and not adopted | A fifth constant, a fixed time per pass shared by both GPUs, is reported as a comparison only. | Fitted on both GPUs it gives 1.6 ms per pass and puts the L40S within 5%, but each GPU alone prefers none, weight and context bytes show no consistent difference in slowdown within a GPU, and the H200 check runs come out up to 9% high. Two GPUs cannot separate it from a `θ_m` per GPU. |
| Cache block size by GPU | 576 tokens on the H200, 528 on the L40S (server logs). | The engine sizes the block from the memory it has. Cached-token counts are multiples of the block. |
| Comparison models | Seven simpler or freer models, each fitted and tested the same way: tokens in and out; new, cached and written tokens; a request's own tokens with attention terms; written tokens with load terms; all tokens with load terms; FLOPs for reading and bytes for writing; one free constant per kind of FLOPs and bytes. | They stand for per-token pricing, per-request regressions, load-aware regressions, roofline with two efficiencies, and fitted roofline terms. They are our own versions on our step data, not the published systems. |
| Tokens per pass | 8,192, the engine's limit, used to share a pass's weight read among the articles of a scan. | From the server log. |
| Decision-model time | Measured: scan seconds divided by articles. The cost model predicts it as a check; it is not fitted to it. | |
| Best case | The cost model's GPU-seconds for the agent's model to read one article in full passes and write the 13 tokens of the shortest answer, `{"action": "answer", "match": "no"}`, at 32 requests at once. | Calculated, not run. |
| Speed-of-light method | Quail's rule (Modal and CMU, 2026-09-24, https://modal.com/blog/quail-billion-tpm): per module, the larger of bytes ÷ memory bandwidth and FLOPs ÷ peak compute. Written from the post; Quail's code was not reachable. In `thinkfast/roofline.py`. | The user asked for an engine-level bound like Quail's. |
| Speed-of-light hardware | NVIDIA H200: 4.8 TB/s memory bandwidth, 989 TFLOPS dense BF16. | NVIDIA's specification. |
| Speed-of-light model shapes | From `config.json` and the weight-file headers of Qwen3.5-9B at its pinned revision: 32 layers (24 linear attention, 8 full attention), width 4,096, MLP 12,288, 248,320 output scores; 7.94 billion parameters read per pass. JEV-9B has the same shapes. Kev-9B is not covered. | |
| Speed-of-light counts | Counted: weight matrices, keys and values read by full attention, linear-attention state (per layer and sequence, 32 × 128 × 128 32-bit numbers and a small convolution state, read and written each pass). Not counted: activations, normalisation, the state update's arithmetic, sampling, the reply-format mask, JEV-9B's adapter, any CPU work. | The bound errs low, as Quail's does. The state's shape and the engine's behaviour were checked against the vLLM 0.33.0 and transformers source. |
| Engine facts the model rests on | One pass per step mixing reading and writing under an 8,192-token budget; cached input gets no forward pass; the cache resumes only at blocks of 576 tokens for this model; output scores for one position per request per pass. | Checked against the vLLM 0.33.0 source and our server log on 2026-11-26. |
| Inside the engine, measured | Only what the engine reports per request: queue, prefill and decode seconds. Time per module was not measured. | It needs a run with the engine's tracing on; not done. |
| Analysis code | `thinkfast/analysis.py` printed every table of the 2026-11-26 report; its output is `docs/analysis/2026-11-26-tables.md`. Job and server logs are in `logs/`. Removed on 2026-11-29 with `thinkfast/cost.py`; the code snapshot `results/rec.code-081cd0f2161b.tgz` holds both. | The user asked for no dead code; the paper and the current tables do not use them. |
| Pass records (2026-11-27) | The servers of the `rec` runs write one record per forward pass from inside the engine (`thinkfast/passes.py`): the requests in it, their tokens, and the GPU time of each part of the pass. Recording costs 0.6% of passes per second (job 24040, recorder on, off, on, off). | The user asked for costs measured inside the engine, not inferred from request times. |
| Recorded runs | Agent: `rec_r1`, `rec_r2`, `rec_r3`. Scans and one-article runs: `rec`. Settings as in the `final` runs; code snapshot `081cd0f2161b`. Kev-9B is not recorded. | Its server is not vLLM. |
| Activities | Reading: instructions (a conversation's first prompt), earlier conversation (positions below the previous step's prompt length, computed again), own last reply (the next tokens, as many as the reply had outside its reasoning), tool output (the rest). Writing: reasoning (tokens not held to the reply format), action, discarded reply (a reply that could not be carried out), and the pass after the last token. | What the agent is doing. No tokenizer is used, so the end of the own reply is off by about 10 chat-template tokens per step. |
| Split of a pass's GPU time | Every request in a pass takes an equal share of the pass's fixed time. A writing request adds a cost per request and per token of its context. Reading requests take the rest by their tokens. The three constants are fitted for each server on its passes that only write. | Such a pass costs about 5.0 ms + 0.07 ms per request + 10 ns per context token; typical error 1.4 to 2.9%, and 1.7 to 4.1% with another repeat's constants. What a pass with a reader takes beyond its writers' cost all goes to the readers; an independent review estimated that sharing it equally moves 1.4% of GPU time from reading to writing. |
| GPU-seconds at full load | The fixed share is re-rated to the requests per pass a run had while 12 searches were still live. Reported beside the number as run. | An independent review (2026-11-28) showed the as-run number is set by the end of a run, when one or two searches carry each pass's fixed time alone. |
| Shares over repeats | The mean of each repeat's shares, not shares of pooled seconds. Discarded replies are also shown for each repeat. | A repeat with runaway replies dominated the pooled shares. |
| Elapsed time held up by others' reading | For a writing request: what its pass took beyond what its writers alone would have, at most its wait for that pass. | Otherwise other conversations' reading counts as this one's reasoning or writing. A lower bound: results of large reading passes arrive about 29 ms before the GPU time they took is over. |
| Breakdown code | `thinkfast/breakdown.py` prints the breakdown tables; its output for the `rec` runs is `docs/analysis/2026-11-28-breakdown-tables.md`. `thinkfast/check_passes.py` checks a run's pass records against the engine's log and the client's records, and `thinkfast/overhead.py` compares passes per second with the recorder on and off. | Every number in the paper comes from these three. |
| Paper (2026-11-28) | `paper/main.tex` is a measurement study with a cost model: no named system, no coined terms, and each result with its mechanism, an arithmetic check and what follows. The rejected PassCost draft is kept in `paper/old/`. | The user asked for the paper to be rewritten with the breakdown, then rejected a version framed as a new system ("we are not introducing anything new") and one that only quoted metrics. |
| Same number of requests at a time (2026-11-28) | The JEV-9B scan and the BM25 agent are each run at 1, 12 and 32 requests at a time. New runs: `match_c1_jev` and `match_c12_jev` (first 5 result queries, all 10,000 articles), `match_c32_search_bm25` and `match_c1_search_bm25` (100 queries); jobs 24072 to 24075, code snapshot `f346a1ce17cf`. Job 24075 (`match_c1_search_bm25`) finished on 2026-11-29 and passed `thinkfast/check_passes.py`. The levels of 12 for the agent and 32 for the scan are the `rec` runs. | The user asked that batching be controlled: either both systems batch the same way or neither batches. Three levels show no batching, the agent's level and the scan's level. Scans use 5 queries because a time per article needs no full run. Not tuned. |
| Equal-concurrency tables | `thinkfast/breakdown.py --levels` prints the cost of each system at each level, the agent's written tokens with their cost and context at each level, and a scan's passes grouped by the tokens in them. | |
| Review of the run without batching (2026-11-29) | An independent recomputation confirmed the agent's 135.0 GPU-s at one request at a time. Following it, the tables also give the agent's cost as run, the 95% interval of its mean over searches, and a line fit of single-request passes; the paper's decode term counts W passes per reply, not W + 1. | The model's 5.4% miss at one request per pass is two opposite errors (fixed part 7% low, context part 23% high), and the ratios at 12 and 32 overlap within the spread of the searches. |
| Machines, final runs | gpu5001 for all, except `final_r1` Shell and BM25 on gpu5000 and the speed-ratio run on dbrundage-chtcgpu5000. All NVIDIA H200, driver 590.48.01. | The jobs waited for whichever machine opened first. |
| Speed-ratio runs | At most 6 steps per article; one retry if no answer is given. | Not tuned. |
| Speed-ratio sample | 5 queries on 300 articles (`data/collection/check_docs.txt`): the first practice query's 11 listed matches and the first 289 other articles by id. 32 conversations at once. | A time per article needs no full scan. Not tuned. |
