# Critique: full scan, cascade and search agent for find-all queries (design v3)

- **Date:** 2026-11-14
- **Reviewed:** `docs/design/2026-11-14-scan-vs-agent-find-all.md`, version v3 (draft, under critique). No code and no results exist; the "design vs code vs results" section is therefore empty.
- **Round:** 3 (previous: [round 2](2026-11-14-scan-vs-agent-find-all-r2.md); [round 1](2026-11-14-scan-vs-agent-find-all-r1.md))
- **Reviewer independence:** this reviewer had not seen v1, v2 or v3 before. The design was read first, the two earlier critiques after it. Items in the earlier "Holds up" sections were not re-verified except where noted.
- **Not used as evidence:** the midterm report beyond its Introduction, Problem Statement and Background; any earlier experiment, result or code.
- **Finding IDs:** round 3 findings are numbered R3-1 onward.

## Verdict

**Sound.** Every round 2 finding is resolved in substance, not reworded; one (R2-11) leaves a small residue and one question (the deadline) stays with the user. Each claim cell in C1 to C7 is testable by runs that are in the plan, the 25-test family counts correctly, the step-cost table and everything derived from it in sections 7 and 9 reproduce, and the compaction and per-step rules now bound the context. No finding in this round invalidates a claim or makes two arms not comparable, and none would by itself move a registered result by more than about one standard error.

What remains is ten minor items and two questions. All are paper edits or one-line rules; the two optional checks they suggest cost about two GPU-hours together. Four of them should be written into the design before code is written, because two implementers would otherwise build different things: what a run costs when the closed loop is not full (R3-1), whether the thinking agent keeps its reasoning inside a tool loop (R3-2), what decides the lone cells at 10K if the cost model fails (R3-3), and what C1's F1 test runs on if the no-reuse branch of P4 fires (R3-4).

Counts: 0 blocking, 0 major, 10 minor, 2 questions.

## Claims under review

| # | Claim as worded (v3) | Supportable as worded? | Wording the evidence could support |
|---|---|---|---|
| C1 | S0 at C_S0 has higher mean recall than the better agent mode at harness end (100K), and higher mean F1 (10K, exact) | Recall: yes; exact, needs only gold pairs, both modes run with three seeds. F1: yes as a test, but it sets the scan at an F1-tuned threshold against the agent at a stop point chosen for recall (R3-5), and it is exact for only half the queries if P4's no-reuse branch fires (R3-4) | As worded, with "agent F1 taken at the stop point with the higher development F1" or with F1 reported against self-stop as well |
| C2 | N_x below 1,000, except thinking on in the lone regime, where it lies between 1K and 10K (5 cells) | Yes. All five cells have runs: both modes at 1K and 10K with three seeds; lone costs modelled for all runs and measured for 20 queries at 1K. The two thinking-off cells are low-risk: they fail only if a non-thinking agent needs roughly 16 to 39 steps (lone) before its first `finish()`. The informative size for that mode is 100, which is run only if thinking off is the better mode | As worded |
| C3 | S1 judged to K_eq has higher mean recall than S3 (16 cells) | Each cell is testable. The summary sentence will read "not shown" under the design's own predictions and summary rule, and a failed superiority test cannot say the cascade is "no worse" (R3-7) | "S1 is ahead in x of 16 cells, behind in y, and no worse than S3 by more than 0.1 in z", with the margin fixed now |
| C4 | At self-stop the never-returned share of R exceeds the returned-and-not-marked share (100K, each mode) | Yes | As worded |
| C5 | Scan within 10x of its ideal-engine bound, two hosts | Yes. At the planning rate the ratio is 7.1, inside the predicted 3 to 8 | As worded |
| C6 | Per-query cost at Q = 64 at most half the Q = 1 cost | Yes; the consequence for N_x is now worded as derived | As worded |
| C7 | Engine model within 25% in the median, per run type | Yes. The consequence if it fails is stated for lone runs only, and that fallback has no data for some cells (R3-3) | As worded, plus the fallback's coverage |

Implied but not stated: nothing new. The scope sentence (a general 9B model, sparse answer sets) now travels with C1 and C3 (L5).

## Findings

All are minor. Ordered by how much they shape the implementation.

### R3-1. The closed loop is not full for much of what is run in it, and no rule says what those runs cost - Minor

- **Concerns:** terms list, F17, section 4.2, P7, P9, E5, quoted: "a closed loop of 64 slots, each refilled from the queue of (query, seed) runs for one corpus size and configuration as soon as its run ends, so concurrency is constant; costs are taken from the steady part"; "In the steady part of a closed-loop run the measured GPU-seconds are split across the runs in flight".
- **Problem:**
  1. The queue is finite. When it empties, 64 runs are still in flight and drain with concurrency falling from 64 to 1. That is 21% of the runs of a 300-run queue (three seeds), 64% of a 100-run queue (the 300 and 3K sizes, the stock agent, E10a), and every run of P7's cells (47 development queries, one seed) and of P9 (20 queries), which never reach 64 in flight at all. The runs caught in the drain are not a random subset: they are the last in queue order and, by length bias, the long ones, whose late steps define the last mark.
  2. "Costs are taken from the steady part" gives those runs no cost. An implementer can drop them, charge them the drain's wall time (up to 1.75 times the steady price per step with thinking off and 6.5 times with thinking on, by the design's own table), or price their tokens at the steady rate. The three give different K_eq.
  3. P7's tie-break ("lower mean agent cost") and the equal-cost placement of every development cell need workload costs for queues that are never steady, so those costs can only be modelled; the design does not say so.
  4. Unverified, and smaller: the three seeds of a query share a system prompt and query, and with thinking off the first search string will often be identical across seeds. If it is, seeds two and three get the first step's 6,500 result tokens from the prefix cache. With a self-stop after one to three steps that is a visible share of the self-stop cost, and it is a subsidy a workload of distinct queries would not get.
- **Evidence:** recomputation (queue arithmetic; step table). Round 2's R2-11 asked for a closed loop or attribution by instantaneous concurrency; v3 adopted the closed loop and left the ends open.
- **Threatens:** agent cost in the workload regime: about a tenth of the steps behind C2's and C3's workload cells, about a third at the one-seed sizes that place N_x, and all development costs. Inside the 0.75x to 1.25x band on average if handled sensibly; outside it for individual runs if the drain is charged at wall time.
- **Author's likely reply, and why it does not settle it:** "Steady part means we price at the steady rate." That is one of three readings, and it is not what "measured ... split across the runs in flight" says for a run that is never in the steady part.
- **Resolve by:** keep the loop full: pad every queue with filler runs (development queries, or the queue wrapped around) from the start if it is shorter than 64 and until the last registered run has ended, and discard the fillers. State that the first minute or so after start is excluded. Order the queue so that seeds of one query are not adjacent, or count the first step's tokens from transcript structure. Say that development-cell costs are modelled.

### R3-2. The thinking agent's reasoning is discarded inside a tool loop on the strength of a card sentence that the model's own template implements the other way - Minor

- **Concerns:** F11, F15, section 10, quoted: "**Reasoning** is never passed back: each step's reasoning is decoded once and discarded, as the model card advises for history"; "The card says history 'should only include the final output part' [14]".
- **Problem:** The card's sentence is about multi-turn conversations and says the rule "is implemented in the provided chat template". That template drops reasoning only for assistant turns before the last real user query; for turns after it, which is every step of a tool loop, it renders the reasoning back, and it does not count tool responses as user queries. So the model's native behaviour in an agent loop is to keep its reasoning, and v3 removes it at every step. The stated reason for the change was the context bound (r2-5), but the bound does not need it: at 800 tokens per step and one compaction about every three steps, kept reasoning adds about 2.4K tokens between compactions and can be dropped at compaction with everything else. Keeping it costs little prefill, because the tokens are already in the cache from decoding.
- **Evidence:** Qwen3.5-9B chat template and model card, opened this session [S1][S2]. The only quantified effect found is for another vendor's models: about 3% on a coding benchmark from passing reasoning back across tool calls [S3]. Nothing was found for this model, so the size here is unknown and probably small.
- **Threatens:** S3-on in 12 of the 25 cells (14 if thinking on is C1's better mode), in the direction of the scan and cascade on recall; size unverified, which is why this is minor. The design already lists "discarded reasoning" among the private choices in section 10, but E9b does not say whether the stock agent keeps it, so nothing isolates it.
- **Author's likely reply, and why it does not settle it:** "Most OpenAI-style clients drop the reasoning field, so this is what users get." Possibly, but the evidence line says the card advises it, and the card's own template does not.
- **Resolve by:** either keep reasoning for the steps since the last compaction (the template's rendering) and drop it at compaction, or keep v3's rule and add one P7 cell for the thinking mode with reasoning kept (47 runs, about 0.6 GPU-hours) and report the difference. Correct F11's evidence line either way. If reasoning is kept, note that vLLM returns it as `reasoning` while the template reads `reasoning_content` [S4].

### R3-3. The fallback for a failed cost model has no data for the lone cells at 10K, and the minimum viable study says it does - Minor

- **Concerns:** section 1 (consequences), section 4.2, E6, minimum viable study, quoted: "if C7 is refuted for lone agent runs, the lone-regime cells of C2 and C3 are decided on the directly measured lone queries only (E6)"; "Lone cost is measured directly ... at N in {1K, 100K} in each thinking mode and at 100 and 10K for the better mode"; "lone runs for 20 queries at 1K and 100K in both modes ... It supports ... C2 and C3 in both regimes with the lone cells checked on the measured subset".
- **Problem:** C3 has four lone cells at 10K and C2 has one (Delta(10K), thinking on). In the full plan a lone measurement at 10K exists for the better mode only, so two or three of the eleven lone cells cannot be decided by the fallback; in the minimum viable study none of the five 10K cells can. Where the fallback does apply it has 20 queries and one seed, for which the power to detect a difference of 0.1 is about 0.3, so it will mostly return "not shown". No consequence is stated if C7 fails for workload totals, where the model sets the split between a run's early and late steps.
- **Evidence:** the run plan; recomputation.
- **Threatens:** nothing unless C7 fails for lone runs. With thinking on a lone step is about 92% decode at a single-stream rate, which is easy to fit, so failure is more likely with thinking off.
- **Resolve by:** one of: (a) measure lone at 10K for both modes instead of at 100 (about 1.7 GPU-hours for thinking on, 0.2 for off); (b) say that step costs do not depend on N, so a model validated at 1K and 100K is taken as validated at 10K, and that under the fallback the 10K lone cells are reported as "modelled, unvalidated" and leave the family. Correct the minimum viable study's sentence.

### R3-4. Under P4's no-reuse branch the registered F1 test of C1 is no longer exact, and the estimator check cannot be run as described - Minor

- **Concerns:** C1, section 6, P4, quoted: "F1 at N = 10K (exact ...)"; "the whole 10K base for each query (exact at N <= 10K)"; "Above 25 (no reuse): the full 10K-base cache is built for half A only; half B gets gold, the top stratum, agent-returned documents and the 1K base, with its false positives at 3K and 10K estimated from the 1K base"; "it is emulated at N = 10K for all 100 queries".
- **Problem:** If prefix reuse does not work, S0's false positives at 10K are exact for 50 queries and, for the other 50, a count from the 1K base weighted by 10. That is the estimator round 2 showed to be biased upward for per-query F1 (R2-4), now inside the registered test for half the units, and only for S0. The emulation check "for all 100 queries" needs exact 10K counts that half B would not have. The design does not say what C1's F1 cell does in that branch.
- **Evidence:** the design's text; E2a recomputed at 29.6 GPU-hours without reuse against the 25-hour trigger, so the branch fires whenever reuse fails. Round 1 and round 2 both left reuse on this model unverified.
- **Threatens:** C1's F1 cell, toward S0, by roughly +0.005 to +0.025 in macro F1 (half of round 2's simulated range, since most near-miss false positives sit in the exact top stratum) against a standard error of 0.03 to 0.04. Contingent on the branch.
- **Resolve by:** state now that under the no-reuse branch C1's F1 cell is tested on half A only (n = 50, exact), with half B reported as a bracketed estimate, and that the emulation check runs on half A.

### R3-5. C1's F1 cell compares the scan at an F1-tuned threshold with the agent at a stop point chosen for recall, and the audit that corrects F1 samples a different corpus size - Minor

- **Concerns:** C1, E5s, F9, F15, section 5, B3, section 6, quoted: "higher mean recall than the better agent mode at its harness end, and higher mean F1"; "tau_F1(N): maximises development macro F1"; "'Better mode' is the one with higher development recall"; "persist favours agent recall"; B3 "Frame: CRUMB evaluation queries at N = 100K"; "C1's F1 test is withdrawn" if more than half of sampled disputed positives are MATCH.
- **Problem:**
  1. For the F1 cell the scan's operating point is tuned for F1 on development data. The agent's is the harness end: after its own `finish()` it is told up to ten times to "search differently for matches you may have missed", marks are final, and both its mode and its grid cell were selected on recall. Whether the nudged marks raise or lower its F1 is unknown, but nothing gives the agent an F1-oriented operating point, and its F1 at self-stop is free to compute.
  2. Moving the F1 test to 10K (r2-4) left the audit at 100K. The corrected F1, the 30% ceiling rule and the rule that withdraws C1's F1 test are all computed from disputed positives at 100K at tau_F1(100K). Half of the scan-only sample comes from the top-ranked stratum, nine tenths of which is not in the 10K corpus, and all of it is selected under a different threshold from the one the tested F1 uses.
- **Evidence:** the design's text. The direction of point 1 is not established, which is why this is minor.
- **Threatens:** the reading of C1's F1 cell (1 of 25) as "the scan is also more precise than the agent".
- **Resolve by:** (a) fix now which agent stop point the F1 cell uses: per mode, the one of self-stop and harness end with the higher development macro F1; or report F1 against both stop points and both modes and call the F1 half supported only if it holds against all. (b) Draw the audit sample for the F1 test from the 10K frame (S0's positives at tau_F1(10K) and the agent's marks at 10K; everything there is exact and needs no weights), and keep the 100K sample for the 100K description. Human time only.

### R3-6. tau_F1(100K) is chosen on the estimate that is biased upward, which pulls the threshold down and S0's and S1's recall at 100K up - Minor

- **Concerns:** E5s, section 6 (thresholds), C1 (recall at 100K), C3 (eight cells at 100K), quoted: "tau_F1(N) is chosen on development macro F1 ... by the stratified estimator (top 2,000 exact plus the development base weighted to N) for 100K".
- **Problem:** v3 reports S0's F1 at 100K as a bracket because the per-query plug-in is biased upward (r2-4), but it does not say which of the two estimates chooses the threshold. The plug-in's bias grows with the tail count, that is, as the threshold falls, so maximising it picks a threshold below the true optimum. The threshold sets the judge's recall on gold, which is what C1's recall cell and C3's eight cells at 100K test, with F1 only in a secondary family.
- **Evidence:** simulation with this reviewer's assumptions (47 queries, answer sets spread like CRUMB's, about three exact and five tail false positives per query at the optimum): the plug-in choice was below the true optimum in 45% of draws and above it in 1%; development recall at the chosen threshold was 0.626 against 0.598 at the true optimum, at a true macro F1 loss of 0.006. With the 5K development base of the no-reuse branch: 60% and 2%, 0.633 against 0.596. Choosing on the pooled-tail estimate was unbiased in both (0.601 and 0.594).
- **Threatens:** S0's and S1's recall at 100K by about +0.03, toward the scan and cascade: irrelevant to C1's recall cell (predicted difference 0.15 to 0.5), about one standard error in the C3 cells predicted near zero.
- **Resolve by:** choose tau_F1(100K) on the pooled-tail estimate, or compute both thresholds and report the 100K cells at each. Free.

### R3-7. C3's summary is "not shown" by the design's own predictions, and a failed superiority test cannot say the cascade is no worse - Minor

- **Concerns:** section 1 (decision rule), C3, section 7, quoted: "a summary sentence about a claim uses its least favourable cell"; "Bootstrap intervals are reported for size and never decide"; C3 self-stop, thinking off: "Difference within +/- 0.05 in both regimes: **not shown**".
- **Problem:** Section 7 predicts "not shown" for at least six of C3's sixteen cells (thinking off at self-stop, four cells; thinking off at the last mark in the workload regime, two; more are predicted to straddle zero). Under the summary rule C3 is then "not shown" whatever the other ten cells do, which is known before any run. More important, the question the design asks is whether a plain cascade makes the agent unnecessary, and the answer to that in those cells is "no worse", which the registered rule cannot return: intervals never decide, and no margin is fixed.
- **Evidence:** the design's text; recomputation: with 100 queries and a per-query standard deviation of 0.3, a lower interval bound above -0.10 is reached with probability about 0.91 when the true difference is zero, and above -0.05 with probability about 0.38. A margin of 0.10, the difference the design says it can detect, is therefore usable; 0.05 is not.
- **Threatens:** the interpretation of C3, not any number.
- **Author's likely reply, and why it does not settle it:** "Registering all sixteen and predicting nulls is the honest version." It is, and it should stay. The addition costs nothing and turns six predicted non-results into results.
- **Resolve by:** fix a margin now (0.10) and a fourth status for C3 cells, "no worse", when the 95% interval of S1 minus S3 lies above the negative margin; report C3's summary as counts by status instead of by its least favourable cell.

### R3-8. The 8,000-token step cap silently overrides the k grid - Minor

- **Concerns:** F6, F11, B5, P7, section 2, quoted: "Fixed k from {5, 10, 20}, chosen in P7 per thinking mode"; "the tool results of one step are capped at 8,000 tokens; documents past the cap are not returned and stay unseen"; L_cap "smallest of {512, 1024, 2048}".
- **Problem:** At 650 tokens per document a step returns at most 12 documents in evidence mode (a), so the cell labelled k = 20 is k = 12. If P2 picks L_cap = 1024 the three cells are 5, 6 and 6 documents; at 2048 all three are 3, the grid has one cell in mode (a), and 150 steps show at most 450 documents. Round 2 found the same kind of conflict between the grid and the old C_max / 3 rule; the cap now bounds the context correctly but the grid was not redrawn.
- **Evidence:** recomputation.
- **Threatens:** the description of the selected configuration and the comparability of P7's cells; not a claim.
- **Resolve by:** define the grid in documents that fit (k = min(k, floor(8,000 / L_d))) after P2, drop cells that coincide, and say in the tool result how many documents were returned.

### R3-9. Several budget lines assume the cheaper branch, and the stated contingency contradicts the "never cut" list - Minor

- **Concerns:** section 9, quoted: E5 "21 to 25"; E6 "7 to 9"; minimum viable study "about 60 GPU-hours" and "about 2 GPU-hours" of lone runs; "the plan then drops, in this order, the 300 and 3K sizes, the third seed at 1K, and S2, before touching anything else"; "Never cut: ... three seeds".
- **Problem:**
  1. E5's range is reproduced by the S3 runs and the stock agent alone (20.3 to 25.1 GPU-hours). S2's 900 runs are not in it: about 1.4 to 6.7 hours for the agent part plus 2 to 3 for live judge calls at 100K, on this reviewer's assumptions about S2's step size.
  2. The design's own predictions make thinking on the better mode (higher recall in C1's row). Then the lone runs cost 7.2 GPU-hours, not about 4, and the concurrency sweep, whose thinking mode is not given, costs about 8.5 hours on two hosts if run with thinking on. E6 is then about 16, not 7 to 9. The minimum viable study's lone runs are 3.8 hours, not 2, and the study as a whole is 58 to 76.
  3. Must-run in that branch is about 100 to 115 GPU-hours instead of 76 to 98. It still fits 100 to 150 with the cut order, but should-run items would go.
  4. If P7's first cell shows runs near the cap, S3 alone is about 70 GPU-hours and lone thinking runs are 19 minutes each. The listed drops recover perhaps 15 to 25 of the extra 50. And the second drop, "the third seed at 1K", is on the never-cut list and removes a seed from all four of C2's cells at 1K before a no-claim arm (S2) is touched.
- **Evidence:** recomputation (table below).
- **Threatens:** completion, not a claim.
- **Resolve by:** add S2 to E5; state the sweep's mode (thinking off is enough to fit the decode-against-batch curve); quote E6 and the minimum viable study for the thinking-on case; reorder the contingency to S2, then the 300 and 3K sizes, and replace the third-seed drop by a rule that fits the budget (for example a lower step cap chosen in P9, applied to every arm).

### R3-10. The stock agent, the must-run answer to "strawman", is not specified where it differs most - Minor

- **Concerns:** K7, E9b, section 7, quoted: "stock agent (k = 5, first 512 tokens, repeats allowed, append-only context, thinking as the better mode, answer taken as every document id listed in the final message)"; prediction "Recall at harness end below the main agent's".
- **Problem:** Not stated: whether it stops at its own final message (so "harness end" is its self-stop and the comparison with the main agent's nudged harness end mixes in the persist rule), its turn limit, whether reasoning is kept, and what happens to an append-only context in the 64-slot loop. At 2,560 tokens per step the context passes the per-slot memory share (43.9K tokens) at step 17 and is 102K at step 40, before any kept reasoning, so the loop would preempt or must run with fewer slots.
- **Evidence:** recomputation.
- **Threatens:** the one diagnostic that bounds the private choices; descriptive.
- **Resolve by:** state: stops at its own final answer, turn limit, reasoning as the template renders it, number of slots chosen so contexts fit; compare it with the main agent at self-stop as well as at harness end.

### R3-Q1. Are the registered directions frozen now, or re-derived after E1 and P7? - Question

- **Concerns:** C2 (cell directions), section 7, section 5, quoted: "Cost-dependent numbers follow from the step costs derived in section 9 and from two assumptions that P7's first cell replaces"; "section 9 is recomputed from it".
- **Problem:** C2 registers a sign per cell, and two of the signs depend on rates that are assumptions until E1. The planning rates put prefill at 7.1 times its ideal bound and single-stream decode at 2.4 times. If prefill turns out two or three times faster with decode unchanged, a thinking step in the workload regime costs 24 to 31 scan decisions instead of 17, a self-stop after 10 to 25 steps costs 240 to 780, and the cell "thinking on, workload: Delta(1K) > 0" becomes a coin flip or reverses. Either answer is legitimate, since E1 and P7 use development data only, but the design should say which: directions fixed today and reported as refuted if wrong, or re-registered once, after E1 and P7's first cell and before any evaluation run, with the change logged.

### R3-Q2. The deadline is still missing - Question

- **Concerns:** section 9, quoted: "Calendar: **not decided: needs the course deadline from the user.**" Carried from round 1 Q3 and round 2 Q4. It cannot be resolved in the document and is not counted against the design. It decides between the full plan and the minimum viable study, and R3-9 makes the full plan about 100 to 115 GPU-hours if thinking on is the better mode.

## Every decision

Verdicts: sound / weak / unjustified / biased -> arm / ambiguous / inconsistent. "r2" means the earlier verdict stands and was only read.

| ID | Decision or value | As designed (v3) | Verdict | Reason (source or finding) |
|---|---|---|---|---|
| A1 | Claims | C1 to C7, cell by cell | sound | every cell has its runs; R3-5, R3-7 on wording |
| A2 | Meaning of "beats" | curves; claims at stated costs | sound | both modes and every grid cell on the axis |
| A3 | Corpus sizes | 100 to 100K; extra sizes for the better mode | sound | thinking off is bounded only as "below 1K" unless it is the better mode |
| A4 | Answer-set sizes | claims on sparse sets only | sound | r2-6 resolved |
| A5 | One query or workload | both | sound | |
| A6 | Static corpus | static, index charged cold | sound | |
| A7 | GPUs | one H200 | sound | |
| A8 | Regimes | both registered; lone named the latency reading | sound | r2-1 resolved |
| B1 | "Matches" | grades 1 and 2; grade-2 line | sound | open only for P1's lookup |
| B2 | Completeness | verified positives, audit | sound | r2 |
| B3 | Label audit | stratified, weighted, frame at 100K | weak | the tested F1 is at 10K (R3-5) |
| B4 | Retrieval unit | whole document | sound | |
| B5 | Text cap | smallest cap within 0.02 on recall and F1 | sound | interacts with the step cap (R3-8) |
| B6 | Cleaning | as shipped, leakage check | sound | |
| B7 | Evidence beyond the cut | counted as a miss | sound | |
| C1d | Sparse collection | CRUMB SetOps | sound | r2 |
| C2d | Dense collection | SYNERGY+, descriptive | sound | |
| C3d | Number of collections | one for claims | sound | |
| C4d | Roles | 10 development reviews from the official training split | sound | r2-Q3 resolved |
| C5d | Corpus construction | nested random base plus gold | sound | "N" is the base size; the corpus is N + R (see ambiguities) |
| C6d | Hard base | one 10K base (should) | sound | |
| C7d | SYNERGY+ inclusion rule | fixed in advance | sound | |
| C8d | Training exposure | closed-book probe | sound | |
| C9d | Licence and build | | sound | r1 |
| D1 | Query text | dataset text | sound | |
| D2 | CRUMB queries | 100, two halves, zero-gold excluded | sound | |
| D3 | SYNERGY+ units | C4d | sound | |
| D4 | Query types | descriptive | sound | |
| D5 | Revising queries | never | sound | |
| D6 | Paraphrase | skipped, stated | sound | |
| D7 | Same query; agent may rewrite | yes | sound | |
| E1s | Judges | zero-shot for claims; Kev should-run | sound | |
| E2s | Read-out | endpoint chosen in P3 | sound | |
| E3s | Kev read-out | own server | sound | r1 |
| E4s | Layout | document first | sound | |
| E5s | Threshold | tau_F1(N) on macro F1; tau_R | weak | which estimate chooses tau_F1(100K) is not said (R3-6); a full-scan threshold applied to S1's top K is conservative for S1 and still unstated |
| E6s | Calibration across queries | pooled | sound | |
| E7s | Batch and token budget | swept | sound | |
| E8s | Reading order | random for S0 | sound | |
| E9s | Context length | cap + query + template | sound | |
| E10s | Stability | cached once; P8 | sound | |
| F1 | Agent model | Qwen3.5-9B; E10a named | weak | accepted limitation, scope sentence carried (L5) |
| F2 | Loop | native tool calling | sound | |
| F3 | System prompt | team-written, 5 revisions, self-stop logged | weak | no acceptance rule for a revision, and the stop sentence sets the point where 15 of 25 cells are taken; "No budget figure" beside a nudge that says "Budget remains" |
| F4 | Tools | search, mark, finish alone in its step | sound | r2-7 resolved |
| F5 | Retriever | same as S1 | sound | |
| F6 | k | {5, 10, 20} | inconsistent | the step cap makes 20 into 12, or all cells into 3 at L_cap 2048 (R3-8) |
| F7 | Text per result | modes (a) and (b) | sound | |
| F8 | Repeats | unseen only | sound | |
| F9 | Stop rule | record finish, nudge as tool response | sound | |
| F10 | End of a run | cap 150; 10-step stall; last mark registered | sound | the last mark is a stop chosen with hindsight and favours the agent, which is the conservative side; F10 and P9 word the raise criterion differently |
| F11 | Memory | 8,000-token step cap; compaction to one block; reasoning discarded | weak | the context is bounded (recomputed: at most about 40K per run against 43.9K per slot); the evidence for discarding reasoning does not imply it (R3-2) |
| F12 | Reply cap | 1,024 / 8,192 | sound | |
| F13 | Malformed replies | error message; three end the run | sound | self-stop for a run ended this way before any `finish()` is not defined |
| F14 | Sampling | card values, 3 seeds | sound | card values confirmed again [S2] |
| F15 | Thinking | both modes are arms | sound | r2-3 resolved |
| F16 | Context window | C_max plus one step | sound | |
| F17 | Runs in flight | closed loop of 64; lone subset named | ambiguous | queue ends and short queues (R3-1) |
| F18 | Agent's answer | marked set at a step | sound | |
| F19 | S2 | titles and verdicts; live judge calls; cost by definition | ambiguous | the stall rule and "last mark" presuppose a mark tool S2 does not have; cost missing from E5 (R3-9) |
| G1 | Same model | yes | sound | |
| G2 | Text per document | identical | sound | |
| G3 | Tuning effort | lists per arm | weak | unchanged from r2: thresholds per N for the scan, one agent configuration chosen at 10K; disclosed |
| G4 | Tuning data | development only | sound | no evaluation leak found in any selection step |
| G5 | Fixed costs | warm headline, cold sensitivity | sound | |
| G6 | Proponent endorsement | both modes; E10a | sound | |
| G7 | Failures | timed and counted | sound | |
| H1 to H5 | Engine, version, stack, server, precision | | sound | r2 |
| H6 | Engine settings | per workload; 0.78 / 0.12 split | weak | carried from r2: 0.12 x 141 GB = 16.9 GB for a 17 GB embedder plus its document matrix; a `max_num_seqs` sweep above 64 cannot matter with 64 slots |
| H7 | GPU | one H200 | sound | r1 |
| H8 | Host variation | stated subset | sound | |
| H9 | Warm-up | 200 requests | unjustified | carried; harmless, E1 checks flatness |
| I1 | Quality in claims | macro recall and F1 | sound | F1 tested where exact |
| I2 to I9 | Targets, secondary, unit, costs, common unit, memory, supporting, left out | | sound | |
| J1 to J3 | Unit, units, repeats | | sound | |
| J4 | Test and interval | sign-flip permutation; bootstrap for size | sound | |
| J5 | Multiple comparisons | 25 tests, Benjamini-Hochberg | sound | 2 + 5 + 16 + 2 = 25; power 0.83 at the ninth-ranked level |
| J6 | Split | fixed by seed | sound | |
| J7 | Predictions | section 7, two columns | sound | reproduces, two small exceptions in "Recomputed numbers" |
| J8 | Exclusion | infrastructure faults only | sound | |
| J9 | Timing claims | thresholds per type | sound | fallback coverage (R3-3) |
| K1 to K6 | Retrievers, fusion, baselines | | sound | r2 |
| K7 | Recognisable agent | E9b, must | ambiguous | R3-10 |
| K8 | Stronger agent | named model, own convention, pilot first | sound | r2-14 resolved |
| K9 | Other ablations | | sound | |
| L1 to L5 | Reporting | | sound | |
| 1 | Summary rule | least favourable cell | weak | R3-7 |
| 4.2 | Matching rule | attributed (workload), modelled (lone) | weak | R3-1, R3-3 |
| 5 | Agent selection criterion | harness-end recall, one-standard-error band | weak | accepted limitation; every cell placed on the equal-cost axis |
| 6 | Lazy cache and bracket | exact where claimed; bracket at 100K | sound | in simulation the truth lay inside the bracket in 88 to 98% of draws: a bracket in expectation, not a bound |
| 8 | P4 go/no-go | 25 GPU-hours | weak | the branch changes what C1 tests (R3-4) |
| 9 | Step-cost table | four cells | sound | reproduces exactly |
| 9 | Budget lines | 76 to 98 must | weak | R3-9 |
| 9 | Minimum viable study | about 60 GPU-hours | inconsistent | 58 to 76; lone 10K cells not on the measured subset (R3-3, R3-9) |
| 9 | Cut order and contingency | | inconsistent | third-seed drop against "never cut" (R3-9) |

Decisions the design never made explicitly:

- What a run costs when it is in flight outside the steady part, and how queues shorter than 64 are run (R3-1).
- Which estimate, plug-in or pooled-tail, chooses tau_F1(100K) (R3-6).
- What C1's F1 cell is tested on under P4's no-reuse branch (R3-4).
- The rule for accepting a system-prompt revision. The grid has a criterion; the five revisions do not, and each one moves the self-stop step.
- The stock agent's stop, turn limit, memory and concurrency (R3-10).
- S2's stall rule and last mark (presumably "no new positive verdict").
- Where the cost of one retrieval call in K_eq is measured, and s_doc for a judged set of tens of documents (carried from round 2).
- Whether C2's directions are frozen or re-registered after E1 (R3-Q1).

## Ambiguities and undefined terms

| Term or passage | Readings it admits | Why it matters |
|---|---|---|
| "costs are taken from the steady part" | drop runs outside it; charge drain wall time; price tokens at the steady rate | R3-1 |
| "N" and "C_S0(N) = N x s_doc" | base size; base plus the query's gold | at N = 100 the corpus is 8% larger on average (up to 20%) than N, where N_x is predicted for two cells |
| "by the stratified estimator" (tau_F1 at 100K) | per-query plug-in; pooled tail | R3-6 |
| "10 consecutive steps with no new mark" for S2 | no new positive verdict; undefined | S2 has no mark tool |
| "self-stop" when three malformed replies end the run first | the end step, flagged; undefined | small share of runs |
| "all earlier tool results are replaced by one block" | assistant tool-call turns kept; dropped with their results | the template pairs each call with a response; prompt size differs by about 70 tokens per past step |
| "tool time" in the lone cost model | as logged in the 64-slot run (contended); as measured lone | tens of milliseconds per step |
| P9 "marks arriving after a 10-step dry spell" against F10 "still marking in the 10 steps before the cap or stall" | two different measurements | which runs trigger a raise, and to what value |
| "Concurrency sweep B in {1, 8, 32, 64} on 32 queries" | thinking mode; how 64 in flight are made from 32 queries | E6's cost (R3-9) |
| E1 and P4 "run first" against P4 "at the chosen L_cap" | P4 needs P2, which needs P3's prompt; the index build in E1 needs L_cap; E4 needs E0's settings | order of the first jobs; an implementer can settle it |
| "least favourable cell" | least favourable to the claim; to the scan | C2's cells point both ways; presumably the claim |

## Design vs code vs results

Not applicable: nothing is implemented.

## Recomputed numbers

Scripts: `/private/tmp/claude-501/-Users-aysha-Desktop-ThinkFast-QueryFaster/2bb60617-7f84-49f3-b311-bbff9860d3d7/scratchpad/work/r3_check.py` and `/private/tmp/claude-501/-Users-aysha-Desktop-ThinkFast-QueryFaster/2bb60617-7f84-49f3-b311-bbff9860d3d7/scratchpad/work/r3_sim.py` (session scratch, not part of the project). "Assumed" marks this reviewer's assumptions.

| Quantity | Stated | Recomputed | From | Match |
|---|---|---|---|---|
| s_doc; C_S0 at the six sizes | 0.071 s; 7.1 to 7,100 s | same | 710 tokens at 10K tokens/s | yes |
| Step, thinking off, lone | 1.2 s (17 decisions) | 1.21 s (17.0) | 0.65 + 70 x 8 ms | yes |
| Step, thinking off, workload | 0.7 s (10) | 0.69 s (9.7) | 0.65 + 70 x 0.6 ms | yes |
| Step, thinking on, lone | 7.6 s (107) | 7.61 s (107.2) | 0.65 + 870 x 8 ms | yes |
| Step, thinking on, workload | 1.2 s (17) | 1.17 s (16.5) | 0.65 + 870 x 0.6 ms | yes |
| Workload step against the prefill floor | at or above it | 0.69 and 1.17 s against a floor of 0.65 s | r2-2's floor | yes |
| Self-stop in decisions | 17 to 51; 10 to 30; 1,100 to 2,700; 170 to 420 | 17 to 51; 10 to 29; 1,072 to 2,680; 165 to 413 | 1 to 3 and 10 to 25 steps | yes |
| K_eq per document read, self-stop | about ten times (on, lone); 1.7 times (on, workload) | 10.7; 1.65 | step table / 10 | yes |
| K_eq per document read, last mark, thinking off | 1.9 lone, 1.1 workload | 1.70 and 0.97 from the step table; the common factor 1.12 is not derived anywhere | | no, small |
| Reading identity | 0.92 | 0.915 | 650 / 710 | yes |
| Run cost, workload | 21 s and 48 s; 1.8 and 4.0 GPU-hours per 300 runs | 20.8 and 46.9 s; 1.73 and 3.91 | 30 and 40 steps | yes |
| E5 | 21 to 25 | 20.3 to 25.1 for S3 and the stock agent; S2 adds 1.4 to 6.7 plus 2 to 3 for live judging | assumed for S2: k_S2 = 50, 30 tokens per row, 1,000 to 1,500 uncached pairs per query | no: S2 missing (R3-9) |
| E6 | 7 to 9 | lone runs 4.2 (better mode off) or 7.2 (on); sweep about 1.8 (off) or 8.5 (on) on two hosts | assumed decode cost between the lone and 64-slot rates | only with the sweep in thinking off |
| Lone runs in the minimum study | about 2 | 3.8 | 20 x 2 sizes x (30 x 1.21 + 40 x 7.61) s | no |
| Minimum viable study | about 60 | 58 to 76 | sum of its lines | low end only |
| S3 if runs reach the cap | "about fourfold" | 69.9 GPU-hours for both modes, three sizes, three seeds; a lone thinking run is 1,142 s, above C_S0(10K) = 710 s | 150 steps | yes for the factor; the drops do not cover it (R3-9) |
| Development cache | about 570K pairs; 330K in the branch | 564,303; 329,303 | 47 x (10,000 or 5,000 + 2,000 + 6.45) | yes |
| E2a | about 1.5 million pairs; 12 to 20 | 1,500,820 pairs; 11.9 with a shared pass for the base, 29.6 without reuse, 20.7 in the branch | | yes |
| E4; E7 | 7; 4 | 6.1; 5.9 if nothing is reused | | yes; E7 at risk without reuse |
| Totals | 76 to 98 must; 19 should; 12 stretch | same from the table | | yes |
| c_p; E_d at B = 1 | about 14 us; about 235 | 13.3 to 14.6 us; 238 | | yes |
| E_d at B = 64 | about 6 (5K context); about 13 (24K) | 6.2; 15.4 (14.1 at B = 100) | (16 GB + 64 x 32.8 KB x T) / 4.8 TB/s / 64 / 14 us | yes; 13 is slightly low |
| Planning rates against the ideal bound | not stated | prefill 7.1x, lone decode 2.4x, decode at 64 slots 7.0x | | - (R3-Q1) |
| KV budget | 92 GB, 2.8M tokens, about 44K per run | 92.0 GB, 2.81M, 43.9K; peak per run 24K + 8K + 8.2K = 40.2K | | yes; the context is bounded |
| Break-even N*_A | about 28 lone; under 10 at 64 slots | 27 to 35; 7 to 8 | assumed T_sys 500 to 1,000, D 60 to 82 | yes |
| C6 floor | 9.9% | 9.9% | | yes |
| Family size | 25 | 2 + 5 + 16 + 2 = 25 | | yes |
| Power, difference 0.1, n = 100 | about 0.9 | 0.92 unadjusted; 0.83 at the ninth-ranked Benjamini-Hochberg level; 0.60 at SD 0.45 | normal approximation | yes at SD 0.3 |
| Power of the lone fallback | not stated | 0.32 (n = 20, SD 0.3, unadjusted) | | - (R3-3) |
| Documents per step under the 8,000-token cap | k from {5, 10, 20} | 5, 10, 12 at 650 tokens; 5, 6, 6 at L_cap 1024; 3, 3, 3 at 2048 | | no (R3-8) |
| Runs in flight when the queue empties | "concurrency is constant" | 21% of 300; 64% of 100; all of 47 and of 20 | | no (R3-1) |
| Stock agent context | not stated | 43K tokens at step 17, 102K at step 40, 384K at step 150 | 5 x 512 tokens per step, append-only | - (R3-10) |
| Bracket for S0's F1 at 100K | truth "taken to lie between" | plug-in +0.03 to +0.04, pooled-tail -0.02 to -0.04; truth inside in 88 to 98% of draws | simulation, three assumed relations between tail count and R | mostly |
| Threshold chosen on the plug-in | not stated | below the true optimum in 45 to 60% of draws, above in 1 to 2%; recall +0.03 to +0.04 | simulation, assumed score model | - (R3-6) |
| "No worse" with a margin | not planned | probability 0.91 at margin 0.10 and 0.38 at 0.05 when the true difference is 0 | n = 100, SD 0.3 | - (R3-7) |

## Could not verify

- **How much discarding reasoning costs a Qwen3.5-9B tool loop:** searched for measurements of passing reasoning back across tool calls; found one vendor figure for other models [S3] and nothing for this model. The template was read through a fetch tool that returns quoted excerpts, not the raw file; the excerpt shows a `<think>` block rendered for every assistant turn after the last user query, and whether an empty block is rendered when no reasoning is passed was not confirmed.
- **Whether identical first searches across seeds produce cross-seed cache hits on vLLM 0.33.0 for this model:** not checked; depends on the block-boundary behaviour that P4 and E1 measure.
- **The prefill rate of the 9B model on an H200:** still an assumption (10K tokens/s, 7.1 times the design's own bound). R3-Q1 depends on it; E1 settles it.
- **S2's cost:** the design gives no step size for it; the figures in R3-9 are this reviewer's assumptions.
- **The direction of the agent's F1 change between self-stop and harness end** (R3-5): no evidence either way; development runs in P7 will show it.
- Round 2's open items (the meaning of CRUMB's grades, per-review abstract coverage, the SYNERGY+ research-question field) are unchanged and assigned to P1.

## Holds up

- Both regimes are registered for every cost claim, with one cell (thinking on, lone, 1K) where the scan is predicted to win and several where "not shown" is predicted. That is a real pre-registration.
- The step-cost table follows from the stated rates in all four cells, sits above the prefill floor round 2 derived, and every figure in section 7 that depends on it reproduces. The budget totals reproduce.
- The reading identity is correct and is the right way to say what an equal-cost comparison can show.
- Workload totals are measured and only the split is modelled; each loop is one configuration, so the mean cost per run does not depend on the model. Lone costs are modelled from transcript structure, not from logged cache misses, and with thinking on they are about 92% single-stream decode, which is the easiest term to fit.
- The context is bounded: 24K plus one 8K step plus an 8.2K reply is 40.2K tokens per run against 43.9K per slot. Every document is shown in full for at least one model call before compaction, and documents cut by the step cap stay unseen, so neither rule gives the agent less evidence per document than the judge gets.
- Registering C3's persist cost at the last mark gives the agent a stopping point chosen with hindsight. It is the conservative side for the design's hypothesis, and the harness-end reading is beside it.
- E2a, E5, E2b, E3 is executable in that order, and S2 has what it needs: verdicts from the cache at 10K and below, live judge calls elsewhere, thresholds fixed in E0, cost by definition.
- No selection step uses evaluation data: thresholds, the text cap, fusion, BM25 parameters, the agent grid, the better mode and the prompt are all chosen on the 47 validation queries, and the consequences of E8 and C7 are fixed in advance. The scan's thresholds and the agent's configuration are both tuned on corpora built from the same nested bases as evaluation, with different queries, which is symmetric.
- The exactness list in section 6 is right outside the P4 branch: recall for S0, S1 and R0 at any K needs only gold pairs and ranks.
- Sampling values for both modes match the card [S2].

## Sources read

All read 2026-11-14.

1. [S1] Qwen3.5-9B chat template - https://huggingface.co/Qwen/Qwen3.5-9B/raw/main/chat_template.jinja - R3-2 (reasoning is rendered for assistant turns after the last user query; tool responses are not counted as queries)
2. [S2] Qwen3.5-9B model card - https://huggingface.co/Qwen/Qwen3.5-9B - R3-2 ("No Thinking Content in History" is stated for multi-turn conversations and as implemented in the template; nothing on tool loops), F14
3. [S3] OpenAI cookbook, "Better performance from reasoning models using the Responses API" - https://developers.openai.com/cookbook/examples/responses_api/reasoning_items - R3-2 (about 3% from including reasoning items; other models, another task)
4. [S4] vLLM reasoning outputs - https://docs.vllm.ai/en/stable/features/reasoning_outputs/ - R3-2 (field named `reasoning`, formerly `reasoning_content`; examples link to v0.33.0)

Web searches run (no page cited unless opened above): preserving reasoning across tool calls; vLLM reasoning with tool calling and Qwen3 templates. Rounds 1 and 2's sources were not reopened.

## Resolution of round 2 findings

| Finding | Status | Where addressed, and what remains |
|---|---|---|
| R2-1 | resolved | C2 and C3 registered in both regimes (section 1, J5); lone named the latency reading (terms); consequence if C7 fails for lone runs (section 1); lone runs kept in the minimum study. Remains: the fallback has no data at 10K (R3-3) |
| R2-2 | resolved | Step cost derived per regime and above the prefill floor; section 7 in two columns with sourced step counts; reading identity stated; P7's first cell measures steps before the grid. Remains: budget branches (R3-9); whether directions are re-derived after E1 (R3-Q1) |
| R2-3 | resolved | Both modes are arms with three seeds; every grid cell placed on the equal-cost axis; one-standard-error band; self-stop logged per revision; limitation stated in section 10. Remains: no acceptance rule for prompt revisions (decision table, F3) |
| R2-4 | resolved | F1 test moved to 10K where it is exact; bracket at 100K; emulation at 10K; 10K development base; macro-F1 tuning; stratified, weighted audit. Remains: the P4 branch (R3-4), the audit frame (R3-5), the estimate that chooses the threshold (R3-6) |
| R2-5 | resolved | Step cap, compaction to one bounded block, reasoning not passed back, nudge as tool response, preemptions counted; the bound holds on recomputation. Remains: the k grid against the cap (R3-8); the reason given for discarding reasoning (R3-2) |
| R2-6 | resolved | SYNERGY+ descriptive, no registered test; evaluation set fixed; two groups fixed in advance; C3 stated as a sparse-set claim |
| R2-7 | resolved | Self-stop is the cap, flagged, when `finish()` is never called; `finish()` with other calls is ignored; cap-bound cells labelled |
| R2-8 | resolved | Registered at the last mark, harness end beside it; S1s named as the cascade that pays a stopping cost |
| R2-9 | resolved | E2 split around E5; thresholds in E0; S2's live calls and cost definition; S1s and CAL at N <= 10K; S1's F1 beyond K_max labelled. Remains: small gaps in the "depends on" column (ambiguities) |
| R2-10 | resolved | Shares of R, defined for every query; claim retitled; harness-end split by cause |
| R2-11 | partly resolved | Closed loop, lone subset named, lone cost from transcript structure. Open: queue ends and queues shorter than 64 (R3-1) |
| R2-12 | resolved | Consequence worded as derived, relative to the workload regime; 64-question limit noted |
| R2-13 | resolved | Threshold per run type, held-out runs listed, worst case beside each |
| R2-14 | resolved | Kev cut before E10a; model named, card and reference loop read |
| R2-Q1 | resolved | Gold is grades 1 and 2, grade-2 recall as a second line, zero-gold queries excluded; the meaning of the grades is P1's to find |
| R2-Q2 | resolved | Both decisions made (reasoning not passed back; nudge as a tool response). The first is questioned on its evidence in R3-2 |
| R2-Q3 | resolved | Evaluation set, query fields (P1 prints them) and threshold named |
| R2-Q4 | open | Needs the user (R3-Q2); not resolvable in the document |

## Resolution (filled in on the next round)

| Finding | Status | Where addressed |
|---|---|---|
| R3-1 | | |
| R3-2 | | |
| R3-3 | | |
| R3-4 | | |
| R3-5 | | |
| R3-6 | | |
| R3-7 | | |
| R3-8 | | |
| R3-9 | | |
| R3-10 | | |
| R3-Q1 | | |
| R3-Q2 | | |
