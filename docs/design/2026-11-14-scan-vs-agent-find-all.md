# Design: full scan, cascade and search agent for find-all queries

- **Date:** 2026-11-14
- **Status:** v4, critique rounds complete; approved for implementation by the user on 2026-11-14 (instruction "now implement the design"). The course deadline is still open (section 9)
- **Critiques:** [round 1](critiques/2026-11-14-scan-vs-agent-find-all-r1.md) (not sound as designed: 2 blocking, 8 major); [round 2](critiques/2026-11-14-scan-vs-agent-find-all-r2.md) (sound with changes: 0 blocking, 6 major); [round 3](critiques/2026-11-14-scan-vs-agent-find-all-r3.md) (sound: 0 blocking, 0 major, 10 minor); [round 4](critiques/2026-11-14-scan-vs-agent-find-all-r4.md) (sound: 1 minor, no further revision required). Every finding is answered in section 11.
- **Supersedes:** the initial eight-section draft plan pasted by the user on 2026-11-14 (RQ1 to RQ4, S0 to S3, E0 to E9), and v1 to v3 of this document.

Terms used throughout, each with one meaning:

- **Judge**: a model that reads one document and one query and returns P(yes) from prefill alone, with no decoded text. **Pair**: one (query, document) judgment.
- **N**: documents in the corpus a query runs against. **R**: size of the query's gold answer set.
- **L_d**, **L_q**: tokens of one rendered document and one rendered query.
- **s_doc**: measured GPU-seconds for the judge to decide one pair when one query is scanned without sharing, at the swept engine settings. **C_S0(N)** = N x s_doc. It does not depend on regime: a scan already fills the GPU, so scans of different queries run back to back unless they share a pass (E7).
- **Step**: one model call by the agent. A call may carry several tool calls, executed in order.
- **Thinking mode**: the model's reasoning switch, off or on. Both modes are run as arms (S3-off, S3-on).
- **Lone regime**: one agent run in flight, the whole GPU to itself. This is the latency reading. **Workload regime**: a closed loop of 64 slots, each refilled from the queue of (query, seed) runs for one corpus size and configuration as soon as its run ends. The loop is kept full for every registered run: the queue is shuffled by seed so that seeds of one query are not adjacent, and it is padded with filler runs (the same queue wrapped around under new seeds) from the start if it is shorter than 64 and until the last registered run has ended. Fillers and the first 60 seconds are discarded. Development runs (P7, P9) use the same padded loop. This is the throughput reading.
- **Self-stop**: the step at which the agent first calls `finish()` on its own. If a run reaches the step cap without it, self-stop is the cap and the run is flagged.
- **Last mark**: the step of the run's last new mark in the persist phase (equal to self-stop if nothing is marked after it). **Harness end**: the step at which a rule in F10 ends the run.
- **Agent cost** of a run up to a step: GPU-seconds attributed to that run (section 4.2).
- **K_eq(c)**: the number of top-ranked documents S1 can judge for cost c: floor((c - cost of one retrieval call) / s_doc).
- **Returned**: shown to the agent in any form by a search. **Read in full**: its capped text entered the context.

## 1. Question and claims

For a natural-language query that needs every matching document in a corpus, when does judging every document with a prefill-only judge beat an LLM agent that searches iteratively with a retrieval tool, on GPU cost and on recall? We want the conditions (corpus size, answer-set size, one query or many, latency or throughput) under which each plan wins, how far each real system sits from what an ideal engine would allow, and whether a plain retrieve-then-judge cascade makes the agent unnecessary.

Scope of every measured claim: one H200 GPU; Qwen3.5-9B weights in every arm, **a general 9B model used as an agent**, in both thinking modes; bf16; vLLM 0.33.0; sparse answer sets (CRUMB SetOps, R 1 to 20). The dense collection (SYNERGY+) and a search-trained 30B agent (E10a) are reported descriptively and carry no registered claim.

One decision rule covers every statistical claim: a two-sided paired permutation test on per-query differences, adjusted with Benjamini-Hochberg over the primary family (J5). A claim cell is **supported** if the test rejects in the stated direction, **refuted** if it rejects in the opposite direction, and **not shown** otherwise. Bootstrap intervals are reported for size and never decide these three statuses. C3 has one further status, fixed now because its question is whether the cascade makes the agent unnecessary: a cell that is not shown (neither supported nor refuted) is **no worse** if the 95% bootstrap interval of S1 minus S3 lies wholly above -0.10, the difference this design can detect. A refuted cell stays refuted, with its interval reported. The status applies to recall only, not to the secondary F1 family. Claims with several cells are reported cell by cell and summarised as counts by status.

| # | Claim (falsifiable) | Cells (each one test) | Refuted when |
|---|---|---|---|
| C1 | **Paid in full, the scan finds more.** S0 at C_S0 has higher mean recall than the better agent mode at its harness end, and higher mean F1. | Recall at N = 100K (exact), against the thinking mode with higher development recall at harness end. F1 at N = 10K (exact; F1 at 100K is an estimate and is reported, not tested), against the agent operating point with the highest development macro F1 among the four (two modes, self-stop or harness end), so the agent is not held to a stop point chosen for recall | The agent is significantly ahead. If recall is supported and F1 is not, the result is reported as "more recall at lower precision" |
| C2 | **Where a full scan stops being worth starting.** Delta(N) is the mean over queries of [recall of S3 at self-stop minus expected recall of S0 read in random order and stopped at the same GPU-seconds]. The crossover N_x where Delta changes sign is below 1,000 documents, except for the thinking agent in the lone regime, where reasoning is priced at single-stream decode and N_x lies between 1K and 10K. | Four cells (thinking mode x regime). **Direction rule, frozen now and applied once on development data after E1 and P7, before any evaluation run, and logged in section 11:** if the mean self-stop cost in a cell is at least C_S0(1K), the cell registers Delta(1K) < 0 and Delta(10K) > 0; otherwise it registers Delta(1K) > 0. Under the planning rates that gives Delta(1K) > 0 for thinking off in both regimes and thinking on in the workload regime, and Delta(1K) < 0 with Delta(10K) > 0 for thinking on in the lone regime (5 tests) | A cell rejects against its registered sign |
| C3 | **Cascade at the agent's own cost.** S1, judged to the depth K_eq that the agent's cost buys, has higher mean recall than S3. | N in {10K, 100K} x {self-stop, last mark} x {lone, workload} x {thinking off, on} (16 tests) | S3 is significantly ahead in the cell |
| C4 | **What the agent leaves behind when it stops.** At self-stop, the share of R never returned by any search is larger than the share returned and not marked. | N = 100K, each thinking mode (2 tests) | The returned-and-not-marked share is significantly larger |
| C5 | **Scan engine loss.** The scan's measured cost is within 10x of its ideal-engine bound. | Zero-shot judge on vLLM, single query, 10K documents | Measured / bound > 10 on either of two hosts |
| C6 | **Sharing on the agent's stack.** Judging 64 queries in one document pass costs at most half as much per query as judging one. | Zero-shot judge on vLLM 0.33.0, 2,000 documents | Per-query cost at Q = 64 above 50% of the Q = 1 cost on either host |
| C7 | **Engine model.** A cost model fitted on microbenchmarks predicts held-out GPU-seconds within 25% in the median, for each of three run types: single-query scans at sizes not used in fitting (E4), lone agent runs (E6), workload-regime totals (E5). | H200, vLLM 0.33.0, Qwen3.5-9B | Median absolute error above 25% for a type; the worst case is reported beside each |

Consequences fixed now: if C7 is refuted for lone agent runs, the lone-regime cells of C2 and C3 are decided on the directly measured lone queries only (E6: 20 queries at 1K, 10K and 100K in each mode, where power is low and "not shown" is the likely status) and the modelled version is reported as unvalidated. If C7 is refuted for workload totals, the workload cells are recomputed with an unweighted token split (prefill plus decoded tokens) and a cell is called robust only if its status is the same under both splits. C6's consequence for the crossover (N_x in the workload regime moves up by the inverse of the cost ratio when 64 queries can be batched) is a derived statement, not a measurement.

Reported without a claim: the agent's bound ratios (section 4.3); Kev-9B; reach(rho, cost) curves; F1 for every C3 cell (tested as a secondary family, same rule); SYNERGY+; E10a.

Two analytical results accompany the claims. (1) Under an ideal engine and a clairvoyant agent the scan is cheaper only when N is close to R (section 4.3). (2) **Reading identity:** a step that puts a document's full text into the agent's context costs at least L_d prefill tokens in any regime, and a scan decision costs L_d + L_q, so K_eq is never less than about 0.92 times the number of documents the agent read in full. At equal cost the cascade always judges nearly as many documents as the agent read; the agent can only win by choosing better ones.

Strongest objection to each claim if the result comes out as hoped, and where this design answers it:

- C1: "Your agent is a strawman." -> both thinking modes run as arms with three seeds; stop is recorded but not obeyed (F9); end-of-run rules are checked for binding (P9); a stock agent is must-run (E9b); a search-trained 30B agent is a should-run with its card already read (E10a); the scope sentence above goes wherever C1 and C3 are stated.
- C1, C3: "QUEST labels are incomplete, and recall alone rewards returning more." -> recall is on human-verified positives; F1 is tested for C1 where it is exact and reported for C3; precision is corrected by adjudication (E8); thresholds are set per corpus size (E5s).
- C2: "The crossover is an artefact of caps, rates or regime." -> the claim is on self-stop cost; runs with no `finish()` are flagged and counted (F9); both regimes and both modes are registered, including one cell where the scan is predicted to win and three where it is predicted to lose.
- C3: "You registered the regime and the configuration that flatter the cascade." -> all 16 cells are registered, and section 7 predicts "not shown" for several. "K_eq uses a modelled cost." -> workload totals are measured, lone costs are checked on measured runs, and both are recomputed at 0.75x and 1.25x.
- C3: "The persist-end cost includes ten idle steps your harness forced." -> the registered cost is at the last mark; the harness-end reading is reported beside it (F10).
- C4: "Selection looks fine only because the agent read full documents." -> same capped text as the scan (G2); "returned" and "read in full" are both logged.
- C6: "Sharing needs all queries up front." -> stated as the claim's condition; index amortization over time is shown on the same axis (section 4.2).
- C7: "Fitted to the runs it explains." -> fitted on microbenchmarks only, tested per run type.

## 2. Arms

J is the judge. Every arm that uses J reads the same cached decisions.

| Arm | What it is | Compared with | The one thing that differs | Held equal |
|---|---|---|---|---|
| S0 Full scan | J on all N documents | S1 | Candidate set: all N instead of the top K | Judge, threshold, text, engine |
| S1 Retrieve-then-judge | Ranking for the original query; J on the top K; K swept offline | S2 | Candidate generator: one static ranking instead of agent-written queries | Judge, threshold, retriever, index, text |
| S2 Agent proposes, judge decides | Agent writes searches; each newly returned document is judged by J; the agent sees titles and verdicts, not document text | S1 | (as above) | (as above) |
| S3-off, S3-on Native agent | Agent writes searches, reads document text in context and marks matches itself; thinking off or on | S3r; each other | Who selects: the agent in context instead of J. Between the two: thinking mode | The candidates (its own trace), text, model weights |
| S3r Replay (diagnostic, offline) | J applied to every document an S3 run's searches returned | S3 | (as above) | (as above) |
| R0 Retrieval only (offline) | Top K of BM25, dense and fused rankings with no LLM | S1 | No judge | Ranking |
| S1s Stopping-rule cascade (offline, should, N <= 10K) | S1 with K chosen per query: (a) stop after m consecutive judged batches with no positive; (b) a recall-target threshold on the retrieval score in the style of SUPG/BARGAIN, with J as the oracle. This is the cascade that pays a stopping cost, as the agent does | S1 at a fixed K | How K is chosen | Everything else |
| CAL (offline, should, N <= 10K) | Continuous active learning in the AutoTAR style: a TF-IDF logistic model retrained on J's decisions picks the next batch to judge | S1 | Ranking adapts to J's decisions | Judge, text |

S0 against S3 is the headline contrast and differs in several things at once; the intermediate arms attribute the difference: S0 to S1 (how many are judged), S1 to S2 (who generates candidates), S3r to S3 (who selects).

**Zero-shot Qwen3.5-9B** is the judge for every claim: same weights and engine as the agent. **Kev-9B** (should-run) shows what a purpose-built decision model adds; it is on a different checkpoint base and server, so it is run at N <= 10K, compared with its own bound, and never placed on the agent's cost axis.

A proponent's description of each arm:

- S0: "A current 9B model on the engine's native prefill-only path, prompt tuned on development queries, threshold set on development data for each corpus size, engine settings swept for prefill throughput."
- S1: "The strongest open dense retriever in common use, fused with a tuned BM25 unless a single ranker is better on development data, and the same judge as the scan."
- S3: "Native tool calling at the model's recommended sampling settings, run both with and without thinking. A find-all system prompt, deduplicated results, the same document text the scan reads, a mark tool so nothing is lost at the end, up to 150 steps, a nudge to keep going when it tries to stop, and a memory that keeps what it marked and what it searched for without re-reading. Results per search and evidence mode were picked per thinking mode from a grid that included the stock k = 5 design."
- S2: "The agent does what agents are good at, writing and revising searches, and hands reading to a batched judge."

## 3. Decisions

Evidence labels: **cited** (source read this session, number in brackets), **pilot** (to be measured by the named pilot), **assumed**, **derived** (computed here). Status: open / provisional / locked. Nothing is locked before approval.

### A. Claim and scope

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| A1 | Claims | One "scan beats agent" claim; a family by mechanism | C1 to C7 | Nearest prior work: agents reach 2.5 to 14% recall on find-all questions, with no scan arm and no GPU costing [7]; a code agent against semantic filters on a 250-email find-all filter, costed in dollars (recall 46% against 97%) [55]; a full scan against hybrid retrieval plus the same judge inside one long document, where the cascade was ahead on evidence coverage [42]; exhaustive-list benchmarks that name premature stopping as the failure [56][34]. None opened compares at the same weights, in GPU-seconds, across 100 to 100K documents | neither | everything | provisional |
| A2 | What "beats" means | Recall at equal cost; cost at equal recall; whole frontier | Recall-versus-cost on an absolute GPU-seconds axis for every arm: S1's curve by sweeping K, and for the agent the trajectories of both thinking modes plus every development grid cell placed on the same axis (section 6). Claims use recall, and F1 where exact, at stated costs: the full scan's (C1) and the agent's own (C2, C3) | TAR practice reports gain curves [9][44] | neither | C1 to C3 | provisional |
| A3 | Corpus sizes | Full 325K only; three decades; half-decades at the small end | CRUMB: N in {100, 300, 1K, 3K, 10K, 100K}. Three seeds and both thinking modes at 1K, 10K and 100K; the better mode also at 100 (three seeds) and at 300 and 3K (one seed, to place N_x) | Derived (section 9): a self-stop costs as much as scanning between 10 and about 2,700 documents depending on mode and regime, so the crossover can fall anywhere from below 100 to a few thousand; 100K is where agents are known to struggle [16] | neither | C2 | provisional |
| A4 | Answer-set sizes | Sparse only; dense only; both | Claims on sparse sets (CRUMB, R 1 to 20). Dense sets (SYNERGY+, R in the tens to hundreds) are descriptive | On the dense collection the agent can be shown most whole corpora within its step cap, so the comparison there is about who selects, not about search (critique r2-6) | neither | scope | provisional |
| A5 | One query or a workload | One; many; both | Both: single-query cost is the default; sharing across Q is its own experiment (E7) | Kev and the engine's decision API compute the document state once for many questions [10][22] | sharing favours scan | C6 | provisional |
| A6 | Static or changing corpus | Static; changing | Static. Index build is still measured and charged in the cold accounting | A changing corpus would add index maintenance for S1 to S3 and nothing for S0 | static favours agent and cascade | generality | provisional |
| A7 | GPUs | One; several | One H200 | Scope and budget; a scan scales out and a single agent query does not, stated but not measured | one GPU favours agent | generality | provisional |
| A8 | Latency or throughput | One; both | Both regimes as defined in the terms list; every cost claim is registered in both | Concurrency makes decoded tokens cheaper and leaves prefill unchanged, so the two regimes differ by at most about 2 to 3 times for a non-thinking step and by more for a thinking one (section 9) | lone favours scan when the agent thinks | C2, C3 | provisional |

### B. Task and ground truth

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| B1 | "Matches the query" | Dataset label; team judgment | CRUMB: gold = every document with a released relevance label of 1 or 2 for the query; the few rows labelled 0 are dropped. Recall on label-2 documents alone is reported as a second line. SYNERGY+: record included at title-and-abstract screening | The released SetOps labels are graded: 2,469 of grade 2, 1,009 of grade 1 and 5 of grade 0 over the 423 evaluation queries, and the paper's 8.22 relevant per query counts grades 1 and 2 together; what each grade means is not stated in the paper or card (round 2 reviewer's count from the released files) [2]. QUEST's relevance pilot had Fleiss kappa 0.43 [1] | neither | all quality numbers | open (P1 prints the grades and looks for their definition) |
| B2 | Completeness of answer sets | Require complete by construction; accept verified positives plus audit | Accept that CRUMB gold is verified but incomplete; recall on verified positives; precision corrected by adjudication (B3). This departs from the project's first dataset criterion and is the main construct threat | QUEST authors found 28.8% of sampled classifier false positives were in fact relevant and say systems "may be incorrectly penalised" [1]; a later audit found "a significant number of issues" [3] | incomplete gold lowers measured precision of whichever arm returns more true matches | precision, F1 | provisional |
| B3 | Label audit | None; small sample; pooled adjudication | Must-run E8, on CRUMB evaluation queries. Disputed positives are documents outside gold that S0 returns at tau_F1(N) among judged documents, or that an S3 run marks; "rejected" gold documents are those below tau_F1(10K). Two frames, 400 documents in all. At 10K, where C1's F1 is tested and everything is exact: 75 scan-only (S0's positives at tau_F1(10K)), 75 agent-only (marks of the operating point C1's F1 cell uses) and 75 in both. At 100K, for description: 50 scan-only (25 from the top-ranked stratum and 25 from the tail, weighted 1 and 10) and 50 agent-only. Plus 75 gold documents the judge rejects. Two team members label MATCH / DEBATABLE / NO_MATCH blind to source; a third breaks ties; kappa reported. Debatable items are removed from both gold and predictions in the corrected scores | Pooling plus adjudication is how incomplete judgments are handled [9]; the three-way label follows the QUEST-LOFT audit [3]; about +/- 11 points per stratum of 75 (derived) | neither | precision, F1, recall ceiling | provisional |
| B4 | Retrieval unit | Passage; whole document | Whole document | Labels are document-level [2][4] | neither | none | provisional |
| B5 | How much of each document is read | Full; fixed cap | First L_cap tokens of "title, newline, text", same for every arm and the index. L_cap = smallest of {512, 1024, 2048} for which both development recall and development F1 of the judge (each at that cap's own threshold) are within 0.02 of the 4096 values, also checked on the two set-difference templates alone | pilot P2. QUEST documents average 452 words, 655 for books [1]; cutting text can remove the evidence for an excluded property and raise false positives | a short cap lowers scan cost; the rule guards quality on both sides | cost of every arm, recall ceiling | open (P2) |
| B6 | Cleaning | As shipped; strip further | As shipped; rendered text is searched for gold category strings as a leakage check | QUEST strips category labels [1] | neither | all quality | provisional |
| B7 | Evidence beyond what is read | Count as miss; exclude | Count as a miss for every arm; E8 estimates the share | About 30% of QUEST entities have only partial evidence in the document [1] | neither | recall ceiling | provisional |

### C. Datasets

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| C1d | Sparse collection | Raw QUEST; CRUMB SetOps; TRQA-Ecommerce; LIMIT; BrowseComp-Plus | CRUMB `set_operation_entity_retrieval`, full-document corpus (HF `jfkback/crumb`, pinned revision) | 423 evaluation and 47 validation queries, films and books, 325,505 documents [2]. LIMIT has exactly 2 answers and is synthetic [52]; BrowseComp-Plus judges only verified evidence [16] | neither | C1 to C4 | provisional |
| C2d | Dense collection (descriptive) | SYNERGY v1; SYNERGY+; CLEF TAR 2019 | SYNERGY+ at a commit pinned in P1: the reviews with at least one title-and-abstract inclusion, records with a released abstract only. Fallback if P1 cannot build it from a pinned public source: CLEF TAR 2019 Task 2 abstract-level judgments [8] | The repository's label files carry `label_abstract_included` for all 119 reviews, with at least one such inclusion in 54 (16,574 abstract-stage against 4,231 final inclusions), confirmed by the round 2 reviewer from the files. Those 54 have a median of 2,442 records and 232 abstract-stage inclusions; abstracts are released for about a third of records, so the median usable review is on the order of 800 records [4][58]. Final-inclusion labels are about four times stricter than an abstract shows [4]. Zero-shot LLM ranking works on SYNERGY v1 [5] | neither | description of dense sets | open (P1 prints per-review N and R after the filter; if the median N is under 1,000 the report says this collection does not test scale) |
| C3d | How many collections | One; two; three | CRUMB for claims; SYNERGY+ descriptive; TRQA-Ecommerce named as the contingency if E8 trips its rule (section 6) | TRQA-Ecommerce is synthetic and complete by construction, but its queries are aggregation questions that would have to be recast and its labels have no human validation [7] | neither | generality | provisional |
| C4d | Roles | | CRUMB validation queries for tuning, evaluation sample touched once. SYNERGY+: 10 development reviews drawn by seed from the official training split (stratified by size tercile); every other eligible review is evaluation (about 40) | An official review-level 80/20 split ships with the data [58]; using only its test fifth would leave about 11 units | neither | all | provisional |
| C5d | CRUMB corpus construction | Shared corpus containing all gold; per-query corpus | Per-query corpus = shared random base B_N plus that query's gold documents. Bases are nested (B_100 inside B_300 ... inside B_100K), drawn with a recorded seed from documents that are (i) gold for no development or evaluation query and (ii) not in the original QUEST answer set of any sampled query. Prevalence is exactly R / N | Derived: a shared 1K corpus would have to hold about 820 gold documents. Consequence, stated so it is not read as a finding: with random bases N changes prevalence and the count of chance near-misses, not the nature of the documents | neither | C2 | provisional |
| C6d | A harder base | None; second random draw; hard base | One extra 10K base built from the dense nearest neighbours of every evaluation query's gold documents, shared across queries, for offline arms and one S3 seed | A second random draw would be exchangeable with the first; the real threat is that random bases hold few near-misses | neither | generality of C1, C3 | provisional (should) |
| C7d | SYNERGY+ inclusion rule | All; filter | After restricting to records with abstracts, drop reviews with fewer than 5 positives or fewer than 200 records, before the split and before any model run | Rule fixed in advance | neither | unit count | open (P1) |
| C8d | Training exposure | Ignore; avoid; measure | Measure: closed-book probe asking the 9B model to list answers with no retrieval (E9d). Wikipedia and PubMed-indexed abstracts are probably in training data | Closed-book exact match on a Wikipedia find-all set was 10 to 30% for a frontier model and 1.7% on synthetic data [7] | exposure helps both arms' judgments and the agent's query writing | generality | provisional |
| C9d | Licence and build | | CRUMB is CC BY-NC 4.0; SYNERGY+ is CC0 or CC BY by record; both built on the laptop and uploaded to /staging | [2][58] | neither | none | provisional |

### D. Queries

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| D1 | Source of query text | Team-written; dataset | Dataset text unchanged. CRUMB: the crowd-paraphrased query. SYNERGY+: the review's `eligibility_criteria` text, preceded by its research question if the pinned source ships one | [1][2]; the repository's `datasets.toml` has eligibility criteria for nearly every review and no research-question key [58] | neither | none | open (P1 prints the fields and their token lengths) |
| D2 | Number of CRUMB evaluation queries | 50; 100; all 423 | 100 at every N, drawn as two seeded halves A and B of 50, stratified by domain and by R (gold as in B1) in {1 to 2, 3 to 9, 10 to 20}; queries with no gold are excluded before sampling. Development and evaluation R distributions are reported side by side | Power for a paired mean-recall difference of 0.1 with per-query SD 0.3 at n = 100 is about 0.9 (derived); power curves for 25, 50 and 100 topics [48]. Development queries have smaller answer sets (mean 6.45 against 8.23) [2] | neither | power of C1 to C4 | provisional |
| D3 | SYNERGY+ units | | C4d | | neither | description | open (P1) |
| D4 | Query types | | Report by R bucket and domain, and by QUEST's seven set-operation templates if CRUMB keeps the field | [1][2] | neither | breakdowns | open (P1) |
| D5 | Revising queries | | Never. A query is dropped only for a data fault found before any model run | project rules | neither | none | provisional |
| D6 | Paraphrase sensitivity | Measure; skip | Skip; stated as a limitation | Budget | unknown | generality | provisional |
| D7 | Same query for all arms; agent may rewrite | | Same text to every arm. The agent may write any search string | | rewriting favours agent | none | provisional |

### E. Scan arm

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| E1s | Judge models | Jev API; Kev-9B; JEV-9B; Laya; zero-shot Qwen3.5-9B | Zero-shot `Qwen/Qwen3.5-9B` (all claims); `jaredpalmer/kev-9b` at Hub commit b5d8c18e (should-run, N <= 10K). Not used: Jev (closed, hosted only), JEV-9B (distilled from Jev outputs, unclear terms), Laya (421M encoder, below majority baseline zero-shot) | [10][11][12][13][14] | neither | C5, C6 | provisional |
| E2s | Read-out, zero-shot | Generated answer; one token with logprobs; engine decision endpoints | A prefill-only yes/no read through vLLM's decision API: `/v1/systemone` with yes/no questions (at most 64 per request), or `/v1/decisions` with a two-way choice, whichever P3 shows returns unrounded label probabilities and the label mass on this model. Fallback: `max_tokens=1`, raw logprobs, top 20, no structured outputs | The endpoints are new in 0.33.0; label mass is documented for `/v1/systemone` [22]; structured outputs renormalise logprobs in an open bug [23] | native path is the scan's intended interface | scan cost and quality | open (P3) |
| E3s | Read-out, Kev | | Its own server at the pinned commit, bf16, default calibrated temperature | [10] | neither | Kev numbers | provisional |
| E4s | Prompt and layout | Query first; document first | Document first, then the question. One instruction wording per dataset, at most 5 revisions on development data | The decision API and Kev are state-first [10][22]; document-first is the only layout that lets queries share a document pass | document-first favours scan under sharing | C6; quality | provisional (P3 records the query-first difference) |
| E5s | Threshold | Fixed 0.5; one tuned value; tuned per corpus size | tau_F1(N): maximises development macro F1 (mean of per-query F1, the metric that is tested) at corpus size N. Exact for N up to the development base size (10K, or 5K under P4's no-reuse branch); for any larger N by the pooled-tail form of the stratified estimator of section 6, which does not pull the threshold down. tau_R(N): largest threshold with pooled development recall >= 0.95, reported as the high-recall point. Native 0.5 is a reference. All thresholds are fixed in E0, before any evaluation run | With one pooled threshold, a false-positive rate of 5 in 10,000 gives precision 0.92, 0.55 and 0.11 at 1K, 10K and 100K. Recall-targeted thresholds miss their target on about half of topics [6] | tuning favours scan; it is the scan's analogue of agent tuning | C1, C3 | provisional |
| E6s | Calibration across queries | Per-query; pooled | One threshold per dataset and N; per-query spread of the best threshold reported | | neither | precision | provisional |
| E7s | Batch and token budget | Engine defaults; swept | Sweep `max_num_batched_tokens` over {8192, 16384, 32768, 65536, 131072}, client concurrency over {64, 256, 1024}, and `--performance-mode throughput` on and off in E1; use the fastest | Server default on this GPU tier is 8,192 tokens per step [20] | sweep favours scan; the agent gets its own (H6) | scan cost | open (E1) |
| E8s | Reading order under a budget | Random; retrieval order | S0 is charged in random order: its expected recall after cost c is min(1, c / C_S0) times its final recall. Retrieval order is S1 and pays for the ranking | | neither | C2 | provisional |
| E9s | Context length | | L_cap + L_q + template; no document is split | B5 | neither | none | provisional |
| E10s | Stability of decisions | Batch-invariant mode on; off and measured | Off. Each pair is judged once, cached, and every arm replays the cache. P8 scores 2,000 pairs twice under different batch composition and reports the flip rate at each threshold | Decision probabilities can differ with batch composition and cache hits [22][24] | neither | noise floor | provisional (P8) |

### F. Agent arm

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| F1 | Model | Qwen3.5-9B; gemma-4-12B; search-trained models | `Qwen/Qwen3.5-9B` at sha c2022362, same weights as the judge. E10a adds `Alibaba-NLP/Tongyi-DeepResearch-30B-A3B` as an uncontrolled check | Qwen3.5-9B scored above sub-10B peers on a public index [17] but has no published retrieval-agent result. On BrowseComp-Plus with the same dense retriever, search-trained or high-reasoning open models of 8B to 30B reach 49 to 76% evidence recall, and a general 32B model reached 7.8% with under one search per query [16] | a general 9B agent may be weak, which favours scan; the scope sentence says so and E10a checks | C1, generality | provisional |
| F2 | Loop | Framework; custom JSON; native tool calling | Native tool calling through vLLM (`--enable-auto-tool-choice --tool-call-parser qwen3_coder`), tool results in the model's own format | [14][19] | intended interface | fairness | provisional |
| F3 | System prompt | | Written by the team: the find-all goal, the tools, "vary your searches; a search returns only documents you have not seen; there is no limit on searches, and missing a match is worse than one more search; call finish when you believe you have found every match". No budget figure. At most 5 revisions, development queries only, each logged with its effect on the self-stop step | | effort matched with E4s | C1, C2 | provisional |
| F4 | Tools, S3 | search only; search + read; search + mark + finish | `search(query)`, `mark_relevant(ids)`, `finish()`. A `read(id)` tool exists only in evidence mode (b). `finish()` must be the only call in its step; sent with other calls it is ignored with a message saying so, and the other calls run | Published agents collect answers from final text or from everything surfaced; none uses a mark tool [16][36][50]. Final-text collection would force decoding long id lists and gives no anytime curve | mark tool favours agent; private choice, checked by E9b | C1 | provisional |
| F5 | Retriever and index | BM25; dense; fused | The same ranking function as S1 (K1 to K3) | | neither | coverage | provisional |
| F6 | Results per search k | 3 to 50; agent-chosen | Fixed k chosen in P7 per thinking mode from {5, 10, 20}, each limited to what fits the per-step bound of F11: k = min(k, floor(8,000 / L_cap)) in evidence mode (a). Cells that coincide after P2 fixes L_cap are dropped. Every tool result states how many documents it returned | Published setups use 3 to 10 [16][50]. Under the rule the mode (a) cells are 5, 10 and 15 documents at L_cap = 512, 5 and 7 at 1024, and 3 at 2048, so the grid has up to 6 cells per mode | P7 picks what is best for the agent | agent cost | open (P7) |
| F7 | Text per result | Snippet; full capped text; snippet plus read tool | Evidence modes in the grid: (a) the same capped text the scan reads; (b) first 256 tokens plus `read(id)` returning the capped text | BrowseComp-Plus shows the first 512 tokens; a document-fetch tool added 8 points in its ablation [16] | (a) costs the agent prefill; (b) may judge on less text | C4 | open (P7) |
| F8 | Repeats | Allowed; unseen only | Unseen only: each search returns the next documents for that query string that this run has not been shown | Recognised but rare; a non-deduplicating agent is criticised for wasting context [38] | agent | coverage; checked by E9b | provisional |
| F9 | Stop rule | Obey finish; ignore finish; both | Both from one run: the first `finish()` is recorded as self-stop; the harness answers it, as the tool response to that call, with "Budget remains. Search differently for matches you may have missed.", and the run continues until a rule in F10 ends it. The share of runs that never call `finish()` is reported per arm; if it exceeds 20% in a cell, that cell's self-stop results are labelled cap-bound | Agents issue about the same number of searches whatever the answer-set size [7]; left to stop, a general 32B model made 0.94 search calls per query and a 20B model 1.9 at low and 23.9 at high reasoning effort [16]. Sending the nudge as a tool response avoids a new user turn, which the chat template would treat as a boundary for dropping earlier reasoning [14] | persist favours agent recall | C1 to C3 | provisional |
| F10 | End of a run | Step cap only; cost cap; stall rule | Before self-stop: only the step cap (150). After self-stop: the run ends at the first of the step cap, 10 consecutive steps with no new mark, or every document in the corpus having been returned. No cost cap. C3's registered persist cost is at the last mark; the harness-end reading, which includes the stall window, is reported beside it | Published caps run from 4 to 300 turns [36][37]. The stall window is a stopping cost the harness imposes, and S1 at fixed K pays none (critique r2-8); S1s is the cascade that does. 150 and 10 are provisional | caps bind against the agent; P9 measures how often | C1, C3 | open (P9: if more than 20% of development runs are still marking in the 10 steps before the cap or stall, raise it) |
| F11 | Memory between steps | Full transcript; keep last m steps; stubs for everything seen; compact to marked-only | Append-only transcript of tool calls and tool results. **Per-step bound:** the tool results of one step are capped at 8,000 tokens; documents past the cap are not returned and stay unseen. **Compaction:** when the prompt exceeds C_max = 24,000 tokens, all earlier tool results are replaced by one block: the marked documents (id and title), the count of documents seen and not marked, and the list of past search strings. If that block alone exceeds 8,000 tokens the titles are dropped. **Reasoning** is kept the way the model's own chat template renders a tool loop: the reasoning of every step since the last compaction stays in the prompt (the harness passes the engine's `reasoning` field back under the name the template reads), and it is dropped at compaction with the tool results. Tokens prefilled again because of a compaction or a nudge are logged as harness-induced | Compacting old tool results past a threshold is common practice [37]. Stubs for every seen document would themselves pass C_max within 20 to 110 steps (critique r2-5); results are unseen-only, so rejected ids need not be kept. The model's template drops reasoning only for turns before the last user message and keeps it for the tool-loop turns after it, so keeping it is the native behaviour (round 3 reviewer's reading of the template) [14]; kept reasoning is already in the cache from decoding, so it adds little prefill. The largest prompt is then C_max plus one step's results plus one reply, about 40K tokens. C_max from memory: 141 GB x 0.90 = 127 GB, minus about 18 GB of language-model weights and 17 GB for the embedding model, leaves about 92 GB for KV; at 32.8 KB per token and 64 slots that is about 44K tokens per run, so 24K leaves room for one full step | neither | agent cost | provisional |
| F12 | Reply cap | | 1,024 generated tokens per step with thinking off, 8,192 with thinking on; P7 reports the share of replies cut and raises the cap if above 1% | | neither | malformed rate | open (P7) |
| F13 | Malformed replies | End run; retry | An unparseable call gets an error tool message and counts as a step; three in a row end the run, flagged, with marks kept. Every event is counted and timed | project rules | symmetric with scan retries | C1 | provisional |
| F14 | Sampling and seeds | Temperature 0; model-card sampling | Model-card settings per mode (non-thinking 0.7 / 0.8 / top_k 20; thinking 1.0 / 0.95 / top_k 20), 3 seeds per query. Presence penalty: card value 1.5 or 0, whichever gives fewer malformed calls in P7 | [14]; published agents mostly sample at 0.7 [7][50] | neither | variance estimate | provisional |
| F15 | Thinking | Off; on; chosen by pilot; both as arms | Both modes are arms with three seeds at 1K, 10K and 100K. k and evidence mode are chosen separately for each in P7. The "better mode" used by C1 and for the extra corpus sizes is the one with higher development recall | Thinking is the model's default [14] and the largest known lever on both recall and cost for search agents [16]; selecting one mode on recall alone would hand the cascade several times the depth in the equal-cost claims (critique r2-3) | neither | C1 to C4 | provisional |
| F16 | Context window | | Model native 262,144; effective bound is C_max plus one step | [14] | neither | none | provisional |
| F17 | Runs in flight | | Workload regime: the padded closed loop of 64 slots (terms list). Lone regime: one run at a time, for the first 20 queries of half A in stratified order, one seed, at 1K, 10K and 100K in each thinking mode | budget; A8 | neither | C2, C3 | provisional |
| F18 | The agent's answer | Final list; marked set | The set of marked ids at a given step; marks are final | | neither | C1 | provisional |
| F19 | S2 specifics | | Tools: `search(query)`, `finish()`. Each search returns k_S2 new documents as (id, title, verdict of J at tau_F1(N)); no document text enters the context. k_S2 from {20, 50, 100} in P7; thinking mode as the better mode; end-of-run rules as F10, with "no new mark" read as "no new document judged positive". A verdict not yet in the cache is obtained by a live judge call on the same server. S2's cost is defined as its attributed agent cost plus s_doc for every document judged for it; the measured total of an S2 workload run is used only to check that definition | Candidate generation followed by per-candidate evaluation is the shape of a commercial find-all pipeline [35] | neither | S1 against S2 | provisional |

### G. Parity between arms

| ID | Decision | Choice | Evidence | Favours | Status |
|---|---|---|---|---|---|
| G1 | Same model | Yes for every claim (zero-shot judge and agent share weights) | [14] | neither | provisional |
| G2 | Text per document | Identical rendering and cap for judge, agent (mode a) and index | B5 | neither | provisional |
| G3 | Tuning effort | Scan: 5 prompt revisions, cap pilot, thresholds per N, engine sweep. Agent: 5 prompt revisions, 6 grid cells per thinking mode, engine sweep. Cascade: BM25 parameters and fusion choice | section 5 | balanced | provisional |
| G4 | Tuning data | Development only for all | section 5 | neither | provisional |
| G5 | Fixed costs | Model load excluded for all. Index build excluded in the headline (favours S1 to S3) and charged in the cold accounting | section 4.2 | headline favours agent and cascade | provisional |
| G6 | Would proponents endorse it | See section 2. Their first requests, thinking and a search-trained model, are an arm and E10a | | | provisional |
| G7 | Failures | Retries and repairs are timed and counted for every arm | | neither | provisional |

### H. Engine and hardware

| ID | Decision | Options considered | Choice | Evidence | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| H1 | Engine | vLLM; SGLang; Kev server; Quail | vLLM for the zero-shot judge and the agent; Kev's own server for Kev | vLLM supports Qwen3.5 and has decision endpoints [18][19][22]; SGLang's decision path needs a nightly [53]; Quail does not support this model [26] | neither | C5 | provisional |
| H2 | Version | | vLLM 0.33.0, confirmed with `pip show` in the image, image digest recorded | Latest stable on 2026-11-02 [18] | neither | reproducibility | provisional |
| H3 | One stack | | Judge and agent on the same server build and flags apart from H6 | | neither | C2, C3, C5 | provisional |
| H4 | Server or in-process | | OpenAI-compatible server on localhost for both arms; client overhead is inside the measurement for both and measured in E1 | Tool-call parsing and the decision endpoints live in the server [19][22] | neither | C5 | provisional |
| H5 | Precision | | bf16 everywhere | Kev bf16 differs from its fp32 path by up to 0.03 in probability [10] | neither | Kev quality | provisional |
| H6 | Engine settings | Shared; per workload | Per workload, each from a declared sweep in E1: scan per E7s; agent sweeps `max_num_seqs` in {64, 128, 256}. Common: `--language-model-only`, prefix caching explicitly on, memory split 0.78 of the device to the language-model server and 0.15 to the embedding model, started in that order, the second only after the first is healthy; embedding server limited to 8,192-token inputs | Defaults differ by workload [20]. Prefix reuse on this model's linear-attention layers resumes only at block boundaries; the one measured block size (528 tokens) is from an old release on the 4B model, later flags changed the behaviour, and nothing is established for the 9B on 0.33.0 [21][57]. When KV space runs short the engine preempts and recomputes requests [21] | each arm gets its best | C6, budget | open (P4) |
| H7 | GPU | L40S; A100; H100; H200 | One H200 (139 to 141 GB), whole device, anchored device-name match excluding the NVL variant, no partial GPUs | CHTC lists 60 H200s, 34 in the open pool, and four NVL units as backfill only; 4.8 TB/s [27][28] | neither | all timings | provisional (needs a live `condor_status`) |
| H8 | Host variation | Every timing twice; a stated subset | Two hosts for: E4 at 10K, E7 at Q in {1, 64}, the E6 concurrency sweep, and one S3 workload run at 10K. The between-host ratio is reported and applied as an uncertainty to other timings | budget | neither | C5 to C7 | provisional |
| H9 | Warm-up | | 200 requests per server start, excluded for every arm; E1 checks that throughput is flat after it | assumed | neither | timings | provisional |

### I. Metrics and cost

| ID | Decision | Choice | Evidence | Favours | Status |
|---|---|---|---|---|---|
| I1 | Quality in claims | Per-query recall against gold and per-query F1 (0 when nothing correct is returned), macro-averaged over queries. Precision is reported micro-pooled and macro over queries with a non-empty return | Set-valued answers are scored with set precision, recall and F1 [56] | neither | provisional |
| I2 | Recall targets | reach(rho, c) = share of queries (mean over seeds of the per-seed indicator) with recall >= rho by cost c, for rho in {0.8, 0.9, 0.95}; descriptive | 0.8 is the e-discovery convention and 0.95 the systematic-review one [43] | neither | provisional |
| I3 | Secondary quality | Adjudication-corrected precision and F1; the agent decomposition (section 6); WSS at each target for ranked arms | [43] | neither | provisional |
| I4 | Cost unit | GPU-seconds on one H200 held exclusively | matches the operator's cost | neither | provisional |
| I5 | Costs at which arms are compared | The full scan's cost (C1); the agent's own cost at self-stop and at the last mark (C2, C3). Curves use a log axis of absolute GPU-seconds from one agent step to C_S0(N) | | neither | provisional |
| I6 | Common unit | Prefill-token equivalents: uncached prefill tokens + E_d x decoded tokens, with E_d from section 4.3 for bounds and from the fitted model for measurements | derived | neither | provisional |
| I7 | Memory | Derived from configuration (KV bytes per token x tokens in flight, plus fixed recurrent state) and checked by lowering the reserved fraction until throughput drops | project rules | neither | provisional |
| I8 | Supporting | Tokens prefilled, cached and decoded; cache hit rate and preemption count from the engine's counters and log [25]; GPU idle fraction; steps; self-stop step distribution; share of runs ended by each rule; share with no `finish()` | | | provisional |
| I9 | Left out | Human reading time for returned false positives; electricity; multi-GPU scaling | stated | | provisional |

### J. Statistics and protocol

| ID | Decision | Choice | Evidence | Status |
|---|---|---|---|---|
| J1 | Unit | The CRUMB query. For an agent, a query's value is the mean over its 3 seeds of the per-seed metric | | provisional |
| J2 | Units | 100 CRUMB queries at every N | D2 | provisional |
| J3 | Repeats | 3 seeds per agent arm at 1K, 10K, 100K (and at 100 for the better mode). Scan decisions once, with P8's flip rate as the noise estimate. Timings per H8 | | provisional |
| J4 | Test and interval | Decision: two-sided paired permutation test (sign-flip, 10,000 draws) on per-query differences. Size: 95% percentile bootstrap interval over queries. The interval is never the test | Paired t and permutation tests are recommended and the bootstrap-shift test is biased toward small p-values [48] | provisional |
| J5 | Multiple comparisons | Primary family, Benjamini-Hochberg at 0.05: C1 (2), C2 (5 under the planning rates; 4 to 8 once the frozen direction rule is applied, at which point the family size is fixed and logged), C3 (16), C4 (2); 25 tests as planned. Secondary family, same rule, reported separately: F1 for the 16 C3 cells. Everything else is descriptive | Correction is needed and Benjamini-Hochberg is the best calibrated at this size [49] | provisional |
| J6 | Split | Fixed by seed before any model run (section 5) | | provisional |
| J7 | Predictions | Section 7 | | provisional |
| J8 | Exclusion and rerun | A run is rerun only for an infrastructure fault found by the validator (eviction, out-of-memory, server crash, wrong device), never for its outcome | | provisional |
| J9 | Timing claims (C5 to C7) | Decided by the stated threshold; C5 and C6 on both hosts; no significance test | | provisional |

### K. Baselines and ablations

| ID | Decision | Choice | Evidence | Status |
|---|---|---|---|---|
| K1 | Dense retriever | `Qwen/Qwen3-Embedding-8B`, documents embedded on the capped text, queries with the card's instruction format; exact inner-product search on the GPU with a per-query mask for the corpus | Still the common pairing on the BrowseComp-Plus board [15][16]. Favours agent and cascade on quality; its build costs about one scan pass, shown in the cold accounting | provisional |
| K2 | Sparse retriever | BM25 with k1 and b tuned on development queries (CPU only); implementation `bm25s` with its default English tokenizer, or Pyserini if the image lacks it | Default BM25 parameters sat in a low-performing region in one agent study [36]; BM25 recall@1000 on QUEST is 0.395 against 0.757 for a dual encoder [1] | open (P6) |
| K3 | Fusion | Reciprocal rank fusion, constant 60, unless dense alone or BM25 alone has higher development recall@1000, in which case that ranking is used for S1, S2 and S3 alike | RRF with 60 is the usual default but is sensitive and can lose to a single ranker [47] | open (P6) |
| K4 | Non-LLM baseline | R0 | | provisional |
| K5 | Cheaper scans | S1 at fixed K; S1s stopping rules; S1 with Qwen3-Embedding-0.6B (E9c) | A recall-target threshold cascade is the standard formulation in the data-systems literature; top-K is the IR one [39][40][41] | provisional |
| K6 | Domain baseline | CAL with J as the oracle, N <= 10K | AutoTAR was the mandated baseline of TREC Total Recall [9][46] | provisional (should) |
| K7 | Recognisable agent | E9b, must: stock agent, CRUMB 10K and 100K, one seed. One `search` tool, k = 5, first 512 tokens per result, repeats allowed, append-only context with reasoning as the template renders it, thinking as the better mode, no nudge: it stops at its own final message, and its answer is every document id listed there. It also ends at 90 turns or a 200K-token prompt. Because its context is not compacted it runs in a padded loop of 12 slots, and its cost is reported as measured there and as modelled at 64. It is compared with the main agent at self-stop (like for like) and at harness end | BrowseComp-Plus set-up [16]; 200K tokens x 12 slots fits the 2.8 million tokens in flight of section 4.3 (derived) | provisional |
| K8 | Stronger agent | E10a, should: `Alibaba-NLP/Tongyi-DeepResearch-30B-A3B` (30.5B parameters, 3.3B active; Apache-2.0; stock `qwen3_moe` architecture), CRUMB 10K and 100K, one seed. Run in its own ReAct convention as the BrowseComp-Plus harness does: tools described in the system prompt, `<tool_call>` text parsed by the harness, results returned as `<tool_response>`, its recommended sampling. `mark_relevant` and `finish` are outside its training, so a 20-query development pilot reports malformed calls first | 62% evidence recall on BrowseComp-Plus with the same dense retriever, against no listed result for Qwen3.5-9B [16][59]. The 8B search-trained entry on that board has no released weights, and the 30B entry with the highest score has an unclear licence and a browser-cursor tool format [59] | provisional |
| K9 | Other ablations | Should: hard base (C6d), cheaper retriever (E9c), threshold at tau_R, cold accounting. Stretch: larger general agent, speculative decoding | | provisional |

### L. Reporting

| ID | Decision | Choice | Status |
|---|---|---|---|
| L1 | Breakdowns | N; R bucket; domain; template; regime; thinking mode; judge. Descriptive | provisional |
| L2 | Null and negative results | Reported for every claim cell with its supported / refuted / not shown status (and "no worse" for C3) | provisional |
| L3 | Release | Code, prompts, per-pair scores, agent traces, pins, fingerprints | provisional |
| L4 | Estimates | Labelled next to the number: per-query costs (attributed or modelled), S0's precision and F1 at 100K (tail estimated), S1's F1 beyond the judged stratum, S2's judge charge | provisional |
| L5 | Scope wording | The sentence "a general 9B model used as an agent, on sparse answer sets" appears wherever C1 or C3 is stated, including the report's title or abstract | provisional |

Sources read for these decisions (opened on 2026-11-14 by research subagents or by the round 1 and round 2 reviewers in this session):

1. Malaviya et al., QUEST - https://arxiv.org/abs/2305.11694
2. Killingback and Zamani, CRUMB - https://arxiv.org/html/2509.07253v1 and https://huggingface.co/datasets/jfkback/crumb
3. Scales et al., audit of QUEST-LOFT - https://arxiv.org/html/2511.06125v1
4. SYNERGY+ preprint and repository - https://zenodo.org/doi/10.5281/zenodo.23687208 and https://github.com/asreview/synergy-dataset
5. LGAR - https://arxiv.org/html/2505.24757v1
6. Wang et al. - https://arxiv.org/html/2401.06320v2
7. Total Recall QA - https://arxiv.org/html/2603.18516v2
8. CLEF TAR 2019 overview - https://ceur-ws.org/Vol-2380/paper_250.pdf
9. TREC 2015 Total Recall guidelines - https://trec.nist.gov/data/total-recall/2015/Total%20Recall%20Guidelines%202015.html
10. Kev - https://github.com/jaredpalmer/kev and https://huggingface.co/jaredpalmer/kev-9b
11. TypeSafe documentation - https://docs.typesafe.ai/models
12. JEV-9B card - https://huggingface.co/autotrust/JEV-9B
13. Laya card - https://huggingface.co/convaiinnovations/laya
14. Qwen3.5-9B card, config and chat template - https://huggingface.co/Qwen/Qwen3.5-9B
15. Qwen3-Embedding-8B card - https://huggingface.co/Qwen/Qwen3-Embedding-8B
16. BrowseComp-Plus - https://arxiv.org/html/2508.06600v1 and https://huggingface.co/datasets/Tevatron/BrowseComp-Plus-results
17. Artificial Analysis on Qwen3.5 small models - https://artificialanalysis.ai/articles/qwen3-5-small-models
18. vLLM releases - https://github.com/vllm-project/vllm/releases
19. vLLM Qwen3.5 recipe - https://docs.vllm.ai/projects/recipes/en/latest/Qwen/Qwen3.5.html
20. vLLM 0.33.0 engine arguments - https://raw.githubusercontent.com/vllm-project/vllm/v0.33.0/vllm/engine/arg_utils.py
21. vLLM prefix caching and optimization notes - https://github.com/vllm-project/vllm/issues/40696, https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/ and https://docs.vllm.ai/en/latest/configuration/optimization/
22. vLLM structured decisions - https://docs.vllm.ai/en/latest/models/structured_decisions_models/
23. vLLM issue on structured outputs and logprobs - https://github.com/vllm-project/vllm/issues/64809
24. vLLM reproducibility - https://docs.vllm.ai/en/latest/usage/reproducibility/
25. vLLM metrics - https://docs.vllm.ai/en/latest/usage/metrics/
26. Quail - https://fsdatalab.github.io/blog/introducing-quail/ and https://github.com/fsdatalab/quail
27. NVIDIA H200 - https://www.nvidia.com/en-eu/data-center/h200/
28. CHTC GPU jobs - https://chtc.cs.wisc.edu/uw-research-computing/gpu-jobs
29. Transformer inference arithmetic - https://kipp.ly/transformer-inference-arithmetic/
30. LLM-Viewer - https://arxiv.org/html/2402.16363v6
31. Sarathi-Serve - https://arxiv.org/html/2403.02310
32. PrefillOnly - https://arxiv.org/html/2505.07203v1
33. vLLM speculative decoding - https://docs.vllm.ai/en/latest/features/speculative_decoding/
34. WideSearch - https://arxiv.org/html/2508.07999v2
35. Parallel FindAll announcement - https://parallel.ai/blog/introducing-findall-api.md
36. Pi-Serini - https://arxiv.org/html/2605.10848
37. DCI - https://arxiv.org/html/2605.05242
38. Agent with seen-document tracking - https://arxiv.org/html/2607.24223
39. LOTUS - https://arxiv.org/html/2407.11418v3
40. SUPG - https://arxiv.org/abs/2004.00827
41. BARGAIN - https://arxiv.org/html/2509.02896v2
42. "Scan or Index?" - https://arxiv.org/html/2610.28957
43. Goldilocks - https://ar5iv.labs.arxiv.org/html/2105.01044
44. Stevenson et al. - https://ar5iv.labs.arxiv.org/html/2311.08597
46. AutoTAR - https://arxiv.org/abs/1504.06868
47. Bruch et al. on fusion - https://ar5iv.labs.arxiv.org/html/2210.11934
48. Urbano et al. on significance testing - https://ar5iv.labs.arxiv.org/html/1905.11096
49. Otero et al. on multiple comparisons - https://arxiv.org/html/2501.03930v1
50. Search-R1 and Search-o1 - https://arxiv.org/html/2503.09516v4 and https://arxiv.org/html/2501.05366
52. LIMIT - https://arxiv.org/abs/2508.21038
53. SGLang decision models - https://lmsysorg.mintlify.app/docs/supported-models/decision_models
54. Qwen3.8-27B card - https://huggingface.co/Qwen/Qwen3.8-27B
55. Russo and Kraska, "Deep Research is the New Analytics System" - https://arxiv.org/html/2509.02751v1
56. DeepSearchQA - https://arxiv.org/html/2601.20975v1
57. vLLM issue #45702 - https://github.com/vllm-project/vllm/issues/45702
58. SYNERGY+ README and DataverseNL record - https://raw.githubusercontent.com/asreview/synergy-dataset/master/README.md and https://dataverse.nl/citation?persistentId=doi:10.34894/DDCVCV
59. Search-trained agent models - https://huggingface.co/Alibaba-NLP/Tongyi-DeepResearch-30B-A3B, https://github.com/texttron/BrowseComp-Plus (docs/tongyi.md), https://github.com/NLPJCL/SearchAgent-Zero, https://huggingface.co/OpenResearcher/OpenResearcher-30B-A3B

Not verified, and treated as assumptions until the named pilot: the meaning of CRUMB's relevance grades (P1); SYNERGY+ counts after the abstract filter and the query fields (P1); prefix-cache behaviour for Qwen3.5-9B on 0.33.0 (P4); what the decision endpoints return on this model (P3); vLLM's prefill and decode rates on this model (E1); steps per agent run in each thinking mode (P7); Kev's throughput on an H200 (P5); whether the 30B check model runs on vLLM 0.33.0 (its pilot); the H200 variant on CHTC (live query).

## 4. Cost accounting and matching rule

### 4.1 Unit and boundary

- **Unit:** GPU-seconds on one H200 held exclusively: wall seconds from the first request sent to the last response received.
- **Inside the boundary, every arm:** tokenisation, HTTP, generation, parsing, retries. For agents also tool execution: BM25 on CPU, query embedding and exact dense search on the same GPU. The embedding model shares the GPU and any contention is inside the agent's time.
- **Outside, every arm:** model load, warm-up, data loading. Each is recorded.
- **Index build** (document embedding, BM25 construction): measured in E1 and reported on its own line.

### 4.2 Matching rule

- **Workload regime: totals measured, per-run costs attributed.** Because the loop is padded, every registered run executes entirely at 64 in flight. The measured GPU-seconds of the loop (after the first 60 seconds) are split across all runs in flight, fillers included, in proportion to each run's prefill-token equivalents under the fitted model at 64 slots, normalised so the parts sum to the measured total; the fillers' share is then discarded. Tokens a registered run processes during the excluded first 60 seconds are priced at the same steady rate, not at zero. Labelled attributed.
- **Lone regime: measured for a subset, modelled for the rest.** Lone cost is measured directly for the 20 named queries (F17) at N in {1K, 10K, 100K} in each thinking mode. For all 100 queries and 3 seeds it is computed from the transcript structure of the workload-regime trajectories (tokens new at each step, decoded tokens, tool time) with the fitted lone rates, not from the engine's logged cache misses. Labelled modelled; C7 states its error and the fallback is in section 1.
- **C1** compares S0 at C_S0(N) with the agent at its harness end for recall, and at the operating point chosen on development F1 (self-stop or harness end) for F1, whatever the agent spent.
- **C2** compares S3 at its self-stop cost c with S0 in random order at the same c: expected recall min(1, c / C_S0(N)) x final recall of S0.
- **C3** compares S3 at cost c (self-stop; last mark) with S1 judged to K_eq(c). The reading identity of section 1 bounds K_eq from below.
- **Sensitivity of C2 and C3 to cost:** both are recomputed with c scaled by 0.75 and 1.25; a cell is called robust only if its status is the same at all three.
- **Headline accounting ("warm"):** the index exists. This favours S1, S2 and S3.
- **Cold accounting (sensitivity):** index build divided by Q_idx is added to S1, S2 and S3 for Q_idx in {1, 100, infinity}.
- **Two kinds of amortization on one axis.** Scan sharing needs Q queries known together; index amortization needs Q queries over the index's lifetime. E7 reports cost per query against Q for both.

### 4.3 Three layers of cost

**Ideal engine.** One forward pass takes max(FLOPs / F, bytes read / BW).

- F = 989 TFLOPS: half of NVIDIA's printed 1,979 "with sparsity" figure for the H200, matching the 2:1 ratio NVIDIA prints for other cards. Inferred, not printed [27]. BW = 4.8 TB/s [27].
- P_act: parameters touched by matrix multiplication per token, counted in E1 from the loaded state dict. It excludes the input embedding table, the vision encoder and, for prefill, the output embedding. Provisional estimate from the configuration (32 layers, hidden 4096, feed-forward 12288, 8 full-attention and 24 linear-attention layers, vocabulary 248,320 untied [14]): 6.6 to 7.2 billion.
- Prefill, compute-bound at large batch: c_p = 2 P_act / F, about 14 microseconds per token (about 70K tokens/s). Derived, provisional.
- Decode with B sequences of context length T in a pass: c_d(B, T) = max((W + B S(T)) / BW, 2 (P_act + P_head) B / F) / B per token. W is the bytes of active weights including the output embedding (about 16 GB); S(T) is the state read per sequence, 32.8 KB per context token for the 8 full-attention layers plus a fixed recurrent state sized in E1.
- Exchange rate E_d(B, T) = c_d / c_p: about 235 at B = 1; at B = 64 about 6 for 5K-token contexts and about 13 for 24K-token contexts. Derived, provisional.
- Memory: B x T is bounded by usable memory / 32.8 KB, about 2.8 million tokens in flight with the split in H6.
- Corrections included in the engine model and reported against the bound: the attention term in the 8 full-attention layers; the weight-read floor for small prefill batches [29][30]; KV re-reads under chunked prefill (up to 25% at chunk 512, near zero at 2048 [31]; 14% for a 20K input at chunk 512 [32]); prefix-cache granularity [21].

**Bound A: ideal engine, clairvoyant agent.** The agent knows where the matches are but must run the protocol. To reach recall rho it reads exactly rho R documents, k per step, decoding g_s tokens per search call and g_id per marked id, each token prefilled once.

- Cost_A(agent) = c_p (T_sys + L_q + rho R L_d + D) + c_d D, with D = ceil(rho R / k) g_s + rho R g_id.
- Cost_A(scan, single query) = c_p N (L_d + L_q). With Q queries sharing a pass: c_p N (L_d + Q L_q) / Q per query.
- Break-even: the scan is cheaper when N < N*_A = [T_sys + L_q + rho R L_d + D (1 + E_d)] / (L_d + L_q). For R = 8.2 and rho = 0.8 this is about 28 documents lone and under 10 at 64 slots.

**Bound A': ideal engine, retrieval-limited agent.** The agent cannot see relevance; it pages the static ranking for the original query until it has read rho R gold documents: K_rho(q) documents in ceil(K_rho / k) steps. Same formulas with K_rho in place of rho R for reading.

**Bound B: ideal engine, observed behaviour.** The same c_p and c_d applied to each run's structural prefill tokens, decoded tokens (reasoning included) and steps at the concurrency used, with harness-induced tokens (F11) in a separate term.

**Engine model.** Per-step time as a function of batched tokens and sequences, host overhead per request, cache hit rate and KV regret (tokens prefilled again that an ideal prefix cache would have reused). Fitted on E1 microbenchmarks only, then used to predict held-out runs (C7).

Reported per agent arm and regime, at self-stop and at the last mark: Bound B / Bound A', Bound B / Bound A, the harness-induced share of Bound B, and engine loss = measured / Bound B. For the scan only engine loss exists (C5). g_s and g_id are observed medians, with the bounds also given at half and double. Quail's published ratios to its own roofline (1.96x on its best query, 3.35x across its suite, vLLM at 27.6x on one query, for other models on an H100) are cited as outside context for the scan's engine loss [26].

## 5. Data protocol

- **Development data (may be used for tuning):** the 47 CRUMB validation queries; 10 SYNERGY+ development reviews (C4d).
  - Judge development cache on CRUMB: gold pairs; the 10K nested base (the 5K nested base under P4's no-reuse branch); the top 2,000 of each development query's ranking at 100K.
  - Agent development runs use the 10K corpus.
- **Evaluation data (touched once):** 100 CRUMB evaluation queries (D2); the SYNERGY+ evaluation reviews.
- **Order of work:** pilots and all tuning finish, every threshold is fixed, and every open decision in section 3 is filled in and logged in section 11, before any evaluation query is run through any arm.
- **Tuning budget per arm:**
  - Judge: at most 5 instruction revisions; L_cap from P2; thresholds per N; no other knob.
  - Cascade: BM25 k1 and b on a 3 x 3 grid; fusion choice among three (K3).
  - Agent S3: at most 5 system-prompt revisions shared by both thinking modes; per mode, the 6 cells of k in {5, 10, 20} x evidence mode in {a, b}; presence penalty from two values. **Selection criterion, fixed now:** per mode, the cell with the highest mean development recall at harness end (workload regime, one seed); cells within one standard error of the best (paired, over the 47 queries) are separated by lower mean agent cost. A prompt revision is kept only if it raises that development recall on the default cell, averaged over the two thinking modes. The agent operating point for C1's F1 cell (mode and stop point) is the one with the highest development macro F1 in the selected cells. P7 runs the default cell (k = 10, mode a) first and reports steps per run and the self-stop step before the rest of the grid is launched, and section 9 is recomputed from it.
  - Agent S2: at most 5 prompt revisions; k_S2 from three values; same criterion.
  - Engine: the sweeps in E7s and H6.
  - Every revision and grid cell is logged with its development scores, including those not chosen, and every cell is also placed on the equal-cost axis (section 6).
- **Sampling, seeds, fingerprints:** one master seed recorded in the repository drives the evaluation-query sample, the halves, the nested bases and the SYNERGY+ development draw. Each corpus has a fingerprint (hash of document ids, query ids and gold sets) stored in every result row. Dataset revisions, model shas and the image digest are pinned and stored likewise.

## 6. Analysis plan

- **Metrics and tests:** sections 1 and 3 (groups I and J). Headline figures: (1) recall and F1 against GPU-seconds for every arm, per N and regime; (2) Delta(N) against N with N_x marked, per regime and thinking mode; (3) the bound ratios; (4) cost per query against Q.
- **N_x:** the corpus size at which Delta crosses zero, by linear interpolation in log N between the bracketing grid points, with a bootstrap interval over queries; reported as "below 100" or "above 100K" if no crossing lies in the grid.
- **Agent configurations on the equal-cost axis.** For every development grid cell: agent recall minus S1 recall at that cell's K_eq, at self-stop and at the last mark, in both regimes. This needs only gold pairs and ranks. It shows whether a cell not selected would have done better against the cascade than the selected one; if one would by more than one standard error, that is stated beside every C3 result for that mode.
- **Lazy decision cache and what is exact.** On CRUMB evaluation queries the zero-shot judge decides: every gold pair; the whole 10K base for each query (exact at N <= 10K); at 100K the top K_max = 5,000 of the query's ranking plus every document any agent run returned.
  - Exact at every N: S0's recall; S1's and R0's recall at any K (gold pairs and ranks suffice); S1's F1 up to K_max; S3r; S2.
  - **Estimated at 100K, and labelled so:** S0's false positives = exact count within the judged top stratum + 10 x the count among 10K-base documents outside that stratum (the 10K base is a nested random tenth of the 100K base). This is unbiased for the count but, because F1 is convex in the count, biased upward for per-query F1. Two estimates of S0's macro F1 at 100K are therefore reported, the per-query plug-in (biased upward) and one that replaces each query's tail count by the pooled tail mean (biased downward), and the truth is taken to lie between them. The registered F1 test of C1 is at 10K, where everything is exact.
  - **Checks on the estimator:** it is emulated at N = 10K for every query with a full 10K-base cache (top 500 exact plus the 1K base weighted by 10) and its error in macro F1 and in the chosen threshold is reported against the exact values; E4's two full 100K scans give exact counts for two queries.
  - **Under P4's no-reuse branch** only half A has the full 10K-base cache. C1's F1 cell is then tested on half A alone (n = 50, exact), half B's F1 at 10K is reported as a bracket, and the emulation check runs on half A.
  - S1's F1 at K_eq above K_max uses the same tail estimate and is labelled.
- **Thresholds.** tau_F1(N) is chosen on development macro F1: exact for N up to the development base size, by the stratified estimator (top 2,000 exact plus the development base weighted to N) for 100K, in its pooled-tail form: the plug-in form is biased upward more at lower thresholds and would pull the threshold down and the scan's recall up by about 0.03 (round 3 reviewer's simulation). The number of sampled tail false positives that decide tau_F1(100K) is reported, and the 100K cells are also shown at the plug-in threshold.
- **Agent decomposition.** Per run, as shares of R (defined for every query), averaged over seeds: found; returned and not marked; never returned. C4 tests the last two at self-stop. At harness end the never-returned share is split by cause: the run was ended by the step cap, by the stall rule, or by corpus exhaustion. R0's coverage at the same number of documents returned is the reference for what paging the static ranking would have covered. Under evidence mode (b), "returned and not read in full" is split out.
- **Precision correction (E8):** per stratum, the weighted share of disputed positives labelled MATCH converts precision and F1 against gold into corrected estimates with intervals; DEBATABLE items are removed from both sides. Recall stays on verified gold.
- **E8 consequences, fixed now:** if more than 30% of sampled gold documents rejected by the judge lack the evidence in the capped text, that ceiling is printed beside every CRUMB recall number. If more than half of the disputed positives sampled in the 10K frame are MATCH, CRUMB precision and F1 are reported as unreliable, C1's F1 test is withdrawn, and the design returns here to add TRQA-Ecommerce.
- **SYNERGY+ (descriptive).** Per review: S0, S1 and CAL from the cache at a threshold maximising development macro F1 over the 10 development reviews; S3 in the better mode with k and the step cap set in a small development pilot. Reviews are reported in two groups fixed in advance: those whose whole corpus the agent was shown (a comparison of who selects, reported with F1) and the rest.
- **Breakdowns:** L1, descriptive.
- **Failures:** J8. Evicted runs resume from written rows under the same run name; partial files are detected by row counts.
- **Exploratory analyses** (anything not listed here) are labelled as such.

## 7. Predictions

Confidence is the author's. Cost-dependent numbers follow from the step costs derived in section 9 and from two assumptions that P7's first cell replaces: a non-thinking agent stops itself after 1 to 3 steps, a thinking agent after 10 to 25 [16]. After E1 and P7 this table is rederived once on development data and logged; C2's cell directions follow the frozen rule in section 1, and nothing here is revised after an evaluation query has run. K_eq below is in scan decisions; the agent reads about 10 documents per step.

| Claim | Thinking off | Thinking on | Confidence | What would surprise us |
|---|---|---|---|---|
| C1 | S0 recall 0.65 to 0.85 at 100K; agent at harness end 0.25 to 0.40; difference +0.3 to +0.5. F1 at 10K: S0 0.5 to 0.7, agent 0.3 to 0.5 | Agent at harness end 0.35 to 0.55; recall difference +0.15 to +0.4. F1 at 10K: difference between -0.05 and +0.3 | medium on recall, low on F1 | S0 recall below 0.5; agent F1 clearly above S0's |
| C2 | Self-stop costs 17 to 51 decisions lone and 10 to 30 in the workload regime; agent recall there 0.2 to 0.5 at 1K. Delta(1K) = +0.2 to +0.5 in both regimes; N_x below 100 | Self-stop costs about 1,100 to 2,700 decisions lone and 170 to 420 in the workload regime; agent recall 0.5 to 0.7 at 1K. Lone: the scan of 1K has finished, Delta(1K) = -0.3 to -0.05, Delta(10K) = +0.3 to +0.5, N_x between 1K and 3K. Workload: Delta(1K) = +0.2 to +0.5, N_x between 100 and 1K | medium | A thinking agent beating a completed scan at 1K in the lone regime; or a non-thinking agent that does not stop within a few steps |
| C3, self-stop | Agent has read the top 10 to 30 of one to three searches; S1 judges about the same documents. Difference within +/- 0.05 in both regimes: not supported, status **no worse** | Lone: K_eq is about ten times the documents read; S1 ahead by 0.1 to 0.3 at both sizes. Workload: K_eq about 1.7 times; S1 ahead by 0 to 0.2 at 10K and within +/- 0.05 at 100K | medium | The agent ahead in the lone regime with thinking on |
| C3, last mark | K_eq is about 1.7 times the documents read lone and about equal to them in the workload regime. S1 ahead by 0.05 to 0.15 lone; within +/- 0.05 in the workload regime | Lone: S1 ahead by 0.15 to 0.3. Workload: S1 ahead by 0 to 0.15 | low | The agent clearly ahead anywhere: its choice of documents would then beat the static ranking by more than its decode overhead |
| C4 | Never returned 0.5 to 0.7 of R; returned and not marked 0.05 to 0.15 | Never returned 0.25 to 0.45; returned and not marked 0.05 to 0.15 | medium | Returned-and-not-marked dominant |
| C5 | Scan engine loss 3 to 8x | | low | Above 10x |
| C6 | Zero-shot on vLLM at Q = 64: 25 to 40% of the Q = 1 cost per query (the formula's floor is 9.9%) | | low | No saving on vLLM at all |
| C7 | Median error 10 to 20% for scans and workload totals, 15 to 30% for lone agent runs | | medium | Above 25% for scans |
| Stock agent (E9b) | Its final-answer recall is within +/- 0.05 of the main agent's at self-stop, and below the main agent's at harness end by 0.05 to 0.2 | | low | Stock agent ahead, which would mean the private choices hurt |
| 30B search-trained agent (E10a) | Harness-end recall 0.1 to 0.25 above the better 9B mode at 100K, still below S0 | | low | Above S0's recall |
| S2 against S1 | Within +/- 0.05 at equal judged documents; S2 ahead on union-type queries | | low | S2 clearly ahead everywhere |
| Bound ratios | Agent Bound B / Bound A' between 2 and 10 at self-stop; engine loss 2 to 6; harness-induced share below 10% | | low | Harness-induced share above 30% |

## 8. Pilots

Development data only. Not reported as results. P1, E1 and P4 run first; their outcomes gate everything else.

| Pilot | Decision it informs | Size | Outcome -> choice |
|---|---|---|---|
| P1 Data build | B1, C2d, C7d, D1, D4 | Laptop, no GPU | Prints: CRUMB grade distribution and any definition of the grades, R distributions for development and evaluation queries, template field; SYNERGY+ commit, label columns, per-review N and R after the filters, query fields and token lengths; overlap of CRUMB queries with the re-rated QUEST-LOFT questions; L_d and L_q distributions |
| P2 Text cap | B5 | Development queries, gold plus the 300 base each, 4 caps | Smallest cap meeting the recall and F1 rule |
| P3 Judge path and prompt | E2s, E4s | 2,000 development pairs on each endpoint and the fallback; document-first against query-first | Endpoint; instruction text; recorded layout difference |
| P4 Shared-pass rate | H6, E2 branch, C6 | 500 documents x 50 questions on vLLM under default caching, `--prefix-match-unit` and the shared-prefix checkpoint flag | Block size and hit rate at the chosen L_cap; pairs per second; projected hours for the caches. **Go/no-go:** projected evaluation cache <= 25 GPU-hours: proceed as designed. Above 25 (no reuse): the full 10K-base cache is built for half A only; half B gets gold, the top stratum, agent-returned documents and the 1K base, with its false positives at 3K and 10K estimated from the 1K base; the development base is 5K; C1's F1 cell runs on half A (section 6) |
| P5 Kev parity (should) | E3s, H5 | 500 pairs: batched against `/separate`, bf16 against fp32; throughput | Flip rate at tau; proceed if below 1% |
| P6 Retrieval | K2, K3 | Development queries at 10K and 100K: recall@{100, 1000} for tuned BM25, dense, RRF | BM25 parameters; fusion choice |
| P7 Agent grid | F3, F6, F7, F12, F14, F19 | Development queries at 10K: the default cell first, then the 6 cells per thinking mode and 3 S2 values. One seed | Steps per run and self-stop step per cell; configuration per mode; cut-reply and malformed rates; rederived section 9; C2's cell directions by the frozen rule |
| P8 Decision stability | E10s | 2,000 pairs scored twice in different batch compositions | Flip rate per threshold |
| P9 End-of-run rules | F10 | The chosen cell of each mode rerun on 20 development queries without the stall rule and with the step cap doubled | Share of marks arriving after a 10-step dry spell or after step 150; raise if above 20% of runs are affected |

## 9. Run plan and budget

**Planning rates, all assumptions until E1 and P7.** Prefill 10K tokens/s on vLLM for the 9B model in either regime (prefill already fills the GPU). 710 tokens per pair (650 document, 60 question), so s_doc = 0.071 s and C_S0 = 7.1 s, 21 s, 71 s, 213 s, 710 s and 7,100 s at the six sizes. Decode 8 ms per token lone and about 0.6 ms per token per sequence at 64 slots. A step at k = 10 in evidence mode (a) prefills 6,500 new tokens and decodes about 70 tokens, plus about 800 reasoning tokens with thinking on.

| Step cost at k = 10 | Lone | Workload |
|---|---|---|
| Thinking off | 0.65 + 0.56 = 1.2 s (17 scan decisions) | 0.65 + 0.04 = 0.7 s (10) |
| Thinking on | 0.65 + 7.0 = 7.6 s (107) | 0.65 + 0.5 = 1.2 s (17) |

Steps per run, assumed: 30 with thinking off (self-stop within a few steps, then the persist phase), 40 with thinking on. A (query, seed) run then costs about 21 s or 48 s of attributed GPU time in the workload regime, and 100 queries x 3 seeds at one corpus size cost about 1.8 or 4.0 GPU-hours.

| Run | Design section | Configuration | Est. GPU-hours | Tier | Depends on |
|---|---|---|---|---|---|
| E0 | section 8 | Pilots P2 to P4 and P6 to P9; the development judge cache (about 570K pairs, or 330K under the no-reuse branch); thresholds fixed | 14 to 20 | must | P1 |
| E1 | 4.3, H6 | Microbenchmarks: prefill throughput against token budget and length; decode time against batch and context; host overhead; cache behaviour; exact parameter count; engine-model fit. Index build for the 100K base and SYNERGY+ | 9 | must | P1 |
| E2a | section 6 | Zero-shot decision cache, first stage: gold pairs, the 10K base, the top 5,000 at 100K, for the 100 evaluation queries (about 1.5 million pairs) | 12 to 20 (P4 branch) | must | E0 |
| E5 | F | Workload regime on CRUMB. S3-off and S3-on at 1K, 10K, 100K with 3 seeds; the better mode at 100 (3 seeds) and at 300 and 3K (1 seed); S2 at 1K, 10K, 100K with 3 seeds; stock agent (E9b) at 10K and 100K, 1 seed | 25 to 37 (S3 and stock agent 21 to 25; S2 4 to 12, of which up to 6 is live judging at 100K) | must | E0, E2a |
| E2b | section 6 | Second stage: judge every agent-returned document not yet cached (100K level) | 2 to 4 | must | E5 |
| E3 | 6 | Offline: S0, S1, R0, S3r at every N; estimator checks; equal-cost placement of grid cells; S1s and CAL (should) | 0 | must | E2b |
| E4 | 4.2 | Timed single-query scans without sharing: 2 full 100K scans on different hosts; 5 queries at 10K on two hosts; 10 at 1K | 7 | must | E1 |
| E6 | A8 | Lone regime, 20 queries, 1 seed: both modes at 1K, 10K and 100K (about 0.6 GPU-hours with thinking off and 5 with thinking on). Concurrency sweep B in {1, 8, 32, 64} with thinking off on 32 queries at 10K, two hosts | 7 | must | E5 |
| E7 | C6 | Timed shared passes on 2,000 documents for Q in {1, 4, 16, 64}, zero-shot judge; Q = 1 and 64 on two hosts | 4 | must | E2a |
| E8 | B3 | Label audit: 400 documents, two raters; human time, no GPU | 0 | must | E3 |
| SYN | 6 | SYNERGY+ descriptive: zero-shot cache for every record of every review (2 h); S3 in the better mode, 3 seeds (2 h) | 4 | should | E0 |
| E10a | K8 | Tongyi-DeepResearch-30B-A3B agent, 20-query development pilot, then CRUMB 10K and 100K, 1 seed | 4 | should | E5 |
| E9 | K9 | (c) S1 with the 0.6B embedder; (d) closed-book probe; hard 10K base for offline arms and one S3 seed | 3 | should | E5 |
| Kev | E1s | P5; Kev cache on gold plus the 10K base; Kev shared-pass timing | 8 | should | E2a |
| E10b | | Qwen3.8-27B as a larger general agent [54]; MTP speculative decoding for the lone agent [33]; Quail's published ratios set beside the scan's engine loss (no run) | 12 | stretch | E5 |

Totals: about 80 to 108 GPU-hours for must, 19 for should, 12 for stretch, all on H200; the upper end combines thinking on as the better mode, P4's less favourable branch and S2's live judging. Filler runs that keep the loops full are not itemised: about 32 run-equivalents per loop, roughly 3 GPU-hours across E5, to be folded in when this section is recomputed from P7's first cell. The agent lines scale with steps per run. If P7's first cell shows runs near the 150-step cap, S3 alone would cost about 70 GPU-hours; the plan then drops S2, then the 300 and 3K sizes, and then lowers the step cap for every arm to the value at which P9 shows fewer than 20% of development runs still marking. Seeds are not cut. Every job fits the 12-hour class by chunking and resuming from written rows.

**Minimum viable study** (about 62 to 74 GPU-hours): P1 to P4, P6, P7, P9; E1; E2a and E2b; S3-off and S3-on at 1K, 10K and 100K with 3 seeds; the stock agent; E4 at 10K; lone runs for 20 queries at 1K and 100K in both modes (about 4 GPU-hours); E3; E8. It supports C1, C4, and C2 and C3 in both regimes, with the lone cells at 1K and 100K checked on the measured subset; the lone cells at 10K rest on the cost model alone (step costs do not depend on N), are labelled so, and leave the family if C7 fails for lone runs. It drops S2, SYNERGY+, Kev, E7 (so C6), the two-host timings (so C5 on one host only), and the extra corpus sizes (so N_x is bracketed only by 1K and 10K).

Calendar: **not decided: needs the course deadline from the user.** Also needed before the first submission: an open `ssh chtc` session to confirm H200 availability. The choice between the full plan and the minimum viable study is the user's and depends on that date.

Cut order if time runs short (breadth before fairness): E10b, Kev, E9, SYNERGY+, E10a, S2, E7, then down to the minimum viable study. Never cut: development/evaluation separation, three seeds, both thinking modes, E9b, E8.

## 10. Threats to validity that remain

- **Construct:** CRUMB recall is recall on verified positives, not on all true matches; if unlabelled matches are systematically easier or harder to retrieve than labelled ones, recall differences between arms are biased in an unknown direction. The meaning of CRUMB's two relevance grades is not documented. With random bases, corpus size changes prevalence and chance near-misses, not document difficulty; the hard base (C6d) is a single check. GPU-seconds ignore the human cost of reading false positives.
- **Internal:** Per-run costs are attributed (workload) or modelled (lone), and C2 and C3 depend on them through K_eq; they are reported with a +/- 25% band and, for the lone regime, a 20-query measured check. S0's F1 at 100K is bracketed, not measured. S2's judge cost is a definition checked against one measured total. The agent includes private choices (mark tool, unseen-only results, the nudge, compaction); E9b bounds their combined effect at two sizes with one seed. Agent settings were selected on harness-end recall, not on the equal-cost comparison; the equal-cost placement of every grid cell shows what that cost. Prefix caching on this model is recent in the engine, so C6 and the agent's engine loss describe one release.
- **External:** one model family and size, one GPU, one engine release, English, one domain for claims. The condition most likely to reverse C1 and C3 is a search-trained or much larger agent; E10a is a should-run with one seed. Dense answer sets are only described. Queries are not paraphrased. Corpora are static.
- **Statistical:** 100 queries detect differences of about 0.1 in mean recall, and the family has 25 tests, so cells with predicted differences under 0.1 will mostly come out "not shown" or, for C3, "no worse". R = 1 to 2 for about a fifth of CRUMB queries makes per-query recall coarse. Three seeds estimate agent variance loosely.

## 11. Change log

| Date | Change | Prompted by | Runs invalidated |
|---|---|---|---|
| 2026-11-14 | v1 written from the initial draft plan: judge roles swapped (zero-shot controlled, Kev purpose-built; JEV-9B dropped); CRUMB SetOps facts corrected and per-query corpora introduced; SYNERGY replaced by SYNERGY+ with abstract-level labels; label audit made must-run; absolute recall targets; agent protocol (model-card sampling, finish recorded not obeyed, compaction); S2 as judge-in-the-loop and S3r replay; baselines R0, S1s, CAL, stock agent; cost model with regimes, batch-dependent decode, memory bound, hybrid architecture, index amortization; permutation tests with Benjamini-Hochberg | research on the initial draft | none (nothing run) |
| 2026-11-14 | v2. C3 restated at the agent's own cost with K_eq; fraction-of-C_S0 budget grid removed | r1 F1 (blocking) | none |
| 2026-11-14 | v2. C2 restated as recall at equal cost with Delta(N) and N_x; small corpus sizes added; cost cap removed | r1 F2 (blocking) | none |
| 2026-11-14 | v2. Thinking entered the agent grid; stock agent must-run; Kev limited to N <= 10K; thresholds per corpus size; F1 for C1; lazy decision cache with go/no-go; mean-difference statistics with one decision rule; low-water compaction; retrieval-limited bound; C6 on the agent's stack; C4 at self-stop; text-cap rule on recall and F1; audit frame and three-way labels; evidence lines corrected and prior work [42][55][56] cited; one break-even formula; hard base; tuned BM25; terms defined once | r1 F3 to F16, Q1, Q2 | none |
| 2026-11-14 | v3. Every C2 and C3 cell is registered in both regimes; the lone regime is named the latency reading; consequence stated if C7 fails for lone runs; lone runs kept in the minimum viable study (section 1, A8, 4.2, section 9) | r2-1 | none |
| 2026-11-14 | v3. Agent step cost derived from the cost model in both regimes (prefill does not get cheaper with concurrency); the reading identity K_eq >= 0.92 x documents read stated; self-stop step counts taken from cited evidence, by thinking mode; section 7 rewritten in two columns; C2 restated around N_x with one cell where the scan is predicted to win; budget recomputed, with P7's first cell measuring steps per run before the grid (sections 1, 4.2, 7, 9, A3) | r2-2 | none |
| 2026-11-14 | v3. Both thinking modes are arms with three seeds, so no claim depends on which mode a recall-only criterion picks; every development grid cell is placed on the equal-cost axis; the tie band is one standard error; self-stop step is logged per prompt revision and cell (F15, section 5, section 6, F3) | r2-3 | none |
| 2026-11-14 | v3. C1's F1 test moved to 10K where it is exact; F1 at 100K reported as a bracket between an upward-biased and a downward-biased estimate; estimator emulated at 10K; development base raised to 10K; thresholds tuned on macro F1; audit sample stratified and weighted (C1, E5s, B3, section 6) | r2-4 | none |
| 2026-11-14 | v3. Context bounded: 8,000-token cap on one step's results, compaction to marked documents plus a count and past searches, reasoning never passed back, nudge sent as a tool response, preemptions counted (F9, F11, I8) | r2-5, r2-Q2 | none |
| 2026-11-14 | v3. SYNERGY+ made descriptive with no registered test; evaluation set and development draw fixed; results split by whether the agent was shown the whole corpus; threshold and query fields named; C3 stated as a sparse-set claim (A4, C2d, C4d, D1, section 6) | r2-6, r2-Q3 | none |
| 2026-11-14 | v3. Self-stop defined when `finish()` is never called or is sent with other calls; cap-bound cells labelled (terms, F4, F9) | r2-7 | none |
| 2026-11-14 | v3. C3's persist cost is taken at the last mark; the harness-end reading is reported beside it; S1s named as the cascade that pays a stopping cost (F10, section 2) | r2-8 | none |
| 2026-11-14 | v3. E2 split into two stages around E5; thresholds fixed in E0; S2's live judge calls and cost definition stated; S1s and CAL restricted to N <= 10K; S1's F1 beyond the judged stratum labelled as estimated (section 9, F19, section 6) | r2-9 | none |
| 2026-11-14 | v3. C4 defined on shares of R and retitled; harness-end split by cause added (C4, section 6) | r2-10, r1 F11 | none |
| 2026-11-14 | v3. Workload regime is a closed loop of 64 slots with steady-state costs; lone subset named; lone costs modelled from transcript structure (terms, F17, 4.2) | r2-11 | none |
| 2026-11-14 | v3. C6's consequence for N_x worded as derived, relative to the workload regime; 64-question request limit noted (section 1, E2s) | r2-12 | none |
| 2026-11-14 | v3. C7 thresholded per run type with the held-out runs listed (C7) | r2-13 | none |
| 2026-11-14 | v3. Stronger-agent check has a named model whose card and reference loop were read; Kev moved to should-run and cut before it (K8, section 9) | r2-14, r1 F3(c) | none |
| 2026-11-14 | v3. CRUMB gold defined as grades 1 and 2 with grade-2-only recall as a second line; queries with no gold excluded before sampling (B1, D2) | r2-Q1 | none |
| 2026-11-14 | v4. Closed loop padded with filler runs so every registered and development run executes at 64 in flight; seeds of a query not adjacent; attribution rule restated (terms, 4.2) | r3-1 | none |
| 2026-11-14 | v4. Reasoning is kept between compactions, as the model's own template renders a tool loop, and dropped at compaction; evidence line corrected (F11) | r3-2 | none |
| 2026-11-14 | v4. Lone runs measured at 1K, 10K and 100K in both modes; fallbacks stated for a failed cost model in each regime; minimum viable study's claim about the lone cells corrected (section 1, 4.2, F17, E6, section 9) | r3-3 | none |
| 2026-11-14 | v4. Under the no-reuse branch C1's F1 cell runs on half A, where it is exact (section 6, P4) | r3-4 | none |
| 2026-11-14 | v4. C1's F1 cell uses the agent operating point with the best development F1; the audit gets a 10K frame for that test and its withdrawal rule is computed there (C1, B3, section 5, section 6) | r3-5 | none |
| 2026-11-14 | v4. tau_F1(100K) chosen on the pooled-tail estimate; 100K cells also shown at the plug-in threshold (E5s, section 6) | r3-6 | none |
| 2026-11-14 | v4. C3 cells gain a "no worse" status with a 0.10 margin; claims summarised as counts by status (section 1, section 7) | r3-7 | none |
| 2026-11-14 | v4. The k grid is defined in documents that fit the per-step bound, with coinciding cells dropped (F6) | r3-8 | none |
| 2026-11-14 | v4. S2 added to E5's hours; E6 and the minimum viable study quoted for the thinking-on case; contingency reordered so that no seed is cut (section 9) | r3-9 | none |
| 2026-11-14 | v4. Stock agent specified: stop rule, turn and context limits, reasoning, slots, and comparison at self-stop as well as harness end (K7) | r3-10 | none |
| 2026-11-14 | v4. C2's cell directions follow a rule frozen now and applied once on development data after E1 and P7; a prompt revision is kept only if it raises development recall (C2, section 5, section 7) | r3-Q1 | none |
| 2026-11-14 | v4, after the closing check. "No worse" applies only to cells that are not shown, so a refuted cell stays refuted (section 1). Wording tightened with no change to any run: pricing of first-minute tokens, the k-grid example, thresholds above the development base, family size once C2's directions are fixed, the prompt-revision rule, filler runs in the budget, audit frames, S2's stall rule, two prediction rows | r4-1 and r4 polish items P1 to P8 | none |
| 2026-11-14 | Still open and not resolvable in the design: the course deadline, which decides between the full plan and the minimum viable study | r1 Q3, r2-Q4, r3-Q2 | none |
| 2026-11-14 | Not accepted in full, both judged sound by the round 2 reviewer: r1 F3(c) (search-trained agent as must-run): it is a should-run with one seed and the claims carry a scope sentence instead (L5). r1 F5(c) (choose L_cap with the cache block): L_cap is chosen on quality alone and P4 carries the budget consequence | author | none |
| 2026-11-15 | H6 (open). Embedding model's share raised from 0.12 to 0.15 of the device and its input limit set to 8,192 tokens; the servers start in sequence. At 0.12 the model (14.1 GiB of weights) cannot be guaranteed any cache; the limit changes no embedding (longest capped document is 1,076 embedder tokens at a 1,024 cap and 4,610 at 4,096). Language-model share unchanged | check job 20918 | none (no model call had been made) |
