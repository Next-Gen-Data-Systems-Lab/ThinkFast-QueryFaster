# Critique: full scan, cascade and search agent for find-all queries (design v2)

- **Date:** 2026-11-14
- **Reviewed:** `docs/design/2026-11-14-scan-vs-agent-find-all.md`, version v2 (draft, under critique). No code and no results exist; the "design vs code vs results" section is therefore empty.
- **Round:** 2 (previous: [round 1](2026-11-14-scan-vs-agent-find-all-r1.md))
- **Reviewer independence:** this reviewer had not seen v1 or v2 before; round 1's findings were read after the design, and its "Holds up" items were not re-verified except where noted.
- **Not used as evidence:** the midterm report beyond its Introduction, Problem Statement and Background; any earlier experiment, result or code.
- **Finding IDs:** round 2 findings are numbered R2-1 onward so they cannot be confused with round 1's F1 to F16.

## Verdict

**Sound with changes.** Both round 1 blocking findings are really resolved, not reworded: C3 is now matched at the agent's own cost and C2 is a recall-at-equal-cost crossover with a grid that reaches down to 100 documents. No new blocking problem was found. Six major problems remain or were introduced by the revision, and all six can be repaired on paper or with about one GPU-hour: the cost claims are registered only in the regime where costs are modelled and the design predicts it wins (R2-1); the workload-regime planning rate is below a floor that follows from the design's own numbers, so its predictions for that regime are not derivable (R2-2); the agent is selected by a criterion that ignores cost and the self-stop point, where seven of the ten primary tests are evaluated (R2-3); the tail estimator is unbiased for a count but biased upward for the scan's per-query F1, which is what C1 tests (R2-4); the compaction rule does not bound the context once stubs, multi-call steps or retained reasoning are counted (R2-5); and the SYNERGY+ leg of C3 compares something other than what the claim says, on about 11 units if the official split is used (R2-6).

Counts: 0 blocking, 6 major, 8 minor, 4 questions.

Do first: (1) register C2 and C3 in the workload regime as well and keep a one-hour lone-regime measurement in the minimum viable study; (2) rewrite section 7's workload rows from the prefill floor and replace "10 to 20 steps" with a sourced range; (3) change the agent selection criterion, or require C3 against both thinking modes; (4) add the free 10K emulation of the tail estimator and the bracketing F1 estimate; (5) cap the stub block and decide what happens to reasoning text between steps.

## Claims under review

| # | Claim as worded (v2) | Supportable as worded? | Wording the evidence could support |
|---|---|---|---|
| C1 | S0 at full cost has higher mean recall, and higher mean F1, than S3 at persist end; CRUMB, N = 100K | Recall: yes (exact; needs only gold pairs). F1: only if S0's per-query F1 at 100K is estimated without the upward bias in R2-4 | As worded, with "F1 for S0 at 100K is an estimate; supported only if it also holds under the conservative pooled-tail estimate" |
| C2 | Delta(100) < 0 and Delta(10K) > 0 in the lone regime, so N_x lies between | Testable. The 10K leg is low-risk: S0 in random order gets 2 to 3% of its recall there, so any agent with mean recall above about 0.03 passes. The informative quantity is N_x, which depends on the cost model. Lone regime only (R2-1) | "N_x at self-stop, with its interval, in each regime; Delta(100) and Delta(10K) tested in each regime" |
| C3 | S1 judged to K_eq has higher mean recall than S3 at self-stop and persist end; CRUMB 10K and 100K, and SYNERGY+ at persist end; lone regime | CRUMB: testable, but against one agent configuration chosen by a cost-blind criterion (R2-3), and only in the lone regime (R2-1). SYNERGY+: not as worded (R2-6) | "... than S3 in the selected configuration and in the other thinking mode, in both regimes. On SYNERGY+, reported separately for reviews whose whole corpus the agent was shown" |
| C4 | At self-stop more missed gold documents were never returned than were returned and not marked; N = 100K | Testable once the unit is defined (R2-10). At self-stop it mostly measures the decision to stop | "At self-stop most missed gold documents had not yet been returned; at persist end the split is x / y / z by cause, including runs ended by a rule" |
| C5 | Scan's measured cost within 10x of its ideal-engine bound, two hosts | Yes | As worded |
| C6 | Per-query cost at Q = 64 is at most half the Q = 1 cost, "so N_x moves up at least twofold when queries can be batched" | First clause: yes. Second clause: derived, not measured, and N_x is defined in the lone regime while batching presupposes concurrent queries (R2-12) | "... at most half. The workload-regime N_x would move up by about the inverse factor (derived)" |
| C7 | Cost model predicts held-out runs within 25% in the median | Only once the held-out set is defined; a pooled median is set by whichever run type is most numerous (R2-13) | "Median absolute error within 25% separately for scans, lone agent runs and workload totals" |

Implied but not stated: that the lone regime is the cost comparison. With one run on a whole H200, GPU-seconds equal wall seconds, so the lone regime is a latency comparison; the operator's cost that I4 names is the workload regime.

## Findings

Most severe first.

### R2-1. The cost claims are registered only in the regime the design predicts it wins, where costs are modelled; the minimum viable study then drops the only measurement behind them - Major

- **Concerns:** section 1 (C2, C3), A8, J5, section 4.2, section 7, section 9 (minimum viable study), quoted: "Claims C2 and C3 are stated for the lone regime"; "lone favours scan, workload favours agent"; "Workload-regime results are reported without a claim (prediction in section 7: no difference or S3 ahead at self-stop)"; "A lone-regime cost is measured directly for 20 queries per N and, for all 100 queries and 3 seeds, computed from the logged tokens of the workload-regime trajectories with the fitted lone-regime rates"; minimum viable study "still supports C1 to C4 ... drops ... the lone-regime measurements (C2 and C3 then rest on modelled costs only and say so), E7 and C5 to C7".
- **Problem:**
  1. Seven of the ten primary tests (C2 x 2, C3 x 5) are placed in the lone regime. The design's own table says that regime favours the scan and predicts the opposite sign in the other one (C3 workload self-stop: "S3 ahead by 0.05 to 0.15"; C2 workload: "Delta > 0 at every N"). A result that goes against the scan is therefore classified as descriptive before any run, and a result for the scan gets the supported / refuted apparatus. Lens 2 asks whether a comparison is made at the operating point that flatters one arm; this is that, applied to the regime.
  2. The measurement quality is the wrong way round. In the workload regime the totals are measured for all 100 queries and 3 seeds (only the split across runs is attributed). In the lone regime the cost of every one of the 300 trajectories per N that the tests use is a model output; the check is 20 separately measured lone runs per N with one seed, and on SYNERGY+ no lone run is listed at all (E6 and F17 give CRUMB sizes only), so C3's SYNERGY+ test rests entirely on modelled cost.
  3. The minimum viable study drops E6 and C7 together. C2 and C3 then depend on an engine model that is fitted on microbenchmarks and never checked against a single agent run, while the measured workload totals for the same runs are in hand and carry no claim. "Supports C1 to C4" holds for C1 and C4 only.
  4. No consequence is stated for C2 and C3 if C7 is refuted.
- **Evidence:** the design's text; recomputation: keeping 20 lone queries at N in {100, 10K, 100K} costs about 1.0 GPU-hour at the design's lone rate (60 runs x 50 steps x 1.2 s), against a minimum viable study of about 65.
- **Threatens:** the interpretation of C2 and C3 (7 of 10 primary tests), and all of them under the minimum viable study.
- **Author's likely reply, and why it does not settle it:** "A claim is a prediction; we report both regimes with predictions for each." The report's headline will quote the registered family. The regime with the better measurements and the less favourable prediction should not be the one without a test. After R2-2 the predicted reversal in the workload regime also loses its derivation, so there is no longer a stated reason to expect different signs.
- **Resolve by:** (a) register the workload-regime versions of C2 and C3 in the primary family, with directions restated after R2-2 (same runs, no GPU cost; the family grows from 10 to 17 and Benjamini-Hochberg absorbs it), or make the workload regime primary and report the lone regime as the latency reading on its measured subset. (b) Say in section 1 that the lone regime is a latency comparison. (c) Keep about one GPU-hour of lone runs in the minimum viable study, or word it as "supports C1 and C4, and C2 and C3 in the workload regime". (d) State what happens to C2 and C3 if C7 fails for lone agent traces (for example: decided on the measured lone queries only). (e) Add 10 to 20 lone SYNERGY+ runs to E6, or mark that test's cost as unchecked.

### R2-2. The workload-regime step rate is below a floor set by the design's own numbers, and the self-stop step count contradicts the evidence the design cites - Major

- **Concerns:** section 9 planning rates, section 7 (C2, C3 rows), A3, A8, quoted: "10K prefill tokens/s ... 710 tokens per pair (650 document, 60 question) ... an agent step with thinking off 1.2 s lone and 0.15 s in the workload regime"; "Workload: the same self-stop equals 21 to 42 documents, so Delta > 0 at every N and N_x is below 100"; "Workload, self-stop (K_eq 21 to 42): S3 ahead by 0.05 to 0.15; persist end (K_eq about 320)"; "self-stop after 10 to 20 steps".
- **Problem:**
  1. Prefill is compute-bound and already saturated by a scan ("a scan already fills the GPU"), so concurrency cannot make it cheaper. A step that puts k new documents of L_d tokens into the context costs at least k x L_d uncached prefill tokens in any regime, which is k x L_d / (L_d + L_q) = 0.92 k scan decisions at any prefill rate. The design's workload figure (21 to 42 documents for 10 to 20 steps) is 2.1 decisions per step. The floor is 4.6, 9.2 and 18.3 for k = 5, 10 and 20 in evidence mode (a), and 3.6 and 7.2 for k = 10 and 20 in mode (b). Only mode (b) at k = 5 (1.8) fits. In seconds at the planning rate: 0.33, 0.65 and 1.30 s per step against the stated 0.15 s.
  2. The lone figure decomposes as 0.65 s prefill plus 0.55 s decode at k = 10. Concurrency removes most of the decode share and none of the prefill share, so the lone-to-workload ratio is at most about 1.8x at k = 10 and 2.7x at k = 5, not 8x. Consistent workload values: K_eq at self-stop of at least 50 to 190 (design: 21 to 42) and at 150 steps of at least 750 to 1,440 (design: about 320).
  3. Consequences: the workload rows of section 7 ("N_x below 100", "S3 ahead") are not derivable from the design's rates; A8's "lone favours scan, workload favours agent" is much weaker than stated, which removes the reason given for confining claims to one regime (R2-1); and agent-heavy budget lines are low. S3 on CRUMB alone (18 workload runs) is 3.8 GPU-hours at 0.15 s and 50 steps per run, but 9 to 17 at the floor and 27 to 51 if runs reach the 150-step cap. E0 (P7's 8 cells, 5 prompt revisions, and P9, which removes the stall rule and doubles the cap so every run goes to 300 or 600 steps) is the most exposed line.
  4. "Self-stop after 10 to 20 steps" has no source and sits between the two regimes of the evidence the design cites in F9 and F15: a general 32B model made 0.94 search calls per query, and a 20B model made 1.87 at low reasoning effort, 13.64 at medium and 23.87 at high [S10]. With thinking off, one to three steps is the better-supported expectation; that is 17 to 51 scan decisions lone, which puts N_x below the grid and makes Delta(100) > 0 (a refutation of C2's first half) the likely outcome. With thinking on, and decode priced lone, 10 to 20 steps cost roughly 1,000 to 2,000 scan decisions (assumption: 800 reasoning tokens per step at 8 ms per token), which puts N_x between 1K and 3K. The predicted "between 100 and 1K" is the one range neither case supports.
  5. E6 is budgeted at 7 GPU-hours whichever mode P7 selects. Under the same assumption the 120 lone runs cost about 2 hours with thinking off and about 12 with thinking on at 50 steps per run (35 at the cap).
- **Evidence:** recomputation (table below; script path there); [S10] opened this session.
- **Threatens:** section 7 as a pre-registration (C2 and C3 rows, both regimes); the budget of E0, E5 and E6; indirectly R2-1.
- **Author's likely reply, and why it does not settle it:** "The rates are placeholders until E1." The floor is stated in scan decisions and does not depend on the rate. The step-count point depends on the model, which is why it needs a range by thinking mode instead of one number.
- **Resolve by:** (a) derive the agent step from the cost model in both regimes: uncached prefill tokens / rate + decoded tokens x per-token decode cost at that concurrency, for each grid cell. (b) Rewrite section 7's C2 and C3 rows as two columns (thinking off: 1 to 3 steps; thinking on: 10 to 25) and say which outcome would count as surprising in each. (c) Recompute E0, E5 and E6 from the floor after E1, and make P7's first cell the measurement of steps per run before the rest of the grid is launched. (d) State the identity in section 4: K_eq is never less than about 0.92 times the number of documents the agent read in full.

### R2-3. The agent is selected by a criterion that ignores cost and the self-stop point, where most primary tests are evaluated - Major

- **Concerns:** section 5 selection criterion, F3, F15, P7, C2, C3, C4, quoted: "Selection criterion, fixed now: mean recall at persist end on development data (workload regime, one seed); configurations within 0.02 of the best are separated by lower mean agent cost"; "the mode with higher development recall becomes the main configuration"; system prompt "there is no limit on searches, and missing a match is worse than one more search".
- **Problem:**
  1. C1 is the only primary claim evaluated at persist end regardless of cost. C2 (2 tests), C3 at self-stop (2) and C4 (1) are evaluated at self-stop, and C3 at persist end (3) is evaluated at equal cost. Persist-end recall does not depend on when the first `finish()` occurs, so neither the 8-cell grid nor the 5 prompt revisions is ever scored on the point where five tests are taken; and cost enters only as a tie-break inside a 0.02 band, which is about half of one standard error of a paired mean over 47 development queries with one seed (0.3 / sqrt(47) = 0.044).
  2. The criterion will tend to pick the most expensive configuration. Thinking is the largest known recall lever [S10] and, lone, the largest cost lever: under the assumption in R2-2 a thinking step costs about 6 times a non-thinking one, so K_eq at the same step count grows by the same factor (150 steps: about 15,500 documents, more than the whole 10K corpus). S1's recall rises steeply with K in that range. An agent proponent entering an equal-cost contest would choose the configuration on the agent's cost-recall frontier, not the one with the highest recall at any cost.
  3. A2 promises a "whole recall-versus-cost curve per arm". S1 has one (K is swept offline). The agent has a single trajectory from a single configuration.
- **Evidence:** the design's text; recomputation; [S10] for the size of the reasoning-effort effect on recall and search calls.
- **Threatens:** C3 on CRUMB (4 tests) and C2's N_x, in the direction of the cascade and scan; size unknown, possibly the sign at self-stop.
- **Author's likely reply, and why it does not settle it:** "Selecting on recall favours the agent." It favours the agent on C1. On the equal-cost claims it can hand the cascade several times the depth for a few points of agent recall.
- **Resolve by:** (a) free: E9a already runs the other thinking mode at 10K and 100K, exactly C3's CRUMB sizes. Report C3 as supported only if S1 at K_eq is ahead of both modes, each at its own cost (give E9a three seeds if the budget allows; one workload run per seed and size). (b) Report every development grid cell on the equal-cost axis (agent recall minus S1 recall at that cell's K_eq, at self-stop and persist end); this needs only gold pairs and ranks, which the development cache has. (c) Either select the main configuration by that margin for C2 and C3 and by persist-end recall for C1, or keep one configuration and state the limitation with (b) beside it. (d) Have P7 report the distribution of the self-stop step per cell, since the prompt wording sets it.

### R2-4. The tail estimator is unbiased for a false-positive count but biased upward for the scan's per-query F1, and the 100K threshold rests on a handful of weighted documents - Major

- **Concerns:** section 6 lazy cache, E5s, I1, C1, E4, quoted: "S0's false positives = exact count within the judged top stratum + 10 x the count among 10K-base documents that fall outside that stratum"; "The same stratified estimator gives tau_F1(100K) on development data"; "E4's two full 100K scans check the estimator against exact counts"; I1 "per-query F1 ... macro-averaged over queries"; development cache "gold pairs, the 3K nested base, and the top 2,000".
- **Problem:**
  1. The estimator is unbiased for the count: the 10K base is a random tenth of the 100K base, drawn independently of any ranking. But C1's F1 test uses per-query F1 = 2TP / (2TP + FP + FN), which is convex in FP. Plugging an unbiased, noisy FP estimate (steps of 10) into a convex function biases the result upward. Only S0 is affected; S3's marks are exact. Simulation with CRUMB's real answer-set sizes, a true-positive rate of 0.75 and 2 to 5 exact false positives in the top stratum gives a bias in macro F1 of +0.01 to +0.02 at one true tail false positive per query, +0.02 to +0.05 at three, and +0.03 to +0.065 at ten. The design's own C1 prediction (recall 0.65 to 0.85, F1 0.3 to 0.6) implies 8 to 22 false positives per query in total, so the affected range is the predicted one. The predicted F1 difference is -0.1 to +0.2 and the standard error of the test is about 0.03 to 0.04, so the bias is of the size that decides "supported" against "not shown".
  2. tau_F1(100K) is chosen on development data from a 3K base, where each sampled tail document stands for 33.3. Over all 47 development queries the expected number of sampled tail false positives is 1.4 times the true per-query tail count: about 4 events at three per query and 14 at ten. Each event moves the pooled count by 33 against about 227 pooled true positives. The 100K threshold, which sets S0's recall and F1 in C1, S1's threshold in C3 and S2's verdicts, is therefore decided by the scores of 4 to 14 documents (coefficient of variation of the tail estimate 27 to 49%).
  3. The stated check cannot see either problem: two full scans are at most two queries, and per-query estimates move in steps of 10.
  4. Two smaller mismatches push the same way or add noise. The threshold maximises pooled (micro) F1 while the claim uses macro per-query F1. The development queries have smaller answer sets than the evaluation queries (mean 6.45 against 8.23; 32% against 20% with R of 1 or 2; computed from the released qrels, see "Recomputed numbers"), so thresholds are tuned at a lower prevalence than they are used at.
  5. The audit frame inherits the same sampling: at 100K the scan-only disputed positives are observed only on judged documents, so a uniform sample of 100 over-represents the top stratum, where unlabelled true matches are most likely, and inflates corrected precision unless tail documents carry weight 10.
- **Evidence:** recomputation (below).
- **Threatens:** C1's F1 test (direction: favours S0), every S0 and S1 number at 100K through the threshold, corrected precision at 100K.
- **Author's likely reply, and why it does not settle it:** "The estimate is labelled and E4 checks it." Labelling does not remove a directional bias from a registered test, and the check has two data points.
- **Resolve by:** (a) free validation: at N = 10K everything is exact for all 100 queries, so emulate the estimator there (top 500 exact plus the 1K base weighted by 10) and report the error in macro F1 and in the chosen threshold. (b) For C1's F1 test report two estimates of S0's F1 at 100K: the per-query one (biased upward) and one that replaces each query's tail count by the pooled tail mean (biased downward when tail counts vary across queries: -0.002 to -0.085 in the same simulation); call F1 supported only if it holds under both. Alternatively move the F1 test to 10K, where it is exact, and report 100K as an estimate. (c) Build the development cache on the 10K base instead of 3K: 329K more pairs, 0.7 GPU-hours with document reuse and 6.5 without; weight 10 and 3.3 times the events. (d) Tune tau_F1 on the metric that is tested (macro F1), and report the development and evaluation R distributions side by side. (e) Draw the audit's scan-only sample by stratum (top, tail) and weight it.

### R2-5. The compaction rule does not bound the context: stubs grow without limit, one step may carry eight searches, and reasoning text is not covered - Major

- **Concerns:** F11, F6, F16, F10, the "Step" definition, F15, F9, quoted: "every earlier tool result is replaced by one line per document (id, title, marked or not), leaving the system prompt, the query, the stubs and the latest step"; "A cell is excluded if one step's results exceed C_max / 3"; "effective bound is C_max"; "A call may carry up to 8 tool calls"; "Step cap 150 on CRUMB and 300 on SYNERGY+"; "at 32.8 KB per token and 100 runs in flight that is about 28K tokens per run".
- **Problem:**
  1. The low-water rule itself is fine while it works: with in-place replacement the prefix up to the first replaced tool result stays cached, and one compaction every three steps re-prefills about 840 tokens against 19,700 new ones (4%), consistent with the design's "below 15%". Round 1's threefold tax is gone.
  2. But the stub block is never bounded. It grows by k lines per search. With 15 to 25 tokens per line on CRUMB, stubs plus the latest step pass 24,000 tokens at step 66 to 110 for k = 10 (cap 150; 22K to 38K tokens of stubs at the cap). With 30 to 45 tokens per line on SYNERGY+ (paper titles), they pass it at step 18 to 27 for k = 20 and step 43 to 65 for k = 10 (cap 300; 90K to 270K tokens of stubs at the cap, the upper end beyond the model's 262,144-token window). For a review of median size the stubs for the whole corpus are 25K to 38K tokens (R2-6 gives the sizes). From then on every step exceeds C_max, the memory derivation (28K per run at 100 runs) no longer holds, and vLLM handles a shortfall of KV space by preempting requests and recomputing them later [S4], a cost the harness does not log as harness-induced.
  3. The cell-exclusion rule tests k x L_d only. A step may carry 8 searches: at k = 10 in mode (a) that is 52K tokens of results in one step, twice C_max. Separately, the rule as written removes k = 20 on CRUMB in mode (a) (13K > 8K) and k = 50 on SYNERGY+ in both modes (17.5K and 12.8K), so the grids are smaller than F6 states and the "more per step on dense sets" that round 1 F10 asked for stops at 20.
  4. Reasoning text is not addressed. The model's chat template keeps the reasoning of every assistant turn that follows the last real user message and drops it for earlier turns; tool responses do not count as user messages [S3]. In a tool loop that is one user turn, all earlier reasoning stays in the prompt if the harness passes it back: 800 tokens per step is 120K tokens by step 150, and F11 replaces tool results only. If the harness does not pass it back, each step's decode state is discarded and the transcript the model sees differs from what it generated. If the nudge after `finish()` is sent as a user message, the template drops all earlier reasoning at that point, which re-prefills the whole transcript and changes the agent's memory exactly at the self-stop boundary. The model card's own advice is that history "should only include the final output part" [S2]. None of this is decided (R2-Q2), and thinking on is the mode the selection criterion is likely to choose (R2-3).
- **Evidence:** recomputation; [S2], [S3], [S4]; review sizes from the SYNERGY repository files (R2-6).
- **Threatens:** agent cost and feasibility on SYNERGY+ (C3's fifth test, every SYNERGY+ agent number); on CRUMB, long persist runs at k = 10 and any thinking-on configuration; the stated concurrency of the workload regime.
- **Author's likely reply, and why it does not settle it:** "P7 will show it." P7 would show failures, but the design has no rule for them, and the fix changes what the agent remembers, which is a design decision.
- **Resolve by:** (a) keep stubs for marked documents only and replace the rest by a count ("312 documents seen, not marked") plus the list of past search strings; results are unseen-only, so the agent does not need the rejected ids. On SYNERGY+ cap the marked list too (ids without titles). (b) Apply the bound to a step, not a search: limit tool calls per step so that calls x k x L_d stays under C_max / 3, or truncate results past it. (c) Decide and write down: reasoning passed back or not; compaction of reasoning; the role of the nudge message. Measure each option's hit rate in E1. (d) Count preemptions from the engine's log in I8.

### R2-6. On SYNERGY+ the agent is shown the whole corpus, so C3's fifth test is not a cascade-versus-agent comparison, and it may have about 11 units - Major

- **Concerns:** C3 (SYNERGY+ at persist end), F6, F10, C4d, D3, section 10, quoted: "SYNERGY+ at persist end, lone regime"; "Step cap 150 on CRUMB and 300 on SYNERGY+"; "SYNERGY+: {10, 20, 50}"; "every document in the corpus having been returned"; "SYNERGY+ development reviews are taken from the dataset's official training split if one ships"; "SYNERGY+ has a few dozen units".
- **Problem:**
  1. Sizes. The repository's raw label files carry `label_abstract_included` for all 119 reviews, with at least one abstract-stage inclusion in 54 (16,574 abstract-stage against 4,231 final inclusions, the figures round 1 could not confirm). Those 54 reviews have a median of 2,442 records (interquartile range 1,027 to 6,104) and a median of 232 abstract-stage inclusions (prevalence about 10%). After the design's "released abstract only" filter, at the collection-wide 34.2% coverage (an assumption: coverage per review was not checked), the median review has about 835 records and 80 positives.
  2. With 300 steps and k = 20 the agent can be shown 6,000 documents, which covers the whole corpus of about 98% of these reviews (74% even before the abstract filter). The persist phase then ends by the "every document returned" rule: S3 has read everything, in context. Its cost is close to a scan's prefill, and can be lower, because the agent reads the eligibility criteria once and the scan repeats them for every record (about 29 s against 54 s for the median review at the planning rate, before decode). K_eq is then between about half of N and N.
  3. So the test compares the judge on the top 50 to 100% of a ranking with the agent's in-context marking of 100%: a comparison of who selects (the S3 against S3r question), not of retrieval against agentic search. It is also in the regime the project's own criteria call trivially scannable (under a minute per query). Recall-only, with no precision guard, on a set where prevalence is 10%.
  4. Units. The official split is by review, 80/20, stratified by domain, size and inclusion rate [S1]. If evaluation means the official test split, about 11 of the 54 reviews are evaluation units, before C7d (6 reviews may fall under 200 records after the abstract filter). Section 10 says "a few dozen". The design does not say which (R2-Q3).
  5. Section 7's SYNERGY+ row quotes the judge at tau_R; E5s says claims use tau_F1. The test's threshold is undefined.
- **Evidence:** SYNERGY repository files in the session scratchpad (provenance and limits under "Sources"); [S1]; recomputation.
- **Threatens:** C3's SYNERGY+ test (1 of 10 primary) and the reading of the dense collection as evidence about retrieval.
- **Author's likely reply, and why it does not settle it:** "Round 1 asked for larger k and cap on dense sets." It did, to stop the cap from binding; the consequence is that the corpus binds instead, and the claim's wording has to follow.
- **Resolve by:** (a) decide the evaluation set now: a small seeded development subset of the official training reviews and every other eligible review for evaluation (about 40), or the official test split with the unit count stated. (b) Report SYNERGY+ in two groups fixed in advance: reviews whose corpus the agent exhausted (a selection comparison, reported with F1) and the rest. (c) Move the registered SYNERGY+ test to self-stop, where coverage is still at stake, or make SYNERGY+ descriptive and say C3 is a sparse-set claim. (d) Name the threshold. (e) P1 should print per-review N and R after the abstract filter; if the median is under about 1,000, say that the dense collection does not test scale.

### R2-7. Self-stop is undefined when the agent never calls `finish()`, or calls it beside other tools - Minor

- **Concerns:** terms list, F9, F10, quoted: "Self-stop: the moment of the agent's first `finish()`"; "Before self-stop: only the step cap"; "the claim is on self-stop cost, which no harness rule bounds".
- **Problem:** A model told that "there is no limit on searches" may search to the cap, most plausibly with thinking on. For those runs self-stop is the cap, and five primary tests are then bounded by a harness rule after all (round 1 F2 in a smaller form). A step can also carry a search and `finish()` together; the search's results are "returned" although the agent stopped without seeing them, which moves documents into C4's returned-not-marked column.
- **Resolve by:** define self-stop as the first `finish()` or the cap, flagged; have P7 and the results report the share of runs with no `finish()`; if it exceeds a stated share, say the self-stop claims are cap-bound. Reject `finish()` issued with other calls, or execute it last and count the step's results as not returned.

### R2-8. Persist-end cost includes the harness's own stall window - Minor

- **Concerns:** F10, C3, terms list, quoted: "10 consecutive steps with no new mark"; "Persist end: the moment the harness ends the run".
- **Problem:** Every run that ends by the stall rule is charged at least 10 steps that added nothing, and K_eq at persist end is computed from that cost. S1 is given its depth with no stopping cost at all. For a 40-step run this is 25% of the cost, which the 0.75x sensitivity happens to cover; for a 25-step run it is 40%, which it does not.
- **Resolve by:** pre-declare a second reading of the persist-end tests at the cost of the last new mark, and report both. S1s is the arm that pays a stopping cost on the cascade side; say so.

### R2-9. The run order has a cycle, and several offline arms need judgments the lazy cache does not hold - Minor

- **Concerns:** section 9 table (E2, E3, E5), F19, section 6, P4, quoted: E2 "Depends on E0, E5 for agent-returned documents"; E5 "S2 on CRUMB at 1K, 10K, 100K ... Depends on E0"; E3 "Offline: thresholds; ..."; "Verdicts come from the cache (lazily filled)".
- **Problem:** (a) S2 at 1K and 10K needs the 10K-base cache that E2 builds, and E2 needs E5's returned documents. It is executable only if E2 is split (gold, 10K base and top stratum before E5; returned documents after). (b) At 100K S2's searches return documents outside the top 5,000, so every S2 run needs live judge calls on cache misses, not only the 20-query check. The run's measured total then contains some judge time and a charge of s_doc per new document on top; which server settings apply (H6 gives the two workloads different ones) is not stated. (c) Thresholds are listed under E3, after the evaluation caches, but S2 shows verdicts at tau_F1(N) during E5 and section 5 requires every decision fixed before any evaluation query runs; they belong in E0. (d) S1s rule (b) draws labelled samples across the whole ranking, including the 100K tail; CAL needs judgments wherever it asks, which under P4's fallback exist for half A only. (e) S1's precision at K_eq is exact only up to K_max = 5,000; with thinking on, K_eq at persist end can exceed it (R2-2). S1's recall is unaffected, since it needs only gold pairs and ranks.
- **Resolve by:** split E2 into two stages in the table; move thresholds to E0; state that S2 makes live judge calls on misses and how their time is separated; restrict S1s (b) to N <= 10K or to the judged sample with its inclusion probabilities; let K_max extend lazily to the largest K_eq observed.

### R2-10. C4's statistic is undefined for queries with no misses, and at self-stop it mostly records the stop decision - Minor

- **Concerns:** C4, section 6, quoted: "One test on per-query (never-returned share minus returned-not-marked share)".
- **Problem:** The two shares sum to one over missed gold documents, so the statistic is undefined for a query (or seed) with recall 1, and the design does not say whether shares are of missed documents or of R, or how seeds combine. Round 1 F11 asked for three categories; v2 moved the claim to self-stop instead. There, with agents that stop after one or two searches [S10], nearly every miss is "never returned" because the agent stopped, which is a finding about stopping and not about what retrieval can reach.
- **Resolve by:** define both terms as shares of R per seed, averaged over seeds (defined for every query). Title the claim as what it measures. Add the persist-end split by cause (never returned while searching; never returned because a rule ended the run; returned and not marked) as the diagnostic of coverage against selection.

### R2-11. The workload regime is not stationary - Minor

- **Concerns:** terms list, F17, section 4.2, quoted: "Workload regime: the 100 evaluation queries of one corpus size in flight together".
- **Problem:** All 100 runs start together and end at different times, so concurrency falls from 100 toward 1 within a run, and the long runs (the ones that define persist end) finish at close to lone prices. A query's cost then depends on when the other queries stopped. Attribution needs the decode exchange rate at the concurrency of each moment, which section 4.2 does not say. The lone-cost model must also use token counts from the transcript's structure, not the logged uncached tokens of the workload run, which include misses caused by eviction that would not occur lone. Which 20 queries are measured lone is not stated.
- **Resolve by:** run the workload as a closed loop (a fixed number of slots refilled from the queue of queries and seeds, costs taken in the steady part), or report concurrency over time and attribute by instantaneous concurrency. Name the lone subset (for example the first 20 of half A by stratum).

### R2-12. C6's second clause mixes regimes and is not measured - Minor

- **Concerns:** C6, section 7, quoted: "so N_x moves up at least twofold when queries can be batched".
- **Problem:** N_x is defined in C2 for the lone regime, single query. Batching 64 queries presupposes 64 queries present together, which is the workload regime for the agent as well, where its per-query cost is lower. Against that baseline the shift is at least twofold if the agent's recall does not rise and its cost does not fall with N (N x agent recall at N is proportional to 1 / s_doc), but no run measures it, and section 7 predicts the workload N_x below the grid.
- **Resolve by:** word the clause as derived, relative to the workload-regime N_x; the refutation rule already covers only the cost ratio. Note that `/v1/systemone` accepts at most 64 questions per request [S5], so 100 evaluation queries share a document state only across requests.

### R2-13. C7's held-out set is not defined - Minor

- **Concerns:** C7, J9, quoted: "held-out runs (other N, other concurrency, agent traces) ... within 25% in the median".
- **Problem:** A median over a pool is decided by the most numerous run type (about 120 lone agent runs against 17 scans and a few dozen workload totals). Section 7's "above 25% on agent traces only" suggests a per-type reading that the claim does not state.
- **Resolve by:** list the held-out runs and require the threshold per type (scan, lone agent, workload total), with the worst case beside each.

### R2-14. The check most likely to reverse the headline is cut before a reference arm with no claim - Minor

- **Concerns:** section 9 cut order, section 10, section 11 (refusal of round 1 F3(c)), quoted: "Cut order ...: E10b, E10a, E9, Kev, ..."; "The condition most likely to reverse C1 and C3 is a search-trained or much larger agent; E10a is a should-run with one seed".
- **Problem:** The refusal to make E10a a must-run is defensible as scoping (see "Round 1 refusals"). The ordering is not: Kev costs 5 GPU-hours of cache plus P5 and half of E7, carries no claim and is on another stack; E10a costs 3 and addresses what the design itself names as the main external threat. Reading the candidate model's card, licence and tool format is laptop work that can be done now.
- **Resolve by:** put Kev before E10a in the cut order; do the card reading before approval so that E10a is not blocked on it later.

### R2-Q1. Which qrel grades are gold on CRUMB? - Question

- **Concerns:** B1, C5d, quoted: "document is in the query's gold set (mean rater score above 1.5 on a scale where 1 is likely and 2 definitely relevant)".
- **Problem:** The released SetOps qrels carry graded labels. In the 423 evaluation queries there are 2,469 documents with label 2.0, 1,009 with label 1.0 and 5 with label 0.0; in the 47 validation queries 194 and 109. The paper's 8.22 relevant per query equals (2,469 + 1,009) / 423, so its count includes label 1. With label 2 only, the mean is 5.84, 24 evaluation and 4 validation queries have no gold document, and the share of queries with R of 1 or 2 rises from 20% to 28%. The paper states the 1.5 rule and the 1 and 2 point ratings [S7]; neither it nor the data card [S8] (as far as each could be read) says what the stored 1 and 2 mean. If label 1 marks "likely relevant" pages, B1's sentence describes only part of the gold set, and a zero-shot judge asked whether a document satisfies the query will reject many of them, which caps recall for every arm.
- **Resolve by:** P1 prints the grade distribution. Define gold (label >= 1 matches the paper's count), drop the five zero-labelled rows, and report recall on label-2 documents as a second line. Stratify D2's sample on the R that will be used.

### R2-Q2. What does the agent keep of its own reasoning, and in what role does the nudge arrive? - Question

- **Concerns:** F9, F11, F15. See R2-5 point 4.
- **Resolve by:** one decision each: reasoning passed back between steps or not; whether compaction covers it; nudge as a tool response to `finish()` or as a user message. State the effect of each on prefix reuse.

### R2-Q3. Which SYNERGY+ reviews are evaluation units, what is the query text, and which threshold does C3 use there? - Question

- **Concerns:** C4d, D1, D3, E5s, section 7. See R2-6 points 4 and 5.
- **Problem (query text):** D1 says "research question and eligibility criteria as shipped". `datasets.toml` in the repository copy has an `eligibility_criteria` entry for nearly every review and no `research_question` key. The research question may live elsewhere (the Dataverse `reviews.csv` was not opened).
- **Resolve by:** P1 prints the fields used for the query and their token lengths (L_q matters: the scan repeats it per record); the design names the evaluation set and the threshold.

### R2-Q4. The deadline is still missing - Question

- **Concerns:** section 9, quoted: "Calendar: **not decided: needs the course deadline from the user.**" Carried over from round 1 Q3. The must-run total is 96 to 128 GPU-hours against roughly 100 to 150, before R2-2's corrections, so the choice between the full plan and the minimum viable study depends on it.

## Round 1 refusals

- **F3(c), search-trained agent as a should-run with one seed:** sound as scoping, on two conditions. The scope ("a general 9B model used as an agent") has to appear wherever C1 and C3 are stated, including the title and abstract of the report; and the cut order should not place E10a before Kev (R2-14).
- **F5(c), choosing L_cap together with the cache block:** sound. L_cap defines the task and should not follow an artefact of one engine release; P4's go/no-go carries the budget consequence, and C6 failing on this release would be an honest result. The documentation still says a hit on a hybrid model resumes only at a block boundary and that the shared-prefix checkpoint is off by default and tied to speculative decoding [S6], so the risk round 1 described is real and P4 remains the gate.

## Every decision

Verdicts: sound / weak / unjustified / biased -> arm / ambiguous / inconsistent. "r1" means round 1's verdict stands and was not re-examined beyond reading.

| ID | Decision or value | As designed (v2) | Verdict | Reason (source or finding) |
|---|---|---|---|---|
| A1 | Claims | C1 to C7 | weak | testable now; regime placement (R2-1), C6 clause (R2-12), C7 set (R2-13) |
| A2 | Meaning of "beats" | curves; claims at stated costs | sound | r1 F1 resolved; the agent's "curve" is one trajectory (R2-3) |
| A3 | Corpus sizes | 100 to 100K, six values | sound | brackets the lone crossover unless self-stop is at 1 to 3 steps, when "below 100" is reported (R2-2) |
| A4 | Answer-set sizes | sparse and dense | weak | the dense set is small: median about 835 records after the filter (R2-6) |
| A5 | One query or workload | both | sound | |
| A6 | Static corpus | static, index charged cold | sound | |
| A7 | GPUs | one H200 | sound | |
| A8 | Regimes | both; claims in the lone regime | biased -> scan | R2-1; the stated 8x gap is not derivable (R2-2) |
| B1 | "Matches" | dataset gold | ambiguous | qrel grades 1 and 2 (R2-Q1) |
| B2 | Completeness | verified positives, audit | sound | stated construct threat with F1 and E8 |
| B3 | Label audit | 400 documents, frame at 100K | weak | scan-only frame is the judged subset; needs weights (R2-4) |
| B4 | Retrieval unit | whole document | sound | |
| B5 | Text cap | smallest cap within 0.02 on recall and F1 | sound | r1 F12 resolved |
| B6 | Cleaning | as shipped, leakage check | sound | |
| B7 | Evidence beyond the cut | counted as a miss | sound | |
| C1d | Sparse collection | CRUMB SetOps full documents | sound | 423 and 47 queries, R 1 to 20, mean 8.22 confirmed from the released qrels |
| C2d | Dense collection | SYNERGY+ abstract-level labels, CLEF fallback | sound | label column, the 54 reviews and both counts confirmed in the repository's raw files; release still to pin |
| C3d | Number of collections | two | sound | |
| C4d | Roles | official training split for development | ambiguous | split is by review, 80/20 [S1]; evaluation set unstated (R2-Q3) |
| C5d | Corpus construction | nested random base plus gold | sound | limitation stated |
| C6d | Hard base | one 10K nearest-neighbour base (should) | sound | |
| C7d | SYNERGY+ inclusion rule | >= 5 positives, >= 200 records after the filter | sound | none of the 54 fails before the filter; about 6 may after it |
| C8d | Training exposure | closed-book probe | sound | |
| C9d | Licence and build | | sound | r1 |
| D1 | Query text | dataset text unchanged | ambiguous | SYNERGY+ research-question field not found (R2-Q3) |
| D2 | CRUMB queries | 100 at every N, two halves | sound | allocation of the stratified draw unstated; power 0.92 at SD 0.3 but 0.60 at SD 0.45 |
| D3 | SYNERGY+ units | all passing C7d | ambiguous | R2-Q3 |
| D4 | Query types | R bucket, domain, template | sound | `template` is in the metadata |
| D5 | Revising queries | never | sound | |
| D6 | Paraphrase | skipped | sound | stated |
| D7 | Same query; agent may rewrite | yes | sound | |
| E1s | Judges | zero-shot Qwen3.5-9B; Kev at N <= 10K | sound | |
| E2s | Read-out | decision endpoint chosen in P3; fallback | sound | 64 questions per request on `/v1/systemone` [S5] |
| E3s | Kev read-out | own server | sound | r1 |
| E4s | Layout | document first | sound | |
| E5s | Threshold | tau_F1(N), tau_R(N) | weak | 100K value set by 4 to 14 weighted documents; micro tuned, macro tested (R2-4) |
| E6s | Calibration across queries | pooled | sound | |
| E7s | Batch and token budget | swept | sound | |
| E8s | Reading order | random for S0 | sound | |
| E9s | Context length | cap + query + template | sound | |
| E10s | Stability | invariance off, P8 | sound | batch and cache dependence documented [S5] |
| F1 | Agent model | Qwen3.5-9B; E10a should | weak | accepted limitation; scope must travel with the claims |
| F2 | Loop | native tool calling | sound | flags match the card [S2] |
| F3 | System prompt | team-written, 5 revisions | weak | wording sets the self-stop point, which nothing scores (R2-3); "no budget figure" against the nudge's "Budget remains" |
| F4 | Tools | search, mark, finish | sound | private choice, checked by E9b |
| F5 | Retriever | same as S1 | sound | |
| F6 | k | CRUMB {5, 10, 20}; SYNERGY+ {10, 20, 50} | inconsistent | the C_max / 3 rule removes k = 20 (CRUMB, mode a) and k = 50 (SYNERGY+); ignores 8 calls per step (R2-5) |
| F7 | Text per result | modes (a) and (b) | sound | |
| F8 | Repeats | unseen only | sound | |
| F9 | Stop rule | record finish, nudge, continue | sound | nudge role undecided (R2-Q2) |
| F10 | End of a run | cap 150 / 300; 10-step stall | weak | self-stop without finish (R2-7); stall window in the cost (R2-8); on SYNERGY+ the corpus binds (R2-6) |
| F11 | Memory | low-water compaction at 24K | inconsistent | re-prefill is small, but stubs and reasoning are unbounded (R2-5) |
| F12 | Reply cap | 1,024 / 8,192 | sound | |
| F13 | Malformed replies | error message; three end the run | sound | |
| F14 | Sampling | card values, 3 seeds | sound | 0.7 / 0.8 / 20 and 1.0 / 0.95 / 20, presence penalty 1.5, confirmed [S2] |
| F15 | Thinking | chosen by development recall | weak | criterion ignores cost (R2-3); retention undecided (R2-Q2) |
| F16 | Context window | "effective bound is C_max" | inconsistent | R2-5 |
| F17 | Runs in flight | 100 together; 20 lone per N | ambiguous | concurrency decays; lone subset unnamed (R2-11) |
| F18 | Agent's answer | marked set at time t | sound | |
| F19 | S2 | titles and verdicts; s_doc per new document | ambiguous | live judge calls at 100K and their timing (R2-9) |
| G1 | Same model | yes | sound | |
| G2 | Text per document | identical | sound | |
| G3 | Tuning effort | lists per arm | weak | the scan gets a threshold per N; the agent one configuration chosen at 10K for six sizes, by a criterion that misses most tests (R2-3) |
| G4 | Tuning data | development only | sound | |
| G5 | Fixed costs | warm headline, cold sensitivity | sound | |
| G6 | Proponent endorsement | grid plus E10a | weak | E10a is cut before Kev (R2-14) |
| G7 | Failures | timed and counted | sound | add preemption counts (R2-5) |
| H1 | Engine | vLLM; Kev server | sound | |
| H2 | Version | 0.33.0 | sound | r1 |
| H3 | One stack | yes | sound | |
| H4 | Server | localhost | sound | |
| H5 | Precision | bf16 | sound | |
| H6 | Engine settings | per workload; 0.78 / 0.12 memory split | weak | 0.12 x 141 GB = 16.9 GB is below the design's own 17 GB for the embedding model, before a 1.6 GB document matrix (100K x 4,096 floats [S9]) |
| H7 | GPU | one H200 | sound | r1 |
| H8 | Host variation | stated subset on two hosts | sound | r1 F5 resolved |
| H9 | Warm-up | 200 requests | unjustified | round number; E1 checks flatness |
| I1 | Quality in claims | macro recall and F1 | weak | macro F1 on an estimated count is biased at 100K (R2-4) |
| I2 | Recall targets | reach, descriptive | sound | |
| I3 | Secondary quality | corrected precision, decomposition, WSS | sound | |
| I4 | Cost unit | exclusive GPU-seconds | sound | equals latency in the lone regime (R2-1) |
| I5 | Costs compared at | scan's full cost; agent's own | sound | r1 F1 resolved; add cost at last mark (R2-8) |
| I6 | Common unit | prefill-token equivalents | sound | |
| I7 | Memory | derived and checked | sound | derivation fails once stubs grow (R2-5) |
| I8 | Supporting metrics | | sound | |
| I9 | Costs left out | stated | sound | |
| J1 | Unit | query; review; mean over seeds | sound | |
| J2 | Units | 100; SYNERGY+ after C7d | ambiguous | SYNERGY+ count (R2-6) |
| J3 | Repeats | 3 seeds | sound | |
| J4 | Test and interval | sign-flip permutation; bootstrap for size | sound | r1 F7 resolved |
| J5 | Multiple comparisons | 10 tests, Benjamini-Hochberg | weak | count is right (2 + 2 + 5 + 1); the family leaves out the measured regime (R2-1); status of a claim with several tests is undefined |
| J6 | Split | fixed by seed | sound | |
| J7 | Predictions | section 7 | inconsistent | workload rows below the prefill floor; step count unsourced (R2-2) |
| J8 | Exclusion | infrastructure faults only | sound | |
| J9 | Timing claims | threshold on both hosts | sound | C7's set undefined (R2-13) |
| K1 | Dense retriever | Qwen3-Embedding-8B | sound | 8B, bf16, up to 4,096 dimensions, instruction format [S9] |
| K2 | Sparse retriever | tuned BM25 | sound | |
| K3 | Fusion | RRF 60 unless one ranker wins | sound | |
| K4 | Non-LLM baseline | R0 | sound | |
| K5 | Cheaper scans | S1, S1s, small embedder | weak | S1s rule (b) at 100K needs tail samples the cache lacks (R2-9) |
| K6 | Domain baseline | CAL, N <= 10K | sound | half A only under P4's fallback (R2-9) |
| K7 | Recognisable agent | E9b, must | sound | matches the published k = 5, 512-token set-up [S10] |
| K8 | Ablations | must and should lists | sound | |
| L1 | Breakdowns | | sound | |
| L2 | Null results | reported with status | sound | |
| L3 | Release | | sound | |
| L4 | Estimates labelled | | sound | add tau_F1(100K) and SYNERGY+ lone costs |
| 4.2 | Matching rule | measured totals, attributed or modelled per query | weak | R2-1, R2-11 |
| 5 | Agent selection criterion | persist-end recall; cost within 0.02 | biased -> cascade | R2-3 |
| 6 | Lazy cache and tail estimator | top 5,000 exact; 10K base x 10 | weak | unbiased for counts, not for macro F1 (R2-4) |
| 8 | P4 go/no-go | 30 GPU-hours | sound | recomputed 16.6 (reuse), 34.5 (none), 24.7 (fallback) |
| 9 | Planning rates | 1.2 s lone, 0.15 s workload | inconsistent | R2-2 |
| 9 | Minimum viable study | about 65 GPU-hours, "supports C1 to C4" | inconsistent | supports C1 and C4 (R2-1) |
| 9 | Cut order | E10b, E10a, E9, Kev, ... | weak | R2-14 |

Decisions the design never made explicitly:

- Which qrel grades count as gold on CRUMB, and what happens to the five zero-labelled rows (R2-Q1).
- Whether reasoning text is passed back between steps and compacted; the role of the nudge message (R2-Q2).
- The SYNERGY+ evaluation set, query fields and claim threshold (R2-Q3).
- Self-stop for a run with no `finish()`; `finish()` issued with other calls (R2-7).
- A limit on tool calls or result tokens per step (R2-5).
- Whether the workload is a closed loop; how attribution follows changing concurrency; which queries are measured lone (R2-11).
- What happens to C2 and C3 if C7 fails (R2-1).
- Where the cost of one retrieval call in K_eq is measured, and s_doc for small K (tens to hundreds of documents; E4's smallest timed scan is 1K).
- S1's threshold: tau_F1(N), tuned for a full scan at prevalence R / N, is applied to a top-K set with far higher prevalence. This is conservative for S1 and should be stated.
- Proportional or equal allocation in D2's stratified sample.
- The status of a claim with several tests when they disagree (C2, C3).

## Ambiguities and undefined terms

| Term or passage | Readings it admits | Why it matters |
|---|---|---|
| "gold set (mean rater score above 1.5)" | qrel label >= 1 (8.22 per query); label 2 only (5.84) | R, recall, strata, 24 queries with no gold (R2-Q1) |
| "self-stop" | first `finish()`; or the cap when there is none | five primary tests (R2-7) |
| "persist end" cost | when the harness ends the run; when the last mark was made | K_eq differs by the stall window (R2-8) |
| "one step's results" (F6) | one search (k documents); all of a step's up to 8 searches | whether C_max can be exceeded in one step (R2-5) |
| "every earlier tool result is replaced" | tool results only; or reasoning as well | context growth with thinking on (R2-5) |
| "the harness then answers" (nudge) | tool response; user message | the template drops earlier reasoning after a user message [S3] |
| "evaluation reviews" (SYNERGY+) | official test split (about 11); all reviews not used for development (about 40) | power of C3's fifth test (R2-6) |
| "computed from the logged tokens" (lone cost) | logged uncached tokens of the workload run; token counts from transcript structure | eviction misses would be carried into the lone cost (R2-11) |
| "in flight together" | all start at once and drain; constant concurrency | per-query cost depends on other queries (R2-11) |
| "held-out runs" (C7) | pooled; per run type | which runs decide the median (R2-13) |
| "never-returned share minus returned-not-marked share" | shares of missed documents; shares of R | undefined at recall 1 (R2-10) |
| "N_x moves up ... when queries can be batched" | relative to the lone N_x; relative to the workload N_x | regimes mixed (R2-12) |
| "behaviour loss" (section 1) | Bound B / Bound A; Bound B / Bound A' | the term is used in section 1 and not defined in 4.3 |
| tau_F1(N) on SYNERGY+ | one pooled threshold; per review size | N has no grid there |
| "2 full 100K scans on different hosts" (E4) | one query on two hosts; two queries | one or two data points for the estimator check (R2-4) |
| claim status with several tests | all must reject; reported per test | C2 is "supported" only if a test the design expects to be null rejects |

## Design vs code vs results

Not applicable: nothing is implemented.

## Recomputed numbers

Script: `/private/tmp/claude-501/-Users-aysha-Desktop-ThinkFast-QueryFaster/2bb60617-7f84-49f3-b311-bbff9860d3d7/scratchpad/work/r2_check.py` (session scratch, not part of the project). Assumptions that are this reviewer's, not the design's, are marked "assumed".

| Quantity | Stated | Recomputed | From | Match |
|---|---|---|---|---|
| C_S0 at the six sizes | 7.1, 21, 71, 213, 710, 7,100 s | same | 710 tokens x N / 10K tokens/s | yes |
| 150-step run | 180 s lone, 22.5 s workload | same from the stated rates | | yes (rates: see next rows) |
| Self-stop in scan decisions, lone | 170 to 340 | 169 to 338 | 10 to 20 steps x 1.2 s / 0.071 s | yes |
| Self-stop in scan decisions, workload | 21 to 42 | 21 to 42 from 0.15 s; floor 46 to 92 (k = 5) and 92 to 183 (k = 10) in mode (a) | k x 650 uncached tokens per step | no (R2-2) |
| Workload step | 0.15 s | at least 0.33, 0.65, 1.30 s for k = 5, 10, 20 in mode (a); 0.13, 0.26, 0.51 s in mode (b) | prefill only, 10K tokens/s | no, except mode (b) at k = 5 |
| Lone to workload ratio | 8x | at most 1.8x (k = 10), 2.7x (k = 5) | 1.2 s = 0.65 prefill + 0.55 decode | no (R2-2) |
| K_eq at 150 steps, workload | about 320 | at least 750 (k = 5) to 1,440 (k = 10) | | no |
| Lone step with thinking on | "severalfold" | about 7 s; 10 to 20 steps = 1,000 to 2,100 scan decisions; 150 steps = 15,500 | assumed 800 reasoning tokens at 8 ms | consistent |
| Stub block | not stated | passes C_max at step 66 to 110 (CRUMB, k = 10), 18 to 27 (SYNERGY+, k = 20); 90K to 270K tokens at the 300-step cap | assumed 15 to 25 and 30 to 45 tokens per stub | - (R2-5) |
| Re-prefill from low-water compaction | harness share below 15% | about 4% of prefill at k = 10 while stubs fit | in-place replacement, prefix kept | yes |
| One step, 8 searches, k = 10 | not stated | 52K tokens of results | | - (R2-5) |
| Bias of S0's macro F1 at 100K | "estimated, labelled" | +0.01 to +0.065 (per-query estimate); -0.002 to -0.085 (pooled-tail plug-in) | simulation, real R distribution, tail false positives 1 to 30 per query | - (R2-4) |
| False positives per query implied by C1's prediction | not stated | 8 to 22 | recall 0.65 to 0.85, F1 0.3 to 0.6, R 8.2 | - |
| Events behind tau_F1(100K) | not stated | 1.4 x the true tail count per query: about 4 at three, 14 at ten; weight 33.3 each; pooled true positives about 227 | 47 queries x 3K base | - (R2-4) |
| Development cache | about 235K pairs | 235,303 | 47 x (3,000 + 2,000 + 6.45) | yes |
| 10K development base | not planned | +329K pairs; 0.7 GPU-h with reuse, 6.5 without | | - |
| E2 zero-shot | 18 to 30 h, 1.7 to 2.0M pairs | 1.75M pairs; 16.6 h with reuse, 34.5 without, 24.7 with the half-A fallback | assumed 3,000 agent-returned documents per query | yes |
| E4 | 7 h | 6.1 h | 2 x 100K + 10 x 10K + 10 x 1K scans | yes |
| E7 | 6 h | 5.9 h for zero-shot with no reuse, plus Kev | | yes |
| Must-run total | 96 to 128 h | 96 to 128; with should and stretch 114 to 146 | section 9 table | yes |
| S3 on CRUMB in E5 | inside 24 to 40 h | 3.8 h at 0.15 s and 50 steps; 9 to 17 h at the floor; 27 to 51 h at the cap | 18 workload runs | at risk (R2-2) |
| E6 | 7 h | 2 h thinking off, about 12 h thinking on (50 steps); 6 and 35 h at the cap | 120 lone runs | only if thinking is off |
| Lone runs kept in the minimum study | dropped | about 1.0 GPU-h for 20 queries at three sizes | 60 x 50 x 1.2 s | - (R2-1) |
| Power, paired difference 0.1, n = 100 | about 0.9 | 0.92 at SD 0.3 (0.70 at the smallest Benjamini-Hochberg level of 10); 0.60 at SD 0.45 | normal approximation | yes at SD 0.3 |
| C6 formula floor at Q = 64 | 9.9% | 9.9% | (650 + 64 x 60) / (64 x 710) | yes |
| KV budget | about 28K tokens per run | 2.81M tokens, 28.1K per run at 141 GB; 27.6K at 139 GB | 0.78 share minus 18 GB, 32.8 KB per token | yes |
| Embedding share | 0.12 "for the embedding model", 17 GB | 16.9 GB at 141 GB, 16.7 at 139 | | no (short by the design's own figure) |
| CRUMB SetOps | 423 and about 47 queries, R 1 to 20, mean 8.22 | 423 and 47; R 1 to 20; mean 8.22 with labels 1 and 2; share with R <= 2: 20% | released qrels | yes |
| CRUMB grades | not stated | evaluation: 2,469 label 2, 1,009 label 1, 5 label 0; label 2 only: mean 5.84, 24 queries empty | | - (R2-Q1) |
| Development against evaluation R | not stated | mean 6.45 against 8.23; R <= 2: 32% against 20% | | - (R2-4) |
| SYNERGY+ abstract labels | "unconfirmed": 54 reviews, 16,574 against 4,231 | 119 files carry the column; 54 reviews with an abstract-stage inclusion; 16,574 and 4,231 | repository `_ids.csv` files | yes |
| SYNERGY+ review sizes | not stated | median 2,442 records, 232 inclusions; about 835 and 80 after the filter | assumed uniform 34.2% abstract coverage | - (R2-6) |
| Share of reviews the agent exhausts | not stated | about 98% within 300 steps at k = 20 (74% before the filter) | 6,000 documents shown | - (R2-6) |
| SYNERGY+ evaluation units | "a few dozen" | about 11 if the official test split is used | 20% of 54 | depends (R2-Q3) |

## Could not verify

- **What qrel labels 1 and 2 mean for CRUMB SetOps:** the paper's HTML (first 100,000 characters read) states the 1.5 rule and the point values but not the stored grades; the data card view was truncated before the data-structure section.
- **Abstract coverage per SYNERGY+ review:** the repository files hold identifiers and labels, not abstracts; the 34.2% is the collection-wide figure from round 1.
- **Which reviews are in the official test split:** the README says the split file is created when the dataset is built; it is not in the repository tree that was read.
- **Whether SYNERGY+ ships a research question:** `datasets.toml` has `eligibility_criteria` only; the Dataverse `reviews.csv` was not opened.
- **Prefix reuse for an agent's growing transcript on Qwen3.5-9B under 0.33.0:** the prefix-caching page gives the block-boundary rule and the flags but does not address appended or edited prompts on hybrid models, nor eviction when memory is full. The agent's planning rates assume this reuse works; E1's "cache behaviour" item should name it and carry a branch, as P4 does for the judge.
- **Single-stream decode speed and reasoning length for Qwen3.5-9B:** the 8 ms per token and 800 tokens per step used for the thinking-on estimates are this reviewer's assumptions.
- **Stub line lengths:** estimated, not tokenised.
- **Whether the `qwen3_coder` parser returns several tool calls from one reply:** not checked; the model card does not mention parallel calls [S2].
- **Provenance of the scratchpad copies** of the SYNERGY repository and the CRUMB rows: they were downloaded earlier in this session by another agent and were read here, not re-downloaded; the SYNERGY copy is the unpinned master branch.

## Holds up

- Both round 1 blocking findings are resolved in substance. C3's statistic is now per query at the agent's own cost; C2 is a recall-at-equal-cost crossover with a named test and a complementary refutation; the cost cap is gone.
- Recall for S0, S1 and R0 at every N and every K needs only the gold pairs and their ranks, so C1's recall test, C2, C3 and C4 do not depend on the tail estimate or on K_max. Only precision and F1 do.
- The tail estimator is unbiased for the false-positive count as described. The agent-returned documents are rightly left out of it.
- The low-water compaction removes round 1's threefold re-prefill; the remaining problem is the size of what is kept, not the re-reading.
- The arithmetic of sections 6, 8 and 9 reproduces, apart from the workload step rate: C_S0, the lone equivalents, the cache sizes, E2's range and the go/no-go, E4, E7, the totals, the family of 10, the power figure, the C6 floor and the KV budget.
- The decision rule (one test, three outcomes, intervals never deciding), the seed rule, per-N thresholds, F1 as co-primary for C1, the three-way audit labels and the exclusion of "likely" pages from bases are improvements that should be kept.
- The data facts the design could not confirm in round 1 are confirmed: CRUMB's 47 validation queries, R range and template field; SYNERGY+'s abstract-level label, the 54 reviews and both inclusion counts.
- Model-card facts used by the agent decisions: thinking on by default, the sampling values for both modes, presence penalty 1.5, the tool-call flags, 262,144-token context [S2].
- Both refusals in section 11 are sound, with the conditions noted above.
- The stock agent (E9b) matches the published set-up it cites: k = 5 and the first 512 tokens [S10].

## Sources read

All read 2026-11-14.

1. [S1] SYNERGY dataset README - https://raw.githubusercontent.com/asreview/synergy-dataset/master/README.md - R2-6, R2-Q3, C4d (split by review, 80/20; `label_included` after full-text screening is the only documented label)
2. [S2] Qwen3.5-9B model card - https://huggingface.co/Qwen/Qwen3.5-9B - R2-5, R2-Q2, F2, F14
3. [S3] Qwen3.5-9B chat template - https://huggingface.co/Qwen/Qwen3.5-9B/raw/main/chat_template.jinja - R2-5, R2-Q2 (reasoning kept only after the last real user message; tool responses rendered as user turns but not counted as queries)
4. [S4] vLLM optimization and tuning (preemption) - https://docs.vllm.ai/en/latest/configuration/optimization/ - R2-5
5. [S5] vLLM structured decisions - https://docs.vllm.ai/en/latest/models/structured_decisions_models/ - R2-12, E2s, E10s
6. [S6] vLLM automatic prefix caching - https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/ - refusal F5(c), could-not-verify
7. [S7] Killingback and Zamani, CRUMB (HTML, first 100,000 characters) - https://arxiv.org/html/2509.07253v1 - R2-Q1
8. [S8] CRUMB data card - https://huggingface.co/datasets/jfkback/crumb - R2-Q1
9. [S9] Qwen3-Embedding-8B model card - https://huggingface.co/Qwen/Qwen3-Embedding-8B - H6, K1
10. [S10] BrowseComp-Plus - https://arxiv.org/html/2508.06600v1 - R2-2, R2-3, R2-10, K7 (Qwen3-32B 0.94 search calls; gpt-oss-20B 1.87, 13.64 and 23.87 calls and 17.4%, 41.3% and 49.3% recall at low, medium and high effort; k = 5, first 512 tokens)

Local files read (session scratchpad, downloaded earlier in this session; see "Could not verify" for provenance):

- SYNERGY repository copy, `datasets/*/*_ids.csv` headers and label columns, `datasets.toml`, `README.md` - R2-6, R2-Q3, C2d. Counts in `scratchpad/work/r2_syn_counts.txt`.
- CRUMB `set_operation_entity_retrieval` rows (423 evaluation, 47 validation) with `full_document_qrels` and `metadata` - R2-Q1, R2-4, C1d. Only qrel counts and metadata keys were read; no query was run through any model.

No web search was needed beyond the pages above; round 1's prior-art search was not repeated.

## Resolution of round 1 findings

| Finding | Status | Where addressed, and what remains |
|---|---|---|
| F1 (blocking) | resolved | C3, A2, I5, 4.2: K_eq at the agent's own cost; fraction-of-scan grid removed. New, smaller issues: stall window in persist-end cost (R2-8); regime (R2-1) |
| F2 (blocking) | resolved | C2, A3, F10, section 7: Delta(N), N_x, sizes 100 to 100K, cost cap removed, complementary refutation. Remaining: the 10K leg is low-risk; self-stop without `finish()` (R2-7); the 10 to 20 step assumption (R2-2) |
| F3 | partly resolved | (a) thinking in the grid, (b) stock agent must-run at 10K and 100K, (d) Kev at 10K: done. (c) refused: accepted as a limitation, sound as scoping. New: the selection criterion (R2-3); cut order (R2-14) |
| F4 | partly resolved | Per-N thresholds, F1 co-primary for C1, N-invariance stated: done. C3 still has no precision companion (S1's F1 is exact up to K_max and could be reported beside it). New: estimator bias and noise at 100K (R2-4) |
| F5 | resolved | Lazy cache, E1 and P4 first with a go/no-go, Kev at 10K, two-host subset, E4 and E7 resized, minimum study defined. (c) refused: sound. New: the minimum study overstates what it supports (R2-1); agent lines depend on R2-2 |
| F6 | resolved | C1 on the paired mean difference; reach descriptive; prediction consistent with the binomial |
| F7 | resolved | One rule, named test, intervals never decide, buckets descriptive, seed rule. Remaining: status of claims with several tests; C4's unit (R2-10) |
| F8 | partly resolved | Low-water compaction, C_max derivation at 100 runs, harness-induced term, Bound A', agent ratios without a claim: done. "Make C_max, k and L_cap consistent" is not: stubs, multi-call steps, reasoning (R2-5) |
| F9 | resolved | C6 is one claim on the agent's stack with a 50% threshold; Kev separate. Remaining: second clause (R2-12) |
| F10 | partly resolved | Grid and P9 per dataset, 300-step cap, C4 descriptive on SYNERGY+: done. k = 50 is excluded by the design's own rule, and the new caps mean the corpus is exhausted (R2-5, R2-6) |
| F11 | partly resolved | C4 at self-stop, "returned" and "read in full" defined, references added. The three categories were not adopted; at self-stop the split records the stop decision (R2-10) |
| F12 | resolved | Recall and F1, checked on difference templates, 256 dropped. Coupling to P4 refused: sound |
| F13 | resolved | Frame, three-way labels, per-stratum correction, "likely" pages excluded, trigger replaced, overlap printed by P1. New: weights for the scan-only stratum at 100K (R2-4) |
| F14 | resolved | Evidence lines corrected; [42], [55], [56] cited; novelty narrowed. ([54] is listed but not cited in the body.) |
| F15 | resolved | One break-even formula, E_d with its context length, memory subtraction shown. A different inconsistency in the planning rates was missed in round 1 (R2-2) |
| F16 | resolved | Hard base replaces the second random draw; BM25 tuned |
| Q1 | resolved | Treated as unconfirmed with a CLEF fallback and P1 as gate. This round confirms the label column, the 54 reviews and both counts from the repository files; the split is by review. New question on the evaluation set and query fields (R2-Q3) |
| Q2 | resolved | Step, regimes, C_S0, self-stop, persist end, agent cost, K_eq, returned and reach are defined; no budget figure. The 8-call step introduced R2-5; the regime definition leaves R2-11 |
| Q3 | open | Minimum viable study defined; the deadline is still needed from the user (R2-Q4) |

## Resolution (filled in on the next round)

| Finding | Status | Where addressed |
|---|---|---|
| R2-1 | | |
| R2-2 | | |
| R2-3 | | |
| R2-4 | | |
| R2-5 | | |
| R2-6 | | |
| R2-7 | | |
| R2-8 | | |
| R2-9 | | |
| R2-10 | | |
| R2-11 | | |
| R2-12 | | |
| R2-13 | | |
| R2-14 | | |
| R2-Q1 | | |
| R2-Q2 | | |
| R2-Q3 | | |
| R2-Q4 | | |
