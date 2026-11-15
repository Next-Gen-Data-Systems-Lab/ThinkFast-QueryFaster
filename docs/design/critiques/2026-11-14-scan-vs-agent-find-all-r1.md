# Critique: full scan, cascade and search agent for find-all queries (design v1)

- **Date:** 2026-11-14
- **Reviewed:** `docs/design/2026-11-14-scan-vs-agent-find-all.md`, version v1 (draft, awaiting critique). No code and no results exist; the "design vs code vs results" section is therefore empty.
- **Round:** 1
- **Not used as evidence:** the midterm report beyond its Introduction, Problem Statement and Background; any earlier experiment, result or code.

## Verdict

**Not sound as designed, but close.** The arm structure (S0, S1, S2, S3, S3r, R0), the same-weights controlled comparison, the recorded-but-not-obeyed stop rule and the development/evaluation discipline are good and should be kept. Two headline claims are not tested by the planned comparisons as worded: C3's "matched cost" compares the cascade with the agent at budgets the agent's caps do not let it reach (F1), and C2's crossover is half true by construction and half contradicted by the design's own planning rates (F2). Both are repaired on paper at no GPU cost. The next things to change are the agent's strength (F3), the threshold and precision treatment (F4) and the budget's dependence on an unverified engine feature (F5).

Counts: 2 blocking, 8 major, 6 minor, 3 questions.

Do first: (1) restate C2 and C3 and re-anchor the budget grid on the agent's own cost; (2) put thinking on/off into the agent grid and make the stock-agent and stronger-agent checks must-run; (3) run E1 and P4 before any cache job, and adopt a lazy decision cache.

## Claims under review

| # | Claim as worded | Supportable as worded? | Wording the evidence could support |
|---|---|---|---|
| C1 | S3 reaches recall >= 0.8 on a smaller share of queries than S0 by at least 20 points, "any budget up to the agent's caps" | Only if the true gap is about 40 points or more (F6); it is a recall claim, not a cost claim; no precision condition (F4) | "At N = 100K, S0 at its full cost has higher mean recall than S3 at its caps (paired difference, interval excluding 0), at precision reported beside it. Reach(0.8) is reported descriptively." Scope: Qwen3.5-9B, non-thinking and thinking reported separately (F3) |
| C2 | At 1K the scan weakly dominates the agent on a majority of queries; at 100K it does not, because the agent stops at a small fraction of C_S0 | No (F2). The 100K half cannot fail; the 1K half is false in the workload regime under the design's own rates | "The corpus size at which S0, read in random order and stopped at the agent's own cost, matches the agent's recall lies between N_a and N_b" with a grid that brackets it |
| C3 | S1 has higher recall than S3 "at matched cost", averaged over budgets of 1% to 100% of C_S0 | No (F1). At 100K in the workload regime none of the five budgets is reachable by the agent | "At the agent's own cost per query (self-stop and persist end), S1 judged to the depth that cost buys has higher recall than S3", plus the full curves |
| C4 | Most of the agent's shortfall is coverage, not selection | Only with a third category for runs the harness ended (F11) | "Of the gold documents S3 missed, x% were never returned although the run was still searching, y% were never returned because the run was ended by a rule, z% were returned and not marked" |
| C5 | Scan within 10x of its bound; agent behaviour loss larger than engine loss | Scan half: yes, given a measured parameter count. Agent half: not a risky claim (F8) | Report both ratios on the self-stop trajectory, against a retrieval-limited oracle, with harness-induced re-prefill as its own term |
| C6 | Sharing lowers per-query scan cost to within 2x of the formula, "which moves the corpus size at which S0 costs as much as the agent up by the inverse factor" | No (F9). The design predicts failure for the zero-shot judge and survives only through Kev, which is on another stack | One statement per judge; the crossover shift only for the judge that shares a stack with the agent |
| C7 | Engine model predicts held-out GPU-seconds within 25% (median) | Yes | As worded; also report the worst case, since per-query attribution in the workload regime depends on it |

Implied but not stated: that "N" in the crossover is a property of corpus size. With per-query corpora built as random base plus gold (C5d), N also changes the density of near-miss documents, and the scan's recall does not depend on N at all (F4).

## Findings

Most severe first.

### F1. C3's "matched cost" is not matched: most budget points lie outside what the agent can spend - Blocking

- **Concerns:** I5, F10, section 4.2 and C3, quoted: "b in {1%, 3%, 10%, 30%, 100%} of C_S0(N), fixed now; the summary statistic for matched-cost comparisons is recall averaged over the five"; "an arm that stopped earlier keeps its final recall"; "150 steps".
- **Problem:** The budget grid scales with N; the agent's caps do not. Under the design's own planning rates (10K prefill tokens/s, L_d 650, question 60, agent step 1.2 s alone and 8 times cheaper at 100 in flight), the most an S3 run can spend is 150 steps: 180 s lone, 22.5 s workload. C3 is stated for the workload regime.

  | N | C_S0 | Agent maximum, workload | Budgets the agent can reach | Agent maximum, lone | Budgets reachable |
  |---|---|---|---|---|---|
  | 1K | 71 s | 22.5 s (32%) | 1, 3, 10, 30% | 71 s (cost cap) | all; but 1% is 0.6 of one step |
  | 10K | 710 s | 22.5 s (3.2%) | 1, 3% | 180 s (25%) | 1, 3, 10% |
  | 100K | 7,100 s | 22.5 s (0.32%) | none | 180 s (2.5%) | 1% |

  At 100K in C3's own regime the agent's recall is one constant across all five budgets, while S1 is judged at the top 1K, 3K, 10K, 30K and 100K documents. At b = 100% S1 is S0 by definition. The statistic therefore measures "S1 with 3 to 300 times the agent's maximum spend against the agent's final recall", which is C1 again, not a matched-cost comparison. The region where the two arms actually compete (at or below 0.3% of C_S0, S1 judging a few hundred documents) is not in the grid. At 1K lone the opposite distortion appears: the 1% budget is less than one agent step, so the agent scores zero there by construction.
- **Evidence:** recomputation from sections 9 and 4.2 (table above; script output in "Recomputed numbers"). The structure does not depend on the rates being right: the cap is a constant and C_S0 grows with N, so the reachable share falls as 1/N. With a scan five times faster than planned the agent still reaches only the 1% point at 100K.
- **Threatens:** C3 on CRUMB at 10K and 100K (2 of its 4 primary tests) and the "cascade makes the agent unnecessary" reading. Direction: favours S1.
- **Author's likely reply, and why it does not settle it:** "An agent that stops keeps its recall; that is its true anytime curve, and P9 checks the caps." The curve is fine as a figure. The problem is the pre-registered scalar: it is dominated by budgets only one arm uses, and it is silent on the budget range where the question is open. P9 tests caps on development queries at 10K only.
- **Resolve by:** keep the curves, change the statistic. (a) Primary: per query, compare S3 with S1 judged to the depth S3's own measured cost buys (K_eq = agent cost / scan seconds per document, minus the retrieval call), at the self-stop point and at the persist end. (b) Descriptive: recall at budgets expressed in absolute GPU-seconds on a log grid from one agent step to C_S0, with the agent's reachable range shaded. (c) Drop the b = 100% point from any S1-versus-agent average. No extra GPU time.

### F2. C2 cannot be refuted at 100K and contradicts the planning rates at 1K - Blocking

- **Concerns:** C2, F10, A3, section 7, quoted: "at 100K it does not, because the agent stops at a small fraction of C_S0"; refutation "at 100K the agent's cost is not below C_S0"; cap "cumulative cost equal to C_S0(N)"; prediction "Lone regime: agent self-stop cost equals C_S0 at N between 1K and 5K. Workload regime: between 200 and 2K".
- **Problem:**
  1. *The 100K half is true by construction.* F10 ends every run at cost C_S0(N), and 150 steps cost 2.5% (lone) or 0.3% (workload) of C_S0(100K). "The agent's cost is not below C_S0" cannot be observed.
  2. *The 1K half cannot hold in the workload regime at the planning rates.* "Weakly dominates" requires the scan to cost no more than the agent. The agent's maximum at 1K is 22.5 s against C_S0 = 71 s, so at those rates the scan weakly dominates on no query. C2 names "lone and workload regimes".
  3. *In the lone regime it holds only when the cost cap fires.* The agent's cost is at most C_S0; "no more GPU-seconds" needs a run of about 59 steps without a 10-step stall. With R of about 8 and a 1K corpus that is random pages plus gold, the agent will probably find what it finds in a few searches and stall near step 15.
  4. *Section 7's predictions do not follow from section 9's rates.* Equal cost at N between 1K and 5K (lone) needs a self-stop at 59 to 296 steps; 200 to 2K (workload) needs 95 to 950 steps, most of it past the 150-step cap. A self-stop at 10 to 20 steps equals a scan of 170 to 340 documents lone and 21 to 42 workload. A3's own derivation uses "an agent run of about 100 s", which is about 83 steps, a persist run, while section 7 states the prediction for self-stop. In the workload regime even a full 150-step run equals a scan of about 320 documents. So for self-stop in both regimes, and for any trajectory in the workload regime, the grid {1K, 10K, 100K} sits entirely above the cost crossover it is meant to locate.
  5. *The refutation is not the complement of the claim.* "Agent has lower cost and equal or lower recall on a majority" falsifies "scan weakly dominates on a majority" but does not meet the stated refutation.
  6. *A cost-only crossover* is what section 7 predicts; the project's own inference-engine skill says "a crossover on cost alone is misleading" and asks for one at fixed recall or as recall at equal cost.
- **Evidence:** recomputation (below). Published agents issue few searches when left to stop: Qwen3-32B made 0.94 search calls per query and gpt-oss-20B 1.9 at low reasoning effort on BrowseComp-Plus [S9]; Total Recall QA reports the number of sub-queries roughly constant whatever the answer-set size [S8].
- **Threatens:** C2 entirely, and with it the project's stated objective of validating crossover conditions.
- **Author's likely reply, and why it does not settle it:** "The rates are placeholders until E1." Points 1, 5 and 6 do not depend on rates. Points 2 to 4 weaken only if the scan turns out several times faster than planned while the agent step does not: at the ideal-engine prefill rate (seven times the planning rate) a 10 to 20 step self-stop equals a scan of about 1.2K to 2.4K documents lone, but still only 150 to 300 in the workload regime. The design should not carry predictions that hold under one of its rate assumptions and fail under the other.
- **Resolve by:** (a) Define the crossover as recall at equal cost: N_x is where S0 in random order, stopped at the agent's cost, has the same expected recall as the agent; report it for self-stop and persist, per regime. (b) Add N in {100, 300} (nested bases; 30K extra pairs, well under one GPU-hour for all arms) so the grid brackets the prediction, and rewrite section 7's prediction from the planning rates. (c) Remove the cost cap from the claim's logic: keep it as a safety limit, but state the claim on self-stop cost, which the harness does not bound. (d) Give a refutation that is the logical complement, and name the test (exact binomial on the per-query sign; with 20 lone queries a majority needs 15 of 20).

### F3. The agent arm is weaker than a proponent would accept, and its checks are the first things cut - Major

- **Concerns:** F15, F1, K7, K8, G6, section 9 cut order, quoted: "Off in the main runs (`enable_thinking: false`); on as variant E9a"; "Thinking tokens are decode cost"; "the first thing an agent proponent would change is the model size, hence E10a"; "Cut order if time runs short ...: E10, then E9".
- **Problem:**
  1. *Thinking is the model's default and the largest known lever for search agents, and it is off.* The Qwen3.5-9B card says thinking is on by default [S5]. On BrowseComp-Plus, gpt-oss-20B with the same retriever the design uses went from 17.4% evidence recall and 1.9 search calls at low reasoning effort to 49.3% and 23.9 calls at high [S9]. The cost reason does not apply here: at 100K the agent's whole spend is at most 0.3 to 2.5% of the scan's (F1), so reasoning tokens are affordable many times over. The scan's judge is prefill-only by nature; turning thinking off for the agent is not parity, it removes the agent's main advantage.
  2. *A general 9B model is not what search-agent builders run at this size.* The BrowseComp-Plus results table lists search-trained open models at 8B to 30B with 51 to 76% recall on Qwen3-Embedding-8B (SearchAgent-Zero 8B: 50.9%; Tongyi-DeepResearch-30B-A3B: 60.5 to 62.3%; OpenResearcher 30B: 75.8%), against 7.8% for general Qwen3-32B with 0.94 search calls [S9][S10]. (The table's column is headed "Recall (%)"; that it is evidence recall is inferred from the paper.) The design's evidence line "8B to 30B agents reach 50 to 62% evidence recall" is true only of those specialised or high-reasoning entries.
  3. *The checks are optional.* E9a (thinking) and E9b (stock agent) are "should", at 10K only, and E10a is a stretch item with a general 27B model; all three go first when time is short, while C1 is claimed at 100K. The Kev cache at 100K (20 GPU-hours, uncontrolled arm) outranks them.
- **Evidence:** [S5], [S9], [S10]; section 9 arithmetic: a full S3 pass at one N is at most 100 queries x 150 steps x 0.15 s = 0.6 GPU-hours per seed.
- **Threatens:** C1, C3, C4. Size unknown, but the cited source shows a threefold recall change from reasoning effort alone at a similar model size.
- **Author's likely reply, and why it does not settle it:** "Claims are scoped to the 9B class, thinking off, and the nudge already forces more searches." The nudge fixes the number of searches, not their quality; and a scope that excludes the model's default mode is one a reader will not accept as "the agent".
- **Resolve by:** (a) add thinking {off, on} to the P7 grid and let the fixed criterion choose (doubles a small pilot; raise F12's reply cap for thinking); if the budget allows only one main configuration, run the chosen one and report the other at 100K with one seed. (b) Promote E9b to must and run it at 100K as well as 10K (under 1 GPU-hour each). (c) Make the stronger-agent check a search-trained open model from the same size class, labelled as uncontrolled, in place of or beside a larger general model. (d) Pay for it by keeping Kev at 10K only by default.

### F4. The threshold is tuned at one prevalence and used at three, and no claim constrains precision - Major

- **Concerns:** E5s, C5d, I1, C1, C3, quoted: "tau_F1 (maximises pooled development F1)"; development data "each on its own 10K per-query corpus"; "Prevalence is then exactly R / N"; "Recall against gold, always shown with precision".
- **Problem:**
  1. With per-query corpora (base plus that query's gold) and one pooled threshold, **S0's recall is identical at 1K, 10K and 100K**: it depends only on the judge's scores for the 820 or so gold pairs. Every effect of N on the scan's quality is in precision.
  2. tau_F1 is chosen at 10K, where a query has about 8 positives among 10,000. At 100K the same threshold meets ten times the negatives; at 1K a tenth. For a true-positive rate of 0.75 and R = 8.2, a false-positive rate of 5 in 10,000 gives precision 0.92 at 1K, 0.55 at 10K and 0.11 at 100K. The headline operating point is F1-optimal at none of the evaluation sizes except 10K.
  3. C1 to C3 are refuted or supported on recall alone. A scan returning 60 documents to deliver 6 matches "reaches" 0.8 as fully as an agent returning 7. Lens 1 asks what stops recall from rewarding returning everything; here nothing in the claims does.
- **Evidence:** recomputation (below); construction in C5d and section 5.
- **Threatens:** C1 and C3 at 100K (interpretation), every precision and F1 number off 10K.
- **Author's likely reply, and why it does not settle it:** "Precision is always shown and tau_R is a second point." Shown is not tested, and both thresholds come from the same single prevalence.
- **Resolve by:** (a) compute tau_F1(N) offline from the development cache by weighting base negatives by N / 10K (bases are nested random samples, so this is unbiased and free). (b) State C1 and C3 with a precision condition: either compare F1 as well, or compare recall at matched precision using S3r (agent's candidates, judge's selection) and the scan at the threshold that matches the agent's precision. (c) Say in the design that S0 recall is N-invariant by construction, so nobody reads the three identical numbers as a finding.

### F5. The budget rests on an unverified engine feature, and most of the largest line buys nothing a claim uses - Major

- **Concerns:** E2, D2, H6, P4, B5, section 9, quoted: "25 to 50 zero-shot (depends on P4)"; "If P4 shows the 100K decision cache would exceed 40 GPU-hours, the 100K level uses half A only"; "prefix caching ... hits only on block boundaries (528 tokens on the 4B model) [19][21]"; "Total: about 100 to 125 GPU-hours for must".
- **Problem:**
  1. E2 is 50 to 75 of the 99 to 124 must-run hours. The 25 to 50 figure assumes the document prefix is reused across the 100 questions. At the planning rate the 100K zero-shot cache costs 18 hours with exact reuse, 51 with a 528-token block, **197 with no reuse**; D2's fallback halves the last to 99, which is still the whole allocation.
  2. The evidence for the block behaviour is issue #40696: vLLM 0.19.1, the 4B model, closed "not planned" by a stale bot [S13]. The maintainer's follow-up RFC #45702 was closed as completed in September 2026 [S14]; 0.31 to 0.33 renamed and added flags (`--prefix-match-unit`, `--enable-mamba-shared-prefix-checkpoint`, GDN prefill checkpoints) [S11]; the current documentation still says a hit on a hybrid model "can resume only at a block boundary" and that the shared-prefix checkpoint is off by default and tied to speculative decoding [S12]. So neither "528" nor "works" is established for the 9B on 0.33.0.
  3. P2 and P4 interact and the design treats them as independent. The cap rule picks the *smallest* L_cap; if it picks 256 or 512 and the block is near 528 tokens, no document completes a block and reuse is zero (the issue's own table: 479-token prompt, about 0% hits [S13]). The same choice decides C6 on vLLM.
  4. Other lines are low at the design's own rates: E4 is 10.3 hours, not 8; E7 is 8.6 hours with exact reuse and about 20 with block reuse, not 4.
  5. There is no contingency: must + should + stretch is 123 to 148 hours against "roughly 100-150", with every timing on two hosts, on a shared pool (34 open-capacity H200s [S16]), no code yet, and no deadline in the document.
  6. Recall of S0, S1 and R0 at every N and every K needs only the judge's scores on gold documents plus each gold document's rank. The 10 million base pairs at 100K serve precision, the S1s stopping rules, CAL and S2's verdicts, none of which needs all of them.
- **Evidence:** recomputation (below); [S11] to [S14], [S16].
- **Threatens:** completion of the study rather than a claim; indirectly C1 to C4 through D2's rule (halving queries halves power, F6).
- **Author's likely reply, and why it does not settle it:** "P4 exists to measure this." It does, but the only pre-declared consequence is halving the queries, which does not close the gap in the bad case and costs power in the good one.
- **Resolve by:** (a) run E1 and P4 first and make the result a written go/no-go with three branches (exact reuse, block reuse, none). (b) Make the cache lazy: judge gold pairs; the nested 10K base in full; at 100K only the top K_max of the hybrid ranking per query (K_max about 3K to 10K), documents any agent run returned, and documents CAL asks for. Estimate S0's false-positive count at 100K as ten times the 10K count and label it estimated. That cuts roughly 10M pairs to 1.5M to 2.5M and keeps 100 queries at 100K. (c) Choose L_cap and the cache block together in P4 (cap not below one block plus the instruction, or pad the document to a block boundary). (d) Keep Kev at 10K by default. (e) Time on two hosts for a stated subset, not every configuration. (f) Get the deadline and write the minimal subset now.

### F6. C1's test will often "refute" a true claim, and its own prediction does not add up - Major

- **Concerns:** C1, D2, section 7, quoted: "95% interval of (reach of S0 minus reach of S3) includes values below 0.20"; "S0 at tau_F1 recall 0.65 to 0.85, reach(0.8) 40 to 60%"; "100 ... (50 at 100K if D2's rule fires)".
- **Problem:** C1 must clear a 20-point margin on a difference of paired proportions. With 100 queries the half-width is about 11 points, so the probability that the lower bound exceeds 0.20 is 0.15, 0.43, 0.75 and 0.93 for true gaps of 25, 30, 35 and 40 points; with 50 queries it is 0.10, 0.25, 0.46 and 0.68. The predicted gap spans 25 to 60 points. Separately, a per-document hit rate of 0.65 gives reach(0.8) of about 0.17 at R = 8, 0.75 gives 0.37 and 0.85 gives 0.66; the lower half of the predicted recall range is incompatible with the predicted reach, and at that end the scan would fail C1 while beating the agent by 0.3 in mean recall. The labels put a ceiling on per-document hit rate: QUEST reports about 30% of entities with only partial evidence, Fleiss' kappa 0.43 in the relevance pilot, and 8.9% of sampled gold documents among false negatives judged not relevant by its authors [S1]. Reach at R of 1 to 4 means perfect recall. The margin of 20 points is given no justification.
- **Evidence:** recomputation (below); [S1] sections 3.3.3, 3.4 and 5.
- **Threatens:** C1: a likely false "refuted", or a claim that passes only because S3 is very weak.
- **Author's likely reply, and why it does not settle it:** "A demanding margin is conservative." Conservative against the authors' own hypothesis is still a mis-sized test; and the 50-query fallback makes it a coin flip.
- **Resolve by:** make the paired difference in mean recall the primary statistic for C1 (continuous, far more power), keep reach(0.8, 0.9, 0.95) as a reported secondary with no margin, or keep the margin and justify it with this power table. Do not let the 100K level fall to 50 queries (F5 removes the need).

### F7. The decision rules disagree with the stated statistics and put different burdens on different claims - Major

- **Concerns:** section 1 refutation column, J4, J5, section 6, quoted: "p-values from a paired permutation test"; "the bootstrap is used for intervals only"; "A claim is reported as holding only if it holds per dataset and per R bucket"; "Agent results are averaged over 3 seeds within a unit first".
- **Problem:**
  1. Every refutation rule is written on an unadjusted 95% bootstrap interval, so the bootstrap is the test, which is what J4 says it avoids; J5 then applies Benjamini-Hochberg to p-values the rules never use. Two decision procedures can disagree.
  2. The burden differs by claim: C1 must be demonstrated (interval must clear the margin); C3 and C4 stand unless the opposite is significant, so an underpowered null leaves them "not refuted"; C2 has no interval at all.
  3. The permutation test is not defined for the claims' forms: a margin on a difference of proportions (C1), a majority of per-query dominance outcomes (C2).
  4. "Holds per R bucket" is undefined (direction, or significance with about 33 queries per bucket, 17 at half size).
  5. Reach with seeds is undefined: mean recall over seeds then threshold, or share of seeds that reach.
- **Evidence:** the design's own text; Urbano et al. recommend the t-test first and permutation for other statistics, and report the bootstrap-shift test as biased toward small p-values, worst at small samples [S17]; Otero et al. recommend Benjamini-Hochberg with paired tests and note almost no power with few topics [S18].
- **Threatens:** how every primary result is reported.
- **Author's likely reply, and why it does not settle it:** "Refutation conditions are deliberately informal." They are the pre-registration; if they are informal the predictions bind nothing.
- **Resolve by:** one rule for all claims: supported if the adjusted test rejects in the claimed direction, refuted if it rejects in the opposite direction, otherwise "not shown". Name the test per claim (paired permutation or t on mean differences; exact binomial for majority claims; McNemar or permutation on discordant pairs for reach). Make per-bucket results descriptive. Fix the seed rule.

### F8. The compaction rule taxes the agent about threefold in steady state, and C5's agent half is close to true by construction - Major

- **Concerns:** F11, F6, C5, section 4.3, quoted: "when the prompt exceeds C_max = 24,000 tokens, tool results older than the last 3 steps are replaced by one line each"; "dropping rejected snippets every step ... would invalidate the prefix cache every step"; "Bound B ... logged uncached prefill tokens"; oracle "reads exactly rho R documents, k per step".
- **Problem:**
  1. At k = 10 and 650 tokens a step adds about 6.5K tokens. The prompt passes 24K at step 4; compaction leaves three steps (about 21K); the next step passes 24K again. From then on **every step compacts**, each time rewriting the prompt at the position of the oldest kept step, so about 19.7K tokens are prefilled per step instead of 6.5K: three times. This is the every-step cache invalidation the design rejected. At k = 5 the overhead is about 1.75 times; at k = 20, or with L_cap of 1024 or 2048, the last three steps alone are 31K to 123K tokens and the rule cannot get under its own threshold. P7 therefore compares k values under different hidden cost penalties.
  2. C_max is derived from 100 concurrent runs; with three seeds in flight together it would be 300 runs and about 9.4K tokens each (Q2).
  3. Those re-prefilled tokens are "uncached prefill", so Bound B counts them as the agent's *behaviour*. Together with the oracle of Bound A (one step for R of about 8) and the persist rule (at least ten stall steps and a nudge added by the harness), behaviour loss of ten or more is guaranteed before the model does anything, against a predicted engine loss of 2 to 6. "Behaviour loss is larger than engine loss" is not a risky prediction.
- **Evidence:** recomputation (below).
- **Threatens:** agent cost in every regime (so C2, C3 budgets) by up to about twofold on a step that is half prefill; C5's agent half.
- **Author's likely reply, and why it does not settle it:** "The compaction re-prefill is counted, so nothing is hidden." It is counted against the agent, although it is a property of a harness rule the authors chose.
- **Resolve by:** (a) compact to a low-water mark: when C_max is passed, replace *all* earlier tool results by their one-line form (re-prefill of a few thousand tokens, then several undisturbed steps); marks are final and results are unseen-only, so old text has little further use; let P7 confirm. (b) Make C_max, k and L_cap mutually consistent and state the concurrency it assumes. (c) Report behaviour loss on the self-stop trajectory and on persist separately; replace or complement the oracle with a retrieval-limited one (documents the hybrid ranking must be read to, to reach rho); book harness-induced re-prefill as its own term.

### F9. C6 is worded so that its predicted failure on the controlled stack does not count - Major

- **Concerns:** C6 and section 7, quoted: regime "Kev-9B and zero-shot judges separately"; refutation "above 2x the formula for both judges"; prediction "Kev at Q = 64: per-query cost 8 to 15% of Q = 1. Zero-shot on vLLM: 25 to 40%".
- **Problem:** With L_d 650 and L_q 60 the formula gives 9.9% at Q = 64, so the 2x limit is 19.8%. The design predicts 25 to 40% for the zero-shot judge, that is, it predicts C6 false on the stack the agent runs on, and the refutation rule requires *both* judges to fail. C6 would then be carried by Kev (other checkpoint, other server, its own 16,384-token forward budget [S6]) while its second clause speaks of the corpus size at which S0 costs as much as *the agent*, which is the cross-stack placement section 2 forbids. The lower end of Kev's prediction (8%) is below the formula's own floor.
- **Evidence:** recomputation (below); [S6].
- **Threatens:** C6 and the "three measurable things" argument in section 1.
- **Author's likely reply, and why it does not settle it:** "Kev shows what is possible." Then say so as a separate, labelled statement.
- **Resolve by:** one claim per judge; for zero-shot on vLLM predict the measured ratio and report its distance from the formula as engine loss; state the crossover shift only for the same-stack judge.

### F10. On SYNERGY+ the agent is configured and capped for a different regime - Major

- **Concerns:** A4, F6, F10, P7, P9, section 5, C3, C4, quoted: "Selection criterion, fixed now: budget-averaged recall (I5) on development queries at 10K"; "R up to hundreds"; "150 steps"; "k from {5, 10, 20}".
- **Problem:** The agent's configuration and the cap check (P9) use CRUMB development queries only (R of 1 to 20). They are then applied to reviews with R in the hundreds. An S3 run can be shown at most 150 x k = 750 to 3,000 documents; with R = 300 and a ranking precision of 10 to 30% over the documents it pages through, reaching 0.8 recall needs 800 to 2,400 documents, at or past the cap for k of 5 or 10. Each mark call must also decode the ids. C3 and C4 on SYNERGY+ are 2 of the 9 primary tests and would then describe the cap. In addition, natural review sizes after the abstract filter are unknown until P1; small reviews are in the regime the project's dataset criteria call trivially scannable.
- **Evidence:** the design's text; arithmetic above. The precision range is this reviewer's assumption, which is why the size of the effect is not bounded here.
- **Threatens:** C3 and C4 on SYNERGY+.
- **Author's likely reply, and why it does not settle it:** "P9 raises caps if they bind." P9 is defined on CRUMB development runs at 10K.
- **Resolve by:** run P7 and P9 on the SYNERGY+ development reviews as well and allow a separate configuration per dataset (larger k or a paging tool; caps scaled to R or N), or restrict the SYNERGY+ claims to S0, S1 and CAL and report agents there descriptively.

### F11. C4 books harness-ended runs as coverage loss - Minor

- **Concerns:** section 6 decomposition and F10 stall rule, quoted: "10 consecutive steps with no new mark (stall)"; "Coverage loss = 1 - coverage".
- **Problem:** A run that fails to mark returned gold documents stalls sooner, so gold documents it would have reached are never returned and are counted as coverage loss although selection caused it. Under evidence mode (b) "returned" (snippet shown) and "read" differ and the definition does not say which counts.
- **Evidence:** the design's definitions.
- **Threatens:** the causal reading of C4.
- **Resolve by:** three categories (never returned while the run was live; never returned because a rule ended the run; returned and not marked), plus R0's coverage at the same number of documents seen as the reference. Offline.

### F12. The text-cap rule looks at recall only - Minor

- **Concerns:** B5 and P2, quoted: "smallest of {256, 512, 1024, 2048} whose development recall for the judge is within 2 points of the 4096 value".
- **Problem:** Two of QUEST's seven templates are differences (A minus B; A and B minus C) [S1]. Cutting a document can remove the evidence for the excluded property, which raises recall and lowers precision; a recall-only rule cannot see that harm and will prefer the shorter cap, which is also the cheaper one for the scan. Two points is about one standard error on roughly 390 positives.
- **Evidence:** [S1] Table 1; QUEST itself found evidence within the truncated context for 93 to 96% of documents that had sufficient evidence, so a short cap is plausible, but that figure is about positives.
- **Resolve by:** require recall and false-positive rate (or F1) both within tolerance, reported per template; and couple the choice to P4 (F5).

### F13. The label audit is too small for its own decision rule and its frame is not specified - Minor

- **Concerns:** B3 and section 6, quoted: "100 from each of scan-only, agent-only and both"; "differs between the scan-only and agent-only strata by more than 20 points".
- **Problem:** Strata of 100 give about +/- 9 points each and +/- 13 on the difference that triggers the 20-point rule. The sampling frame is not stated (which N, threshold, seeds), and at 100K scan-only disputed positives will be mostly random-page false positives unlike those at 1K. CRUMB counts an entity relevant only if the mean rater score exceeds 1.5 (1 = likely, 2 = definitely) [S2], so pages that raters scored "likely relevant" are non-gold and can enter a base as negatives.
- **Evidence:** recomputation; [S2]; the QUEST-LOFT audit sorted answers into MATCH, DEBATABLE and NO_MATCH, excluded DEBATABLE from both gold and predictions, and found "a third or more" of apparent errors were gold problems [S3].
- **Resolve by:** state the frame; adopt the three-way label and score with debatable items removed from both sides; exclude from every base the documents that were in a sampled query's original QUEST answer set but failed CRUMB's threshold; check whether the 100 re-rated QUEST-LOFT questions overlap CRUMB's film and book queries and prefer those.

### F14. Several evidence lines do not say what they are cited for, and relevant prior work is listed but unused or missing - Minor

- **Concerns:** A1, D2, F1, E2s, H6, source list.
- **Problem and evidence:**
  - D2: "With 50 topics only large effects are detectable [48]". The paper does not make that statement; it reports power curves for 25, 50 and 100 topics and recommends the t-test first [S17].
  - F1: "8B to 30B agents reach 50 to 62% evidence recall" holds for search-trained or high-reasoning entries only (F3) [S9][S10].
  - E2s: "`/v1/decisions` ... with `label_mass` logged". The documentation describes `label_mass` only under `/v1/systemone` diagnostics; `/v1/decisions` is described as an MVP and was added in 0.33.0, released 2 November [S11][S15]. The documentation cited is "latest", not the 0.33.0 tag.
  - H6: the 528-token figure is from 0.19.1 on the 4B model (F5) [S13].
  - A1: "no opened paper makes this comparison", yet eight listed sources are never cited in the body ([5], [25], [32], [33], [34], [42], [45], [51]). [42] compares a Jev full scan with hybrid-plus-Jev selection and reports the cascade ahead on evidence coverage (94.1% against 88.7%) at a fraction of the latency [S19]; that bears directly on S0 against S1. Not in the list at all: Russo and Kraska compare a code agent with LLM semantic filters on a find-all email filter (250 emails; recall 46% against 97%, at $0.08 against $0.87 to $3.76) [S20]; DeepSearchQA scores exhaustive answer lists with set precision, recall and F1 and names premature stopping and over-wide answers as the failure modes [S21].
- **Threatens:** credibility of the decision table; the novelty sentence.
- **Resolve by:** correct the lines; cite [42], [S20] and [S21] in A1 and narrow the novelty statement to "same weights, GPU-seconds, 100 to 100K documents"; prefer `/v1/systemone` with a `noul` question if `label_mass` is wanted, or confirm in P3.

### F15. Small inconsistencies in the cost model - Minor

- **Concerns:** section 1 and section 4.3.
- **Problem:** (a) Section 1 gives N*_A with "D E_d(B)", section 4.3 with "D (1 + E_d(B))"; the exact form from the stated costs is [T_sys + L_q + rho R L_d + D (1 + E_d)] / (L_d + L_q). Numerically all three give about 28 (lone) and 8 (workload) for R = 8.2, so nothing changes, but the document should carry one formula. (b) "E_d ... falling to about 1 once B exceeds B*" drops the S(B) term the formula contains: with 24K-token contexts the state read is about 0.79 GB per sequence and E_d levels off near 12, not 1; near 5 for the oracle's short contexts at B = 100. (c) "about 92 GB usable" is not derived (it appears to assume the embedding model's weights on the same card).
- **Evidence:** recomputation (below).
- **Resolve by:** one formula; quote E_d with the context length it assumes; show the memory subtraction.

### F16. A second random base and default BM25 are weak uses of budget - Minor

- **Concerns:** C6d, C5d, K2, quoted: "a second seeded base at 10K for offline arms only, to show sensitivity to the draw"; "BM25 with default parameters".
- **Problem:** Two random 10K draws from 325K pages are exchangeable; the sensitivity shown will be near zero and says nothing about the real threat, which is that random bases contain almost no near-miss documents at small N. Pi-Serini reports that default BM25 parameters sit "in a low-performing region" of its grid and that tuned BM25 matched a dense retriever for agents [S22]; the results table shows the same model moving from 32% to 65% recall with tuned BM25 [S10]. Those corpora have much longer documents than QUEST, so the effect here may be smaller.
- **Resolve by:** make the second 10K base a hard one (nearest neighbours of each query's gold documents, shared across queries) for offline arms and one agent seed; tune k1 and b on development queries in P6 (CPU only).

### Q1. Which SYNERGY+ fields, files and release does C2d rely on? - Question

- **Concerns:** C2d, D1, quoted: "release `synergy_plus_v3.0`, the 54 reviews that carry `label_abstract_included`"; "`review_metadata.csv`"; "16,574 abstract-stage against 4,231 full-text includes".
- **Problem:** The three primary pages opened do not show these. The repository README documents only `label_included`, "after full text screening", for 114 reviews and 168,948 open-access records [S23]. The DataverseNL record is version 3.1 (2026-08-17) with `reviews.csv`, `codebook.pdf` and per-review `labels.csv`, for 119 reviews and 494,203 records [S24]. The Zenodo preprint record gives 119 reviews, 494,201 records and abstracts for 168,969 [S25]. The 34.2% abstract share reproduces; the abstract-level label, the 54, the two include counts and the file name do not. An official stratified 80/20 train/test split ships with the package [S23] and the design draws its own.
- **Resolve by:** P1 (laptop only) must print the label columns, the count of reviews carrying an abstract-level label, and the release tag; pin the DataverseNL version; take development reviews from the official training split or say why not.

### Q2. What exactly are the workload regime, a step, and reach over seeds? - Question

- **Concerns:** terms list, F17, F10, J1.
- **Problem:** (a) Are the three seeds of a query in flight together (300 runs) or separately (100)? This sets C_max (F8) and the "8 times cheaper" rate. (b) What is C_S0 in the workload regime? E4 times only single-query scans; with document-first prompts and prefix caching, 100 simultaneous scans would share document passes unless prevented. (c) How is the cost cap enforced online when workload cost is attributed after the run? (d) May one model call carry several tool calls (a search and a mark)? If not, 150 steps is at most about 75 searches. (e) Is the agent told its budget? (f) Reach: threshold the seed mean, or average the thresholded seeds?
- **Resolve by:** one definition each, in the terms list.

### Q3. What is the deadline, and what is the smallest set of runs that still supports C1 and C3? - Question

- **Concerns:** section 9, quoted: "Calendar: **not decided: needs the course deadline from the user.**"
- **Problem:** Feasibility cannot be judged without it. With no code written and a shared pool, a plan with zero slack (F5) needs a pre-agreed minimal subset. Suggested: gold-pair and lazy caches, S0/S1/R0 offline, S3 with three seeds at 10K and 100K, E9b, the thinking variant, E8.
- **Resolve by:** the user supplies the date; the design adds a "minimum viable study" tier above "must".

## Every decision

Verdicts: sound / weak / unjustified / biased -> arm / ambiguous / inconsistent.

| ID | Decision or value | As designed | Verdict | Reason (source or finding) |
|---|---|---|---|---|
| A1 | Claims | C1 to C7 | inconsistent | C2 and C3 not testable as worded (F1, F2); C5, C6 (F8, F9); novelty line (F14) |
| A2 | Meaning of "beats" | whole curve; summaries at budgets | sound | right idea; the chosen summary undoes it (F1) |
| A3 | Corpus sizes | 1K, 10K, 100K | weak | does not bracket the crossover the planning rates imply; add 100 and 300 (F2) |
| A4 | Answer-set sizes | sparse and dense | weak | agent not configured for the dense set (F10) |
| A5 | One query or workload | both | sound | |
| A6 | Static corpus | static, index charged cold | sound | stated limitation |
| A7 | GPUs | one H200 | sound | scope stated |
| A8 | Latency or throughput | both regimes | ambiguous | workload regime undefined for the scan and for seeds (Q2) |
| B1 | "Matches" | dataset gold | weak | CRUMB gold is mean rater score > 1.5; QUEST pilot kappa 0.43 [S1][S2]; SYNERGY+ label unconfirmed (Q1) |
| B2 | Completeness | accept verified-but-incomplete | weak | honest and audited, but departs from the project's first dataset criterion; needs F4's precision treatment |
| B3 | Label audit | 400 documents, must | weak | strata too small for its rule; frame unstated (F13) |
| B4 | Retrieval unit | whole document | sound | |
| B5 | Text cap | smallest cap within 2 recall points | biased -> scan | recall-only rule that also minimises scan cost (F12); interacts with cache block (F5) |
| B6 | Cleaning | as shipped, leakage check | sound | QUEST omits category labels [S1] |
| B7 | Evidence beyond the cut | counted as miss | sound | about 30% partial evidence verified [S1] |
| C1d | Sparse collection | CRUMB SetOps full documents | sound | 423 queries, 325,505 documents, 8.22 relevant, > 1.5 rule verified [S2]; range 1 to 20 and the 47 not seen |
| C2d | Dense collection | SYNERGY+ abstract-level reviews | ambiguous | fields, file and release not confirmed (Q1) |
| C3d | Number of collections | two | sound | |
| C4d | Roles | own dev/eval split | weak | official SYNERGY+ split ignored (Q1) |
| C5d | Corpus construction | random base plus query's gold | weak | makes S0 recall N-invariant and N a proxy for distractor density (F4, F16) |
| C6d | Base samples | one, plus a second random 10K | weak | second random draw is uninformative (F16) |
| C7d | SYNERGY+ inclusion rule | >= 5 positives, >= 200 records | sound | fixed in advance |
| C8d | Training exposure | measured by closed-book probe | sound | TRQA closed-book figures verified [S8] |
| C9d | Licence | CC BY-NC; pinned release | sound | CRUMB CC BY-NC 4.0 [S26]; SYNERGY+ CC0 on README/Dataverse, CC BY 4.0 on the preprint record |
| D1 | Query text | dataset text unchanged | sound | |
| D2 | CRUMB queries | 100 in two halves; 50 at 100K if over 40 h | weak | power (F6); fallback does not close the budget (F5); evidence line wrong (F14) |
| D3 | SYNERGY+ units | all passing C7d; quarter for dev | ambiguous | until P1 (Q1) |
| D4 | Query types | by R bucket and domain | sound | seven templates in QUEST [S1]; check CRUMB keeps them |
| D5 | Revising queries | never | sound | |
| D6 | Paraphrase | skipped | sound | stated limitation |
| D7 | Same query; agent may rewrite | yes | sound | |
| E1s | Judges | zero-shot Qwen3.5-9B; Kev-9B | sound | roles right; Kev at 100K is poor value (F5) |
| E2s | Read-out | `/v1/decisions`, fallback one token | weak | MVP endpoint new in 0.33.0; `label_mass` documented only for `/v1/systemone` (F14) |
| E3s | Kev read-out | own server, default temperature | sound | card verified; thresholds are tuned, so temperature is immaterial [S7] |
| E4s | Layout | document first | sound | the decisions API is state-first [S15] |
| E5s | Threshold | tau_F1, tau_R on dev at 10K | inconsistent | one prevalence, three evaluation prevalences (F4) |
| E6s | Calibration across queries | pooled | sound | with the per-query diagnostic |
| E7s | Batch and token budget | swept | sound | 8,192 server default on this tier verified [S27]; also note `--performance-mode throughput` |
| E8s | Reading order | random for S0 | sound | |
| E9s | Context length | cap + query + template | sound | |
| E10s | Stability | invariance off, P8 | sound | batch and cache dependence documented [S15] |
| F1 | Agent model | Qwen3.5-9B | weak | general model; search-trained peers exist; evidence line misread (F3, F14) |
| F2 | Loop | native tool calling, qwen3_coder | sound | parser verified [S5][S28] |
| F3 | System prompt | team-written, 5 revisions | sound | whether the agent is told its budget is unstated (Q2) |
| F4 | Tools | search, mark, finish | sound | private choice, declared; needs E9b as must (F3) |
| F5 | Retriever | same hybrid as S1 | sound | |
| F6 | k | {5, 10, 20} from P7 | weak | confounded with the compaction rule (F8) |
| F7 | Text per result | capped text, or snippet plus read | sound | "returned" under mode (b) undefined (F11) |
| F8 | Repeats | unseen only | sound | favours agent, declared |
| F9 | Stop rule | record finish, persist | sound | well supported [S8][S9] |
| F10 | Caps | C_S0, 150 steps, 10-step stall | biased -> scan | makes C2 unfalsifiable and C3 unmatched; arithmetic cap on dense sets (F1, F2, F10) |
| F11 | Memory | compaction at 24K, keep 3 steps | biased -> scan | about 3x prefill in steady state; unsatisfiable for half the grid (F8) |
| F12 | Reply cap | 1,024 tokens | sound | must rise if thinking is on (F3) |
| F13 | Malformed replies | error message, three ends run | sound | |
| F14 | Sampling | card non-thinking values, 3 seeds | sound | verified [S5] |
| F15 | Thinking | off | biased -> scan | default is on; largest known lever (F3) |
| F16 | Context window | native 262,144 | sound | verified [S4][S5] |
| F17 | Queries in flight | all of one N together | ambiguous | 100 or 300 (Q2) |
| F18 | Agent's answer | marked set at time t | sound | |
| F19 | S2 | titles and verdicts only | sound | charge validated on 20 queries |
| G1 | Same model | yes for the controlled pair | sound | |
| G2 | Text per document | identical | sound | |
| G3 | Tuning effort | 5 revisions each, small grids | weak | the agent's main lever is outside its grid (F3) |
| G4 | Tuning data | development only | sound | |
| G5 | Fixed costs | warm headline, cold sensitivity | sound | |
| G6 | Proponent endorsement | E10a answers the first objection | weak | the answer is a stretch item cut first (F3) |
| G7 | Failures | timed and counted for all | sound | |
| H1 | Engine | vLLM; Kev server for Kev | sound | |
| H2 | Version | 0.33.0 | sound | latest on 2 November verified [S11]; cite tagged docs |
| H3 | One stack | yes for the controlled pair | sound | |
| H4 | Server | localhost OpenAI-compatible | sound | |
| H5 | Precision | bf16 | sound | Kev's 0.03 and 1-in-300 verified [S6] |
| H6 | Engine settings | per workload, swept | weak | prefix-cache evidence is stale (F5) |
| H7 | GPU | one H200 | sound | 141 GB, 4.8 TB/s [S29]; 34 open and 26 backfill, listed at 139 GB, 4 NVL backfill-only [S16] |
| H8 | Host variation | every timing on two hosts | weak | right in principle, unaffordable for everything (F5) |
| H9 | Warm-up | 200 requests | unjustified | round number; harmless |
| I1 | Headline quality | recall with precision shown; reach | weak | no claim constrains precision (F4) |
| I2 | Recall targets | 0.8, 0.9, 0.95 absolute | sound | conventions verified [S30] |
| I3 | Secondary quality | precision, F1, coverage, selection, WSS | sound | |
| I4 | Cost unit | exclusive GPU-seconds | sound | |
| I5 | Budgets | 1 to 100% of C_S0, averaged | biased -> cascade and scan | F1 |
| I6 | Common unit | prefill-token equivalents | sound | quoted E_d omits state reads (F15) |
| I7 | Memory | derived and checked | sound | KV bytes per token verified [S4] |
| I8 | Supporting metrics | tokens, cache hits, caps | sound | |
| I9 | Costs left out | stated | sound | |
| J1 | Unit | query; review | sound | seed rule for reach missing (Q2) |
| J2 | Units | 100 (50) queries | weak | F6 |
| J3 | Repeats | 3 seeds; timings twice | sound | |
| J4 | Interval and test | bootstrap intervals, permutation p | inconsistent | the refutation rules use the bootstrap as the test (F7) |
| J5 | Multiple comparisons | BH over 9 | weak | family includes criteria with no p-value (F7) |
| J6 | Split | fixed by seed | sound | |
| J7 | Predictions | section 7 | inconsistent | C1, C2 and C6 predictions conflict with the design's own numbers (F2, F6, F9) |
| J8 | Exclusion | infrastructure faults only | sound | |
| K1 | Dense retriever | Qwen3-Embedding-8B | sound | still the common pairing on the board [S10] |
| K2 | Sparse retriever | BM25 defaults | weak | defaults reported poor; tune on dev (F16) |
| K3 | Fusion | RRF 60 unless a single ranker wins | sound | |
| K4 | Non-LLM baseline | R0 | sound | |
| K5 | Cheaper scans | S1, S1s, small embedder | sound | |
| K6 | Domain baseline | CAL | sound | |
| K7 | Recognisable agent | E9b, should, 10K, one seed | weak | must-run, and at 100K (F3) |
| K8 | Ablations | list | weak | the two that move the headline most are optional (F3) |
| L1 | Breakdowns | dataset, N, R, domain, regime, judge | sound | |
| L2 | Null results | reported | sound | |
| L3 | Release | code, prompts, scores, traces | sound | |
| L4 | Estimates labelled | yes | sound | add the 100K precision estimate if the cache becomes lazy (F5) |

Decisions the design never made explicitly:

- Whether the three seeds of a query run concurrently, and so the concurrency the workload regime means (Q2).
- What C_S0 is in the workload regime and whether simultaneous scans may share document passes (Q2).
- Whether a step may contain several tool calls; whether the agent is told its remaining budget (Q2).
- How the cost cap is enforced during a workload run (Q2).
- The threshold used at each N (F4).
- The yes/no label form for the read (`noul` on `/v1/systemone`, or a two-way choice on `/v1/decisions`) and the instruction text.
- Micro or macro averaging of precision, and the treatment of queries for which an arm returns nothing.
- BM25 implementation and tokenizer; the dense search implementation for 100K vectors per query corpus with a per-query filter.
- GPU memory split between the LLM server and the embedding server.
- Agent configuration for SYNERGY+ (F10).
- The deadline and a minimum tier (Q3).

## Ambiguities and undefined terms

| Term or passage | Readings it admits | Why it matters |
|---|---|---|
| "C_S0(N) ... in the regime under discussion" | single-query scan time in both regimes; or total time of 100 simultaneous scans divided by 100, with or without shared passes | sets every budget and the cost cap |
| "step" | one model call with one tool call; or one call with several | halves or doubles searches per run |
| "any budget up to the agent's caps" (C1) | S0 at full cost against S3 at its caps; or both at each budget | the first is a recall claim, the second mostly unreachable (F1) |
| "weakly dominates ... on a majority of queries" | against self-stop cost; against persist cost | the persist cost is capped at C_S0 (F2) |
| "matched cost" | equal fraction of C_S0; equal GPU-seconds per query | F1 |
| reach with three seeds | threshold of the seed mean; mean of thresholded seeds | changes reach for the agent only |
| "holds per dataset and per R bucket" | same sign; significant in each | the second is unattainable with about 33 queries |
| "returned" in coverage | shown as snippet; shown in full; read | changes the coverage/selection split under mode (b) |
| behaviour loss | on self-stop or persist; oracle at the target rho or at the recall the run achieved | persist includes harness-forced steps (F8) |
| "about 100 concurrent runs" | queries; or queries times seeds | C_max 28K or 9.4K tokens |

## Design vs code vs results

Not applicable: nothing is implemented.

## Recomputed numbers

Script: `/private/tmp/claude-501/-Users-aysha-Desktop-ThinkFast-QueryFaster/2bb60617-7f84-49f3-b311-bbff9860d3d7/scratchpad/check.py` (session scratch, not part of the project).

| Quantity | Stated | Recomputed | From | Match |
|---|---|---|---|---|
| c_p, ideal prefill per token | about 14 us, about 70K tokens/s | 13.4 to 14.6 us; 69K to 75K tokens/s | 2 P_act / F, P_act 6.6 to 7.2B, F 989 TFLOPS | yes |
| Decode at B = 1 | about 3.3 ms | 3.33 ms | 16 GB / 4.8 TB/s | yes |
| E_d(1), B* | about 230 | 235 | | yes |
| E_d at large B | "about 1" | 1.1 with no context; 4.8 at 5K-token contexts (B = 100); 12 to 14 at 24K-token contexts | formula in 4.3 with S(B) | no (F15) |
| KV bytes per token | 32.8 KB | 32,768 bytes | 2 x 8 x 4 x 256 x 2; config verified [S4] | yes |
| Tokens in flight in 92 GB | about 2.8 million; 28K per run at 100 runs | 2.81 million; 28.1K at 100 runs; 9.4K at 300 | | yes, if 100 |
| N*_A (R 8.2, rho 0.8) | "close to R" | 28 lone, 8 to 9 workload, by all three formulas | | roughly |
| C_S0 at 1K, 10K, 100K | not stated | 71 s, 710 s, 7,100 s | 710 tokens per pair, 10K tokens/s | - |
| Agent maximum spend | not stated | 180 s lone, 22.5 s workload | 150 steps x 1.2 s or 0.15 s | - |
| Steps for a self-stop to equal C_S0(1K) | implied by C2 | 59 lone, 473 workload | | no (F2) |
| Corpus size whose scan costs as much as an agent run | 1K to 5K lone, 200 to 2K workload (section 7, self-stop) | 170 to 340 lone and 21 to 42 workload for 10 to 20 steps; 2.5K lone and 320 workload for 150 steps | steps x step time x 10K / 710 | no for self-stop (F2) |
| E2, 100K zero-shot cache | 25 to 50 h | 18 h exact reuse; 51 h with a 528-token block; 197 h none (99 h at half) | 10M pairs | partly (F5) |
| E4 | 8 h | 10.3 h | 2 x 100K + 5 x 10K + 10 x 1K scans, two hosts | no |
| E7 | 4 h | 8.6 h exact reuse; about 20 h block reuse (two judges, two hosts) | Q in {1, 4, 16, 64} at 10K | no |
| Must-run total | 100 to 125 h | 99 to 124 h from the table as stated | | yes |
| C6 formula at Q = 64 | prediction 8 to 15% (Kev), 25 to 40% (zero-shot) | 9.9%; 2x limit 19.8%; 27% with a 528-token block | L_d 650, L_q 60 | no (F9) |
| Prefill per agent step under F11 | not stated | 19.7K tokens against 6.5K without compaction (k 10); 1.75x at k 5 | 24K threshold, keep 3 | - (F8) |
| C1 power, n = 100 | not stated | 0.15, 0.43, 0.75, 0.93 at true gaps 0.25, 0.30, 0.35, 0.40 | paired proportions, 5% discordant the other way | - (F6) |
| C1 power, n = 50 | not stated | 0.10, 0.25, 0.46, 0.68 | | - |
| Reach(0.8) at R = 8 | 40 to 60% for recall 0.65 to 0.85 | 0.17, 0.37, 0.66 at hit rates 0.65, 0.75, 0.85 | binomial | no (F6) |
| Audit interval | +/- 6 points at 300 | +/- 5.2 at 300; +/- 9.0 at 100; +/- 12.7 on a difference of two strata | | yes for 300 |
| Precision at FPR 5e-4, TPR 0.75 | not stated | 0.92, 0.55, 0.11 at 1K, 10K, 100K | R 8.2 | - (F4) |

## Could not verify

- **SYNERGY+ abstract-level labels, the 54 reviews, the two include counts, `review_metadata.csv`, tag v3.0:** opened the GitHub README, the DataverseNL record and the Zenodo preprint record; none shows them. Searched for "label_abstract_included"; no hit. The codebook PDF was not opened.
- **Prefix-cache behaviour for Qwen3.5-9B on vLLM 0.33.0** (block size, whether a document prefix shorter than a block is reused, default on or off): read issue #40696, RFC #45702, the prefix-caching page, the release notes and `arg_utils.py` at the 0.33.0 tag; the default follows a model property not visible there; no statement specific to the 9B found.
- **Whether `/v1/decisions` returns `label_mass`, and which label tokens it reads for a yes/no question:** the documentation page does not say.
- **Whether `VLLM_BATCH_INVARIANT` supports the linear-attention layers:** the reproducibility page only links to a batch-invariance page that was not opened.
- **A prefill rate for a 9B model on an H200 under vLLM** (to judge the 10K tokens/s planning rate): the PrefillOnly paper reports no tokens/s; nothing else found. The rate remains an assumption.
- **Any published retrieval-agent result for Qwen3.5-9B:** not on the BrowseComp-Plus results table; the model card lists tool-use and long-context scores only.
- **CRUMB SetOps range of 1 to 20 relevant documents and the 47 validation queries:** the paper gives the 10% rule (consistent with 47) and the mean; the data card view was truncated.
- **TREC 2015 Total Recall overview [9]:** the PDF did not render as text; its use in B3 and K6 was not checked.
- **Kev issue #107 ("vLLM not planned") and Kev throughput on an H200:** issue not opened; the card reports H100 and L40S only.
- **Overlap between the 100 re-rated QUEST-LOFT questions and CRUMB's queries:** not checked.
- **H200 variant on CHTC:** the CHTC page lists "H200" at 139 GB and four "H200 NVL" as backfill-only; SXM is not stated.
- **Whether the 0.33.0 "Latest" release is a final tag:** the fetched summary mentioned an rc3 tag label; not confirmed either way.

## Holds up

- Same weights, engine and precision for the zero-shot judge and the agent; Kev kept off the agent's cost axis.
- The intermediate arms: S0 to S1, S1 to S2 and S3 to S3r each differ in one thing, and R0, S1s and CAL cover the baselines the TAR and data-systems literature would ask for.
- Recording the first `finish()` and continuing: the cited behaviour (near-constant search counts; under one search call for a general 32B model) is real [S8][S9].
- The dataset facts the key decisions rest on check out against the QUEST paper: 325,505 documents, 452 and 655 words, about 69% complete and 30% partial evidence, 28.8% of sampled false positives relevant with 97.7% of those missing from the category taxonomy, "may be incorrectly penalised", BM25 against dual-encoder recall@1000 of 0.395 and 0.757 [S1]. CRUMB's 423 queries, 325,505 full documents, 8.22 mean relevant and the > 1.5 rule check out [S2].
- Model and hardware facts: 32 layers, 8 full-attention, 4 KV heads of 256, vocabulary 248,320 untied, 262,144 context [S4]; non-thinking sampling values and the tool parser [S5][S28]; H200 141 GB, 4.8 TB/s, 1,979 "with sparsity" [S29]; server default of 8,192 batched tokens on this GPU tier [S27]; 0.33.0 latest on 2 November [S11]; the open logprob bug under structured outputs [S31]; Kev's base, commit, bf16 tolerance and validated context [S6][S7].
- Absolute recall targets and the 0.8 / 0.95 conventions [S30]; about half of topics meeting a 0.95 calibrated target [S32].
- Development/evaluation separation, logged tuning budgets, written predictions, warm and cold index accounting, and the audit as a must-run with consequences fixed in advance.
- The core arithmetic of the ideal-engine layer reproduces.

## Sources read

All read 2026-11-14.

1. [S1] Malaviya et al., "QUEST: A Retrieval Dataset of Entity-Seeking Queries with Implicit Set Operations" (PDF read directly, pages 1 to 9) - https://arxiv.org/pdf/2305.11694 ; abstract page https://arxiv.org/abs/2305.11694 - F6, F12, F13, B-row verdicts, holds-up
2. [S2] Killingback and Zamani, CRUMB - https://arxiv.org/html/2509.07253v1 - F13, C1d
3. [S3] Scales, Schärli and Bousquet, "Evaluation of retrieval-based QA on QUEST-LOFT" - https://arxiv.org/html/2511.06125v1 - F13
4. [S4] Qwen3.5-9B config - https://huggingface.co/Qwen/Qwen3.5-9B/raw/main/config.json - F15, recomputation
5. [S5] Qwen3.5-9B model card - https://huggingface.co/Qwen/Qwen3.5-9B - F3, decisions F2, F14, F16
6. [S6] Kev repository - https://github.com/jaredpalmer/kev - F9, H5
7. [S7] Kev-9B model card - https://huggingface.co/jaredpalmer/kev-9b - E3s
8. [S8] Rafiee et al., "Total Recall QA" - https://arxiv.org/html/2603.18516v2 - F2, decisions F9 and C8d
9. [S9] BrowseComp-Plus paper - https://arxiv.org/html/2508.06600v1 - F2, F3, F14
10. [S10] BrowseComp-Plus results table - https://huggingface.co/datasets/Tevatron/BrowseComp-Plus-results ; project page https://texttron.github.io/BrowseComp-Plus (table "will be posted soon") - F3, F14, F16
11. [S11] vLLM releases - https://github.com/vllm-project/vllm/releases - F5, F14, H2
12. [S12] vLLM automatic prefix caching - https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/ - F5
13. [S13] vLLM issue #40696 - https://github.com/vllm-project/vllm/issues/40696 - F5, F14
14. [S14] vLLM issue #45702 - https://github.com/vllm-project/vllm/issues/45702 - F5
15. [S15] vLLM structured decisions - https://docs.vllm.ai/en/latest/models/structured_decisions_models/ - F14, E4s, E10s
16. [S16] CHTC GPU jobs - https://chtc.cs.wisc.edu/uw-research-computing/gpu-jobs - F5, H7
17. [S17] Urbano, Lima and Hanjalic, significance testing in IR - https://ar5iv.labs.arxiv.org/html/1905.11096 - F7, F14
18. [S18] Otero, Parapar and Barreiro, multiple comparisons - https://arxiv.org/html/2501.03930v1 - F7
19. [S19] Terven et al., "Scan or Index?" - https://arxiv.org/html/2610.28957 - F14
20. [S20] Russo and Kraska, "Deep Research is the New Analytics System" - https://arxiv.org/abs/2509.02751 and https://arxiv.org/html/2509.02751v1 - F14
21. [S21] Gupta et al., "DeepSearchQA" - https://arxiv.org/html/2601.20975v1 - F14
22. [S22] "Rethinking Agentic Search with Pi-Serini" - https://arxiv.org/html/2605.10848 - F16
23. [S23] SYNERGY dataset repository and README - https://github.com/asreview/synergy-dataset and https://raw.githubusercontent.com/asreview/synergy-dataset/master/README.md - Q1
24. [S24] SYNERGY+ DataverseNL record - https://dataverse.nl/citation?persistentId=doi:10.34894/DDCVCV - Q1
25. [S25] SYNERGY+ preprint record - https://zenodo.org/doi/10.5281/zenodo.23687208 - Q1
26. [S26] CRUMB data card - https://huggingface.co/datasets/jfkback/crumb - C9d
27. [S27] vLLM `arg_utils.py` at v0.33.0 - https://raw.githubusercontent.com/vllm-project/vllm/v0.33.0/vllm/engine/arg_utils.py - E7s, F5
28. [S28] vLLM Qwen3.5 recipe - https://docs.vllm.ai/projects/recipes/en/latest/Qwen/Qwen3.5.html - decision F2, F5
29. [S29] NVIDIA H200 - https://www.nvidia.com/en-eu/data-center/h200/ - H7, recomputation
30. [S30] Yang et al., "Goldilocks" - https://ar5iv.labs.arxiv.org/html/2105.01044 - I2
31. [S31] vLLM issue #64809 - https://github.com/vllm-project/vllm/issues/64809 - holds-up
32. [S32] Wang et al., zero-shot screening - https://arxiv.org/html/2401.06320v2 - holds-up
33. [S33] Ferrazzi et al., "Is Agentic RAG worth it?" - https://arxiv.org/html/2601.07711 - listed-but-unused check (F14)
34. [S34] Du et al., "PrefillOnly" - https://arxiv.org/html/2505.07203v1 - could-not-verify (planning rate)
35. [S35] Qwen3.8-27B model card - https://huggingface.co/Qwen/Qwen3.8-27B - existence of the stretch model
36. [S36] vLLM reproducibility - https://docs.vllm.ai/en/latest/usage/reproducibility/ - could-not-verify (batch invariance)

Web searches run (no page cited from the result lists unless opened above): exhaustive LLM scan versus agentic search for find-all; QUEST with agents; semantic-filter cascades versus deep-research agents; Carnot; DeepSearchQA; SYNERGY+ "label_abstract_included". No paper was found that compares a full prefill-only scan with a search agent at matched model and GPU cost; [S20] is the closest.

## Resolution (filled in on the next round)

| Finding | Status | Where addressed |
|---|---|---|
| F1 | | |
| F2 | | |
| F3 | | |
| F4 | | |
| F5 | | |
| F6 | | |
| F7 | | |
| F8 | | |
| F9 | | |
| F10 | | |
| F11 | | |
| F12 | | |
| F13 | | |
| F14 | | |
| F15 | | |
| F16 | | |
| Q1 | | |
| Q2 | | |
| Q3 | | |
