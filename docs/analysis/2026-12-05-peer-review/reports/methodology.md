contract_role: methodology

## Dimension Scores

### D1: methodology_rigor
score: block
trigger: "headline cost or recall numbers come from a stochastic pipeline with no repeat, variance estimate or sensitivity check"
block_class: repairable

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: block
trigger: "a causal or mechanistic explanation for a headline result is asserted without a measurement or ablation that isolates it"
block_class: repairable

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

### Reviewer Identity

Peer Reviewer 1 (Methodology). Performance-measurement methodologist for GPU inference systems: instrumenting inference engines, attributing shared batch cost to requests, and validating analytical cost models.

### Seat Recommendation

Major Revision. This is the seat's own view from D1 and D3 only. The synthesizer evaluates the panel conditions and decides.

### Confidence Score

4. Measurement validity, attribution, repetition, model validation and comparability are inside my expertise. Retrieval-benchmark conventions (how QUEST and CRUMB judgments are normally used) are a stated blind spot of this seat.

Confidence is an uncertainty and scope disclosure only.

### Calibration Status

`NOT_CALIBRATED`

### Summary Assessment

The manuscript measures, inside vLLM, the GPU time of two ways to answer find-all queries on 100 CRUMB queries over 10,000 articles: exhaustive scans with a decision model, and four search agents that differ in their search tool. It reports that a scan finds more listed matches at about ten times the GPU time, that agents spend most GPU time decoding reasoning, and that a three-term pass model explains why the four agents cost about the same.

The measurement is carefully bounded and the reported numbers are internally consistent: I recomputed about forty sums, ratios, shares and rates and found no contradiction. The ten-fold cost gap and the prefill-versus-decoding split are well supported for the tested condition.

The work does not yet meet the bar on two points. First, every agent number comes from sampled decoding at temperature 1.0 with no repeat, spread or interval, while differences of 0.6 to 5.4 recall points and 3 GPU-seconds are interpreted. Second, Equations 1 to 3 are never compared with measured time, yet the abstract says the model explains the agents' similar cost; the explanation of the fixed-cost rise by shell waiting does not survive arithmetic on the paper's own numbers. Both are repairable, largely from logs the authors already hold, so I recommend major revision.

### Criterion-Bound Judgements

| Dimension / criterion | Criterion source | Judgement | Supporting findings | Rationale | Uncertainty or scope limit | Decision bearing? |
|---|---|---|---|---|---|---|
| Research question alignment | Agent protocol Step 1; Phase 1 plan D1 | PARTLY_MEETS | W10 | RQ1 to RQ3 are answerable by the runs; the framing question of when a scan wins is answered at one size only | none identified | no; rewording suffices |
| Measurement validity and boundary | Card focus 1; Phase 1 plan D1 | MEETS | S1, W6 | Per-pass CUDA timing, each pass counted once, GPU time kept apart from elapsed, tool and index-build time | Within-pass split rests on an unreported rule constant | no |
| Variance and repetition | Card focus 3; Phase 1 plan D1 block trigger | DOES_NOT_MEET | W1 | Sampled decoding, single reported run per agent, no spread or interval | A reader cannot size the noise from the manuscript | yes; behind agent headline numbers |
| Cost-model validation | Card focus 2; Phase 1 plan D1 | DOES_NOT_MEET | W2, W3 | No fitted value, no predicted-versus-measured comparison, no held-out check | My rough check suggests Equation 2 may fit; only the authors can confirm | yes; an abstract-level claim rests on it |
| Comparability of conditions | Card focus 4; Phase 1 plan D1 | PARTLY_MEETS | S2, S4, W4 | Same queries, collection, base model and GPU; the caching study is well controlled; the scan and the agent are each measured at one operating point, both favouring the agent | Operating points are disclosed | yes; scopes the headline ratio |
| Data handling and ground truth | Phase 1 plan D1 | PARTLY_MEETS | S8, W7, W8 | Judgment incompleteness handled openly; query selection, distractor make-up and development-data separation not stated | Qwen scan is a clean control for a possible JEV-9B overlap | no, unless the answer to Question 4 is adverse |
| Reproducibility | Agent protocol Step 6; Phase 1 plan D1 | PARTLY_MEETS | S7, W5 | Engine version, model revisions, limits and sampling settings are pinned; agent prompt, action schema, timing hooks and logs are not available | none identified | yes |
| Statistical reporting | statistical_reporting_standards.md Sections 1 and 6 | PARTLY_MEETS | W1, W9 | See the Statistical Reporting Adequacy subsection | Inferential-test items do not apply | yes, through W1 |
| Conclusion conservatism | review_criteria_framework.md 2.1; Phase 1 plan D3 | PARTLY_MEETS | S6, W2, W3, W11 | Size, schedule and precision limits are stated; the model-explains claim and the tool-to-fixed-cost attribution exceed the evidence | none identified | yes |

No judgement above is totalled or weighted.

### Arithmetic Check

All computations below use only values printed in the manuscript. Figure 2 is given in the reading copy as ranges, so its shares can be checked for feasibility but not per agent.

| Quantity | Computation | Outcome |
|---|---|---|
| JEV scan per query, per article, in hours | 25,543 / 100 = 255.4 s; / 10,000 = 25.5 ms; 25,543 / 3,600 = 7.10 h | agrees with Sections 7 and 8 |
| Computed tokens per query | 839 x 10,000 = 8.39 million | agrees with 8.4 million |
| Time per computed token | 255.43 / 8.39 M = 30.4 µs; 202.85 / 8.39 M = 24.2 µs | agrees with 30.5 and 24.1 |
| JEV over Qwen | 30.5 / 24.1 = 1.266; 25,543 / 20,285 = 1.259 | agrees with about 26% |
| Pass size | 8.39 M / 1,140 = 7,360 tokens; 7,400 / 839 = 8.8 articles | agrees with 7,400 and roughly 9 |
| Cache capacity | 12 x 220,000 = 2.64 M, below 2.78 M | agrees |
| Table 3 totals | 274.7 + 12.3 = 287.0; 230.2 + 26.9 + 0.011 = 257.1; 254.5 + 8.7 + 0.099 = 263.3; 237.2 + 14.5 + 0.008 + 0.043 = 251.8 | all four agree |
| Share waiting for the model | 274.7/287.0 = 95.7%; 230.2/257.1 = 89.5%; 254.5/263.3 = 96.7%; 237.2/251.8 = 94.2% | agrees with 90 to 97% |
| Shell share of elapsed time | 4.3%, 10.5%, 3.3%, 5.8% | agrees with 3 to 10% |
| Index search time | 7.1 x 1.6 ms = 0.0114 s; 4.5 x 22 ms = 0.099 s; Both: 0.74 x 7.3 x 1.6 ms = 0.0086 s and 0.26 x 7.3 x 22 ms = 0.042 s | agrees with Table 3 to rounding |
| Tool GPU cost | 4.5 x 5 ms = 0.0225 GPU-s; 190 / 100 = 1.9 GPU-s | agrees |
| Figure 1 against Table 4 | 2,585/100 = 25.85; 2,701/100 = 27.01; 2,512/100 = 25.12; 2,397/100 = 23.97 | agrees (25.8, 27.0, 25.1, 24.0) |
| One-tenth | 2,512 / 25,543 = 9.8%; range 9.4 to 10.6% | agrees |
| Agent run duration | 2,397 s = 40.0 min at 100% busy; 2,701 s / 0.95 = 47.4 min at most | 40 to 46 min is consistent |
| Reasoning share | Figure 2 ranges allow 16.9/27.0 = 62.6% up to 18.7/24.0 = 77.9% | 66 to 74% is feasible |
| Reasoning share of decoding against share of tokens | 66/86 = 77%; 74/86 = 86%; text gives 80 to 86% of written tokens as reasoning | coherent |
| Reading share and input volume | 3.3/24.0 = 13.8%; 3.8/27.0 = 14.1%; 86,000 / 8.39 M = 1.0%; 97,000 / 8.39 M = 1.2% | agrees with 14% and about 1% |
| Tokens written, indexed over Shell | 21.0/18.3 = 1.148; 21.1/18.3 = 1.153; 21.8/18.3 = 1.191 | agrees with 15 to 19% |
| Full-pass equivalents | 2,322/1,878 = 1.236; 2,889/1,878 = 1.538 | agrees with 24 to 54% |
| Context tokens read | Shell 18.3 k x 61 k = 1,116 M; indexed products fall between 735 M and 928 M over the possible pairings, 17 to 34% fewer | 18 to 32% is consistent within rounding; the pairing of means to agents is not printed |
| Caching, time per computed token | 2,614/87.2 M = 30.0 µs; 1,018/33.7 M = 30.2 µs; 875/28.3 M = 30.9 µs | agrees with about 30 |
| Caching, cached share and speed-up | 1 - 33.7/87.2 = 61.4%; 1 - 28.3/87.2 = 67.5%; 2,614/1,018 = 2.57; 2,614/875 = 2.99 | agrees |
| Caching, implied reusable share of a prompt | 0.613 / 0.9 = 68.1%; 0.675 / 0.99 = 68.2% | the two grouped settings agree with each other |
| Table 4 differences | 72.1 - 59.6 = 12.5; 58.5 - 53.1 = 5.4; 62.3 - 59.6 = 2.7; 61.4 - 59.6 = 1.8; 48.1 - 48.7 = -0.6 | agrees |
| Answer counts | 37.5 / 8.75 = 4.3; 37.5 - 8.75 = 28.75; (1,328 + 797) / 3,750 = 56.7%; 37.5 / 16.73 = 2.24 | agrees |
| Grouped full scan against an agent | 25,543 / 3 / 2,701 = 3.2 up to 25,543 / 3 / 2,397 = 3.6 | agrees with about three and a half |
| Crossover size | 2,614 / 100 = 26.1 GPU-s against 24.0 to 27.0 | agrees |

Result: no inconsistency between text, tables and figures. This supports S5.

Four derived quantities are not printed in the manuscript. I use them in the findings below, and each is a direct consequence of printed values.

1. Requests per decoding pass. Equation 3 makes the sum of 1/n over written tokens the number of full-pass equivalents, so tokens written divided by that number is the token-weighted harmonic mean of n. Shell: 18,300 / 1,878 = 9.7. The agent with 2,889 equivalents wrote at most 21,800 tokens, so at most 7.5. The Vector agent wrote 21,100 tokens and has at least 2,322 equivalents, so at most 9.1.
2. Average number of active searches. One hundred times the Table 3 total, divided by run duration (total GPU-seconds at 100% busy): Shell 28,700 / 2,585 = 11.1; BM25 25,710 / 2,701 = 9.5; Vector 26,330 / 2,512 = 10.5; Both 25,180 / 2,397 = 10.5. At 95% busy each value is 5% lower.
3. Bounds on the two fixed costs. For Equation 1, the two printed bins (58 µs per token for 513 to 1,024 tokens, 30 µs for 4,097 to 8,192) give, for any bin means, a per-token cost of 20.7 to 28.1 µs and a fixed cost of 15.3 to 38.2 ms per pass; that is 7 to 17% of the 255 GPU-seconds over 1,140 passes. For Equation 3, 2,889 full-pass equivalents cannot cost more than that agent's whole GPU time, at most 27.0 s, so the decoding fixed cost is at most 27.0 / 2,889 = 9.3 ms.
4. Input rate in agent runs. 3.3 s / 86,000 tokens = 38 µs and 3.8 s / 97,000 = 39 µs per computed input token, against 24.1 µs for the same model in full scan passes.

### S1: The cost measure has a defined boundary and is kept apart from elapsed time

Pass durations are timed in the engine with CUDA events, each pass is counted once however many searches it serves, and elapsed time, tool time and index-build GPU time are reported as separate quantities. The total GPU-seconds therefore do not depend on any attribution rule, and double counting across concurrent searches is excluded by construction.

**Evidence Anchor**: text: §3.3 "We time every pass inside the engine with CUDA events and count each pass once, even when it serves several searches."

### S2: The agent comparison changes one factor

All four agents use the same model, sampling settings, action set, limits, collection and queries, and differ in the search action only. The Qwen scan uses the agents' base weights, so the scan-versus-agent contrast is available without the decision adapter as a second variable.

**Evidence Anchor**: text: §3.2 "The four agents differ only in their search action"

### S3: The answer-count confound is addressed with a matched-count control

The scan returns several times as many answers as an agent, which alone could raise recall. Cutting the scan to each agent's per-query count, by score, is the right control, it is reported for all four agents, and the Qwen scan is reported under the same cut.

**Evidence Anchor**: text: §7 "we cut the scan's answers for each query to the number that the agent returned for that query"

### S4: The caching study is controlled and its results cross-check

The four design decisions (same pairs, first query sent before the rest, cache emptied per group, same in-flight limit) remove the obvious confounds, and the study declines to compare against the 32-in-flight full scan. Two results check each other: the cached shares imply the same reusable fraction of a prompt in both grouped settings (0.613/0.9 = 68.1% and 0.675/0.99 = 68.2%), and time per computed token is 30.0, 30.2 and 30.9 µs across the three settings, against 30.4 µs in the full scan. The second is the one place where the token term of Equation 1 is tested on runs other than the one that motivated it.

**Evidence Anchor**: text: §6.2 "Four decisions keep the three settings comparable."

### S5: Reported numbers reconcile across text, tables and figures

About forty recomputations (Arithmetic Check above) found no contradiction, including sums of table rows, shares, per-unit rates, and totals against per-query plots.

**Evidence Anchor**: table: Table 3, Total row against the four component rows for each agent

### S6: Untested points are named where the claims are made

The manuscript states that agents were not run at other collection sizes, that no grouped full scan was run, that the adapter explanation for the JEV per-token cost was not tested, and that queueing delay from grouping was not measured. Each statement sits next to the claim it limits.

**Evidence Anchor**: text: §7 "We did not run agents on smaller or larger collections, so we do not know how their cost changes with size."

### S7: Engine, model and limit settings are pinned

Engine version, model revisions (by hash in the references), weight precision, memory fractions, the per-pass token limit, in-flight limits, reply cap, stopping limits and sampling settings are all given.

**Evidence Anchor**: text: §3.3 "We serve the models with vLLM 0.33.0, an open-source inference engine"

### S8: Incomplete relevance judgments are handled openly

The manuscript reports recall on listed matches only, says why precision cannot be computed, and repeats the caveat where the scan's extra answers are discussed.

**Evidence Anchor**: text: §3.3 "These judgments cover only part of the collection for each query"

### W1: Agent results come from sampled decoding with no repeat, spread or interval

**Problem**: The agents sample at temperature 1.0. The manuscript reports one value per agent for recall, answer count, GPU-seconds and every count in Table 2 and Section 5.5, and gives no number of runs, no run-to-run spread, no seed, and no per-query dispersion or interval. It then interprets small differences: recall gaps of 0.6, 1.8, 2.7 and 5.4 points in the matched-count comparison, 4.4 points between the Shell and BM25 agents, and a GPU-time range of 24.0 to 27.0 seconds whose two ends are the BM25 and Both agents, the two agents most alike in tokens written (21.0 and 21.8 thousand) and final conversation (53.6 and 53.8 thousand).
**Evidence Anchor**: absence: Sections 3.3, 5 and 7 — expected a repeat count, a run-to-run spread, or a per-query interval for agent recall and GPU time; checked Sections 3.3, 5.2, 5.4, 5.5, 7, 8 and 10, Tables 2 to 4, and Figures 1, 2 and 4
**Why it matters**: Two noise sources are unsized: sampling in the agent, and the choice of 100 queries. For orientation only, and as my assumption since no dispersion is printed, a per-query recall standard deviation of 0.3 would give a standard error of 3 points on a 100-query mean, as large as most of the differences interpreted. The claim that the scan's lead nearly disappears at matched counts, the ordering of the agents, and the per-agent counts on which Section 5.5 builds its explanation all depend on differences that cannot be told apart from noise as reported. The ten-fold cost gap does not: no plausible spread closes it.
**Suggestion**: Minimum: report a paired bootstrap interval over queries for every recall and matched-count difference, from the existing per-query results, and state how many times each agent was run. Stronger: run each agent several times with different seeds and report the spread of recall, answer count, GPU-seconds and the Section 5.5 counts; the matched-count cut should be recomputed per run because the agent's answer count is itself random.
**Severity**: Major
**Confidence**: 5 — core expertise: repetition and variance in performance measurement

### W2: The cost models are never compared with measured time

**Problem**: Equations 1 to 3 are presented without fitted values, without a predicted-versus-measured comparison, and without any error figure. Section 5.5 then says the model explains the agents' similar GPU time with no coefficient values. That does not follow. The counts show one term falling (context, 18 to 32%) and two rising (full-pass equivalents, 24 to 54%; written tokens, 15 to 19%). Whether these cancel to within 24.0 to 27.0 seconds depends entirely on the size of each term in seconds, which needs the coefficients.
**Evidence Anchor**: text: §5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."
**Why it matters**: The model is an abstract-level claim and the answer to the second half of RQ1. As written it is a decomposition of counts, not a tested account of time. Two checks on printed values show what is at stake. (a) Fixed costs: the two bins in Section 4.2 imply a prefill fixed cost of at least 15.3 ms per pass under Equation 1, while Equation 3 bounds the decoding fixed cost at 9.3 ms or less (derived quantity 3). Section 4.2 describes the fixed cost as reading the weights and launching the same steps whatever the batch holds, which would make the two equal up to the adapter. The deployments differ, so this is a tension and not a contradiction, but it means the intercept of Equation 1 may not be the physical fixed cost the text describes. (b) Plausibility: under my own pairing of the printed ranges to agents, and taking decoding as 86% of GPU time, a fixed cost near 5 ms and a context cost near 11 ns per token reproduce the decoding time of three agents to within about 3% with no per-token term (Shell 21.7 against 22.2 s; BM25 22.8 against 23.2 s; Vector 21.8 against 21.6 s). This is an exploratory reviewer check that depends on my pairing and on rounded inputs; I report it to show that the test is cheap, that the model may well pass it, and that the per-written-token term the abstract names may not be separately identifiable.
**Suggestion**: Minimum: fit Equation 2 on per-pass data and report, per agent, the seconds each term of Equation 3 contributes next to the measured total, with the residual; report all pass-size bins for Equation 1, not two. Stronger: fit on one agent's run and predict the other three, and predict the grouped scans from the ungrouped fit including the pass-count term. If coefficient values are withheld by choice, the per-term seconds and prediction errors still have to be shown, and the sentence quoted above removed.
**Severity**: Major
**Confidence**: 4 — core expertise: validating analytical cost models; the exploratory fit rests on my pairing assumption

### W3: The fixed-cost rise is attributed to tools, but it tracks realized concurrency, and the shell-wait account fails on the printed numbers

**Problem**: Section 5.5 and finding RQ1.3 attribute the indexed agents' higher fixed cost to their tools: they write more, and the BM25 and Both agents wait longer on shell commands, leaving passes to fewer requests. Three computations on printed values do not support this. (1) Tokens alone would raise the Vector agent's full-pass equivalents to 1,878 x 1.153 = 2,165, but every indexed agent has at least 2,322, so the Vector agent shares each pass with at least 6.7% fewer requests than the Shell agent (at most 9.09 against 9.74). Yet the Vector agent has the least shell time of all four (8.7 s, 3.3% of elapsed, against 12.3 s and 4.3% for the Shell agent). The shell-wait account predicts the opposite sign. (2) For the agent with 2,889 equivalents, token growth is at most 19%, so a factor of at least 1.538 / 1.191 = 1.29 comes from reduced sharing, that is, at least 22% fewer requests per pass (1 - 1/1.29). The largest shell share is 10.5% against the Shell agent's 4.3%, which lowers occupancy by 0.895 / 0.957 = 0.935, about 6.5%. Shell waiting accounts for under a third of the reduced sharing. (3) The average number of active searches differs between runs (11.1, 9.5, 10.5, 10.5; derived quantity 2), which points to the run's own schedule, for example how long the queue of 100 queries takes to drain and how long a few long searches run nearly alone.
**Evidence Anchor**: text: §5.5 "a search that waits for a command takes no part in the passes and leaves their fixed cost to fewer requests"
**Why it matters**: If the fixed-cost term moves mainly with realized concurrency, then the trade the paper reports between context cost and fixed cost is partly a property of how each 100-query run happened to be scheduled, not of the search tool. The same tool at a steadier load could show lower GPU time than the Shell agent rather than the same. No experiment holds concurrency fixed while the tool changes, or the reverse. Section 3.3 also reports 10 to 11 requests per writing pass on average, while the harmonic means above are 7.5 to 9.7; these can coexist only if sharing varies widely within a run, which is itself evidence that the run schedule matters.
**Suggestion**: Minimum: report, per agent, the distribution of n over written tokens and the full-pass equivalents computed over the steady part of the run only (all 12 slots occupied), and restate the fixed-cost comparison on that basis. Stronger: rerun with the queue kept full for the whole measured window (more queries than are measured, or a warm-up and cool-down that are discarded), or replay logged requests at fixed concurrency, so that tool and load are separated.
**Severity**: Major
**Confidence**: 4 — core expertise: attributing shared batch cost; computation (2) assumes simple occupancy scaling

### W4: The headline cost ratio joins two single operating points that both favour the agent

**Problem**: The scan is measured ungrouped, which the manuscript itself calls its most expensive schedule, and the agent is measured with up to 12 searches sharing every decoding pass. Sensitivity is then explored for the scan only (grouping, Section 6). No agent run at another concurrency is reported, although Equation 3 makes the agent's fixed-cost share proportional to 1/n. An agent running alone would pay one full pass per written token: 18,300 to 21,800 passes per query instead of 1,878 to 2,889, about 7 to 10 times as many. The abstract states the one-tenth ratio without the load condition.
**Evidence Anchor**: text: §6.4 "The comparison in the next section uses ungrouped scans, so it shows the scan at its most expensive."
**Why it matters**: The ratio between the plans is the paper's main comparative number. On the scan side the manuscript shows it could fall from about 10 to about 3.4 with grouping. On the agent side the dependence on load is first-order by the paper's own model and is not quantified, so a reader with one query at a time, or with fewer than 12 concurrent searches, cannot tell what ratio applies. The premise that a workload supplies at least 12 concurrent searches is carried by the headline number and is stated only as a setting.
**Suggestion**: Minimum: scope the ratio in the abstract and takeaways to 12 concurrent searches and an ungrouped scan, and give the model-based agent cost at other concurrency levels once Equation 3 is fitted (W2). Stronger: run at least one agent at two further concurrency levels, including a single search, and plot GPU-seconds per query against concurrency beside the grouped-scan result.
**Severity**: Major
**Confidence**: 4 — core expertise: load-level comparability in serving measurements

### W5: The agent configuration and the instrumentation cannot be obtained from the manuscript

**Problem**: The agent's system prompt, the action schema enforced by structured output, how sub-agents are launched and report back, the client that schedules searches, and the engine timing hooks are not given, and there is no statement on the availability of code, configurations or run logs. There is no appendix.
**Evidence Anchor**: absence: whole manuscript — expected the agent prompt and action schema, the engine timing hooks, and a statement on availability of code, configurations and run logs; checked Sections 3.2, 3.3, 5 and 10, the reference list and the front matter
**Why it matters**: The paper's contribution is the measurement. Tokens written drive 86% of agent GPU time and depend directly on the prompt; the within-pass breakdown depends on the hooks. Without them the agent runs cannot be repeated even approximately, and the breakdown cannot be audited. The pinned versions (S7) make the engine side reproducible, which makes the missing agent side the binding gap.
**Suggestion**: Minimum: add the prompt, the action schema and the sub-agent protocol as an appendix, and state whether code, instrumentation and per-pass logs will be released. Stronger: release the per-pass and per-reply logs for the reported runs so that the breakdown and the model fit can be recomputed by others.
**Severity**: Major
**Confidence**: 4 — core expertise: reproducibility of engine-level measurements

### W6: The within-pass attribution rule depends on unreported constants and is not tested for sensitivity

**Problem**: The split of a pass among its requests uses a fixed cost and a per-writer cost. Neither value is reported, nor how it was obtained, nor what share of GPU time falls in passes that both read input and write tokens, where the rule matters. Section 5.5 uses a different treatment of the same mixed passes for the estimate (a per-token charge instead of the remainder), and the two are not reconciled. The overhead of the timing itself is not reported.
**Evidence Anchor**: text: §3.3 "each request takes an equal share of the pass's fixed cost, a request that writes a token adds its own cost"
**Why it matters**: The 66 to 74% and 14% figures are attributed quantities, not directly timed ones. My check suggests the conclusion is robust: reasoning takes 77 to 86% of decoding time against 80 to 86% of written tokens, so the split inside decoding is insensitive to the rule; and reading input at the scan's rate would cost 2.1 to 2.3 s instead of the reported 3.3 to 3.8 s (derived quantity 4), so a different rule moves the reading share by a few points at most. The manuscript should show this itself.
**Suggestion**: Report the share of GPU time in read-only, write-only and mixed passes, state the constants used by the rule and their source, and give the breakdown under one alternative rule (for example, mixed passes split in proportion to tokens). State the measured slowdown from the timing hooks.
**Severity**: Minor
**Confidence**: 4 — core expertise: attribution of shared pass time

### W7: Development and evaluation data are not shown to be separate

**Problem**: The manuscript does not say on which queries the agent prompt, the stopping limits (250 replies, 220,000 tokens), the concurrency, or the choice of JEV-9B among the decision models named in Section 1 were settled, nor whether JEV-9B's training data overlaps QUEST or CRUMB.
**Evidence Anchor**: absence: Sections 3 and 4.1 — expected a statement of which queries were used to develop the agent prompt, the stopping limits and the choice of decision model, and whether JEV-9B's training data overlaps the benchmark; checked Sections 3.1, 3.2, 3.3, 4.1, 7 and 10
**Why it matters**: Tuning on the 100 reported queries would bias agent recall upward, and a training overlap would bias the JEV scan upward. The 0.5 cutoff is a default and the Qwen scan, which has no task training, reproduces the picture (67.9% recall; 48.3 to 63.7% at matched counts), so the core comparison is protected on the scan side. The agent side has no such control.
**Suggestion**: State the development set and what was fixed before the 100 queries were run. If any choice was made on the reported queries, say which, and report a result on queries not used for it. This finding would rise in importance if the answer is that the reported queries were used.
**Severity**: Minor
**Confidence**: 3 — general evaluation-design standards; outcome depends on facts not in the manuscript

### W8: The construction of the query set and the collection is under-specified

**Problem**: The rule that picked 100 film and book queries out of 423 is not given (random, filtered by domain, filtered by match count). The 9,181 non-match articles are described as mostly random, without saying what the remainder is or giving a seed.
**Evidence Anchor**: text: §3.1 "most of them drawn at random from articles that are not listed matches of any CRUMB query"
**Why it matters**: Distractors drawn at random from all of Wikipedia are mostly unrelated to films and books. That makes pattern search easier and shortens `grep` output relative to a collection of near-misses, which bears on the Shell agent's context cost and on every agent's recall. The manuscript says the collection is enriched in matches but not what the distractor mix does to the agents.
**Suggestion**: State the query selection rule, the composition of the non-random remainder and the sampling seed. If feasible, report one agent on a collection whose distractors come from the same categories as the queries.
**Severity**: Minor
**Confidence**: 3 — sampling design is core; benchmark conventions are a stated blind spot

### W9: The mean answer count that carries the matched-count narrative is set by two queries

**Problem**: The text explains the scan's lead by about 29 more answers per query and about four times as many answers. Two queries supply 2,125 of the scan's 3,750 answers. Without them the scan's mean is (3,750 - 2,125) / 98 = 16.6 per query, about twice the Vector agent's 8.75, and the scan's median is 8. Two queries can move a 100-query mean recall by at most 2 points, so the 9.8-point drop under the cut (72.1 to 62.3) arises on the other queries, where the excess is far smaller.
**Evidence Anchor**: text: §7 "JEV's two largest queries return 1,328 and 797 answers, 57% of all its answers"
**Why it matters**: The conclusion (the lead sits in answers beyond the agent's count) stands, but the size of the extra answer list needed to obtain it is overstated by the mean, and no agent median is given for comparison.
**Suggestion**: Report median answer counts for all plans, the distribution of the per-query difference in count, and scan recall as a function of the number of answers kept.
**Severity**: Minor
**Confidence**: 4 — descriptive-statistics reporting

### W10: The framing question asks when a scan wins, and the design gives one point

**Problem**: The introduction poses a when-question. The runs cover one collection size, and the crossover near 1,000 articles is an extrapolation of the scan's cost alone, with the agent's cost and both plans' recall at that size unmeasured. The manuscript says so in Section 7.
**Evidence Anchor**: text: §1 "we ask when scanning with a decision model beats agentic search on cost and recall"
**Why it matters**: RQ1 to RQ3 are answered by the design; the framing question is not. Because the limits are stated, no core claim is affected.
**Suggestion**: Either reword the framing question to match RQ1 to RQ3, or add agent runs at one smaller and one larger collection.
**Severity**: Minor
**Confidence**: 4 — research-question and design alignment

### W11: The stated limits omit the single model and the single agent design

**Problem**: The limitations name recall, one collection and one GPU under the tested schedules. They do not name the single agent model (one 9B reasoning model with reasoning on, sampled at temperature 1.0), nor the single prompt, action set and stopping limits. The takeaways of Sections 5 and 10 are phrased for agents in general.
**Evidence Anchor**: text: §10 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."
**Why it matters**: The reasoning share and the tokens written per query are properties of this model and prompt. A model that reasons less, or a different stopping rule, would change the decoding share and the cost ratio.
**Suggestion**: Add the model and agent design to the stated limits and scope the general sentences in the takeaways accordingly.
**Severity**: Minor
**Confidence**: 4 — scope of inference

### Detailed Comments

#### Research Questions

RQ1 to RQ3 are clear and each maps to a section. RQ1's second half (how tools change the time) is where the evidence is thinnest (W2, W3).

#### Research Design

A fixed-workload comparison on one GPU with one factor varied among agents (S2) and a same-weights scan as control. The design supports the cost totals and the prefill-versus-decoding split. It does not separate tool from load (W3), and it holds each plan at one operating point (W4).

#### Sampling Strategy

One hundred queries, 10,000 articles including all 819 listed matches. Selection rules are incomplete (W8). No precision statement accompanies the choice of 100 queries (W1).

#### Data Collection

Per-pass timing with CUDA events, each pass counted once, tools timed from issue to output, index build reported apart (S1). The within-pass rule needs its constants and a sensitivity result (W6).

#### Analysis Methods

Descriptive throughout; no inferential test is used, and none is required if intervals are added (W1). The cost models are stated but not fitted or tested in the manuscript (W2).

#### Results Presentation

Complete and internally consistent (S5). Results that go against a simple story are shown: the Shell agent beats the scan at matched count by 0.6 points, grouping changes 9 of 100,000 decisions, and the index build cost is disclosed. I see no sign of selective reporting.

#### Reproducibility

Engine and model side pinned (S7); agent side and instrumentation missing (W5).

#### Methodological Fallacies Detected

- Explanation from counts alone: similar totals are said to be explained by a model whose term sizes are not shown (W2).
- Confounding: tool and realized concurrency vary together across the four runs (W3).
- Mean dominated by outliers: answer counts (W9).
- No ecological, survivorship or overfitting pattern was found. The two searches that hit the reply limit and the replies cut at the length limit are kept in the totals.

### Statistical Reporting Adequacy

Criterion: statistical_reporting_standards.md Sections 1 and 6, applied as a performance-measurement reviewer would. Judgement: PARTLY_MEETS.

| Item | State | Note |
|---|---|---|
| Descriptive statistics | PARTLY_COMPLETE | Means throughout; one median (scan answers); no dispersion for any per-query quantity (W1, W9) |
| Effect sizes | NOT_APPLICABLE | No test is run; differences are given in raw units, which is appropriate |
| Uncertainty | MISSING | No interval or spread for any stochastic result (W1) |
| Assumption checks | NOT_APPLICABLE | No parametric procedure is used |
| Precision justification | MISSING | Nothing relates 100 queries to the size of the differences interpreted (W1) |
| Missing data | PARTLY_COMPLETE | Limit-hitting searches and cut replies are counted and disclosed; failed or retried requests are not mentioned |
| Format and tables | COMPLETE | Units and denominators are stated in every caption |
| Red-flag follow-up | resolved | Text-against-table consistency checked in the Arithmetic Check; none found |

On recomputation receipts: the manuscript reports no test statistic, p value, degrees of freedom or standard deviation, so three of the four bounded procedures have nothing to act on. GRIM applies in form to the per-query means of integer counts printed in native units (Table 4 Answers; Table 2 Shell commands and Index searches). With 100 queries every value printed to one or two decimals is reachable, so these receipts can only come out consistent; they record that the check was attempted and carry no weight as evidence of correctness. Token rows of Table 2 are printed in thousands (rescaled, and far coarser than the attainable step), recall columns are means of per-query fractions with differing denominators, and prose values given with about carry no stated precision; none of these is given a receipt. The ordinary arithmetic is in the Arithmetic Check above, not in receipts.

### Questions for Authors

1. How many times was each agent run, with which seeds, and what is the spread across runs of recall, answer count, GPU-seconds and full-pass equivalents?
2. What are the fitted values for Equations 1 and 2 on each deployment, how many seconds does each term of Equation 3 contribute per agent, and what is the prediction error on a run not used for the fit? How do the prefill and decoding fixed costs compare on the same deployment?
3. Was the queue kept full for the whole of each agent run? What share of each run's GPU time fell after fewer than 12 searches remained, and what is the distribution of requests per writing pass for each agent?
4. On which queries were the prompt, the limits and the choice of JEV-9B settled, how were the 100 queries selected, and does JEV-9B's training data include QUEST or CRUMB material?
5. A design question at the edge of my remit: would a plan that retrieves the top k articles from the vector index and checks only those with the decision model sit between the two plans measured here, and was it considered?

### Minor Issues

- Section 5.2 says 4 to 7 index searches per query; Table 2 gives 4.5, 7.1 and 7.3.
- Table 3 prints 0.008 s for the Both agent's BM25 searches; 0.74 x 7.3 x 1.6 ms gives 0.0086 s. A rounding note would help.
- Section 6.2 gives the cache as about 3 million tokens; Section 3.3 gives 2.78 million for the agents' server. Say whether the scan server's cache differs.
- The Table 3 caption says 12 searches share the GPU; the limit is up to 12, and the printed totals imply 9.5 to 11.1 active on average.
- Section 7 says the JEV scan needs at least 7.1 hours; the measured wall time of each scan should be printed.
- With the 190 GPU-seconds of index build and about 2 for search embeddings, the Vector agent's total is about 2,704 GPU-seconds, the highest of the four instead of the second lowest. The exclusion is disclosed; a second bar or a note in Figure 1 would make it visible.
- Section 5.5 gives context means and full-pass equivalents for the indexed agents as ranges. Print the value for each agent, in Table 2.
- Figure 2 values should be available per agent in a table.

## Arithmetic Receipts

### AR1
procedure_id: grim
evidence_anchor: table: Table 4, JEV full scan row, Answers column
reported_inputs: mean answers per query 37.50, printed to two decimals; N = 100 queries; each per-query answer count is an integer between 0 and 10,000
assumptions: N = 100 because each run applies one plan to all 100 queries; the value is the unweighted mean stated in Section 3.3; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 37.50 x 100 = 3750, an integer, so 3750/100 = 37.50 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 3750/100 = 37.50
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at two decimals under every rounding rule considered
status: consistent
rounding_interval: [37.495, 37.505) half-up; [37.495, 37.505] half-even; [37.50, 37.51) truncation
nearest_achievable: 3749/100 = 37.49 below; 3750/100 = 37.50 exact; 3751/100 = 37.51 above

### AR2
procedure_id: grim
evidence_anchor: table: Table 4, Qwen full scan row, Answers column
reported_inputs: mean answers per query 16.73, printed to two decimals; N = 100 queries; each per-query answer count is an integer between 0 and 10,000
assumptions: N = 100 because each run applies one plan to all 100 queries; the value is the unweighted mean stated in Section 3.3; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 16.73 x 100 = 1673, an integer, so 1673/100 = 16.73 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 1673/100 = 16.73
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at two decimals under every rounding rule considered
status: consistent
rounding_interval: [16.725, 16.735) half-up; [16.725, 16.735] half-even; [16.73, 16.74) truncation
nearest_achievable: 1672/100 = 16.72 below; 1673/100 = 16.73 exact; 1674/100 = 16.74 above

### AR3
procedure_id: grim
evidence_anchor: table: Table 4, Shell agent row, Answers column
reported_inputs: mean answers per query 5.29, printed to two decimals; N = 100 queries; each per-query answer count is an integer between 0 and 10,000
assumptions: N = 100 because each run applies one plan to all 100 queries; the value is the unweighted mean stated in Section 3.3; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 5.29 x 100 = 529, an integer, so 529/100 = 5.29 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 529/100 = 5.29
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at two decimals under every rounding rule considered
status: consistent
rounding_interval: [5.285, 5.295) half-up; [5.285, 5.295] half-even; [5.29, 5.30) truncation
nearest_achievable: 528/100 = 5.28 below; 529/100 = 5.29 exact; 530/100 = 5.30 above

### AR4
procedure_id: grim
evidence_anchor: table: Table 4, BM25 agent row, Answers column
reported_inputs: mean answers per query 7.51, printed to two decimals; N = 100 queries; each per-query answer count is an integer between 0 and 10,000
assumptions: N = 100 because each run applies one plan to all 100 queries; the value is the unweighted mean stated in Section 3.3; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 7.51 x 100 = 751, an integer, so 751/100 = 7.51 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 751/100 = 7.51
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at two decimals under every rounding rule considered
status: consistent
rounding_interval: [7.505, 7.515) half-up; [7.505, 7.515] half-even; [7.51, 7.52) truncation
nearest_achievable: 750/100 = 7.50 below; 751/100 = 7.51 exact; 752/100 = 7.52 above

### AR5
procedure_id: grim
evidence_anchor: table: Table 4, Vector agent row, Answers column
reported_inputs: mean answers per query 8.75, printed to two decimals; N = 100 queries; each per-query answer count is an integer between 0 and 10,000
assumptions: N = 100 because each run applies one plan to all 100 queries; the value is the unweighted mean stated in Section 3.3; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 8.75 x 100 = 875, an integer, so 875/100 = 8.75 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 875/100 = 8.75
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at two decimals under every rounding rule considered
status: consistent
rounding_interval: [8.745, 8.755) half-up; [8.745, 8.755] half-even; [8.75, 8.76) truncation
nearest_achievable: 874/100 = 8.74 below; 875/100 = 8.75 exact; 876/100 = 8.76 above

### AR6
procedure_id: grim
evidence_anchor: table: Table 4, Both agent row, Answers column
reported_inputs: mean answers per query 8.50, printed to two decimals; N = 100 queries; each per-query answer count is an integer between 0 and 10,000
assumptions: N = 100 because each run applies one plan to all 100 queries; the value is the unweighted mean stated in Section 3.3; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 8.50 x 100 = 850, an integer, so 850/100 = 8.50 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 850/100 = 8.50
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at two decimals under every rounding rule considered
status: consistent
rounding_interval: [8.495, 8.505) half-up; [8.495, 8.505] half-even; [8.50, 8.51) truncation
nearest_achievable: 849/100 = 8.49 below; 850/100 = 8.50 exact; 851/100 = 8.51 above

### AR7
procedure_id: grim
evidence_anchor: table: Table 2, Shell commands row, Shell column
reported_inputs: shell commands per query 34.7, printed to one decimal; N = 100 queries; each per-query command count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 34.7 x 100 = 3470, an integer, so 3470/100 = 34.70 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 3470/100 = 34.70
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [34.65, 34.75) half-up; [34.65, 34.75] half-even; [34.7, 34.8) truncation
nearest_achievable: 3469/100 = 34.69 below; 3470/100 = 34.70 exact; 3471/100 = 34.71 above

### AR8
procedure_id: grim
evidence_anchor: table: Table 2, Shell commands row, BM25 column
reported_inputs: shell commands per query 38.2, printed to one decimal; N = 100 queries; each per-query command count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 38.2 x 100 = 3820, an integer, so 3820/100 = 38.20 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 3820/100 = 38.20
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [38.15, 38.25) half-up; [38.15, 38.25] half-even; [38.2, 38.3) truncation
nearest_achievable: 3819/100 = 38.19 below; 3820/100 = 38.20 exact; 3821/100 = 38.21 above

### AR9
procedure_id: grim
evidence_anchor: table: Table 2, Shell commands row, Vector column
reported_inputs: shell commands per query 34.4, printed to one decimal; N = 100 queries; each per-query command count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 34.4 x 100 = 3440, an integer, so 3440/100 = 34.40 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 3440/100 = 34.40
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [34.35, 34.45) half-up; [34.35, 34.45] half-even; [34.4, 34.5) truncation
nearest_achievable: 3439/100 = 34.39 below; 3440/100 = 34.40 exact; 3441/100 = 34.41 above

### AR10
procedure_id: grim
evidence_anchor: table: Table 2, Shell commands row, Both column
reported_inputs: shell commands per query 37.3, printed to one decimal; N = 100 queries; each per-query command count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 37.3 x 100 = 3730, an integer, so 3730/100 = 37.30 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 3730/100 = 37.30
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [37.25, 37.35) half-up; [37.25, 37.35] half-even; [37.3, 37.4) truncation
nearest_achievable: 3729/100 = 37.29 below; 3730/100 = 37.30 exact; 3731/100 = 37.31 above

### AR11
procedure_id: grim
evidence_anchor: table: Table 2, Index searches row, BM25 column
reported_inputs: index searches per query 7.1, printed to one decimal; N = 100 queries; each per-query search count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 7.1 x 100 = 710, an integer, so 710/100 = 7.10 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 710/100 = 7.10
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [7.05, 7.15) half-up; [7.05, 7.15] half-even; [7.1, 7.2) truncation
nearest_achievable: 709/100 = 7.09 below; 710/100 = 7.10 exact; 711/100 = 7.11 above

### AR12
procedure_id: grim
evidence_anchor: table: Table 2, Index searches row, Vector column
reported_inputs: index searches per query 4.5, printed to one decimal; N = 100 queries; each per-query search count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 4.5 x 100 = 450, an integer, so 450/100 = 4.50 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 450/100 = 4.50
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [4.45, 4.55) half-up; [4.45, 4.55] half-even; [4.5, 4.6) truncation
nearest_achievable: 449/100 = 4.49 below; 450/100 = 4.50 exact; 451/100 = 4.51 above

### AR13
procedure_id: grim
evidence_anchor: table: Table 2, Index searches row, Both column
reported_inputs: index searches per query 7.3, printed to one decimal; N = 100 queries; each per-query search count is an integer between 0 and 250
assumptions: per query is read as the total over the 100 queries divided by 100, per the Table 2 note; N = 100 because each run applies one plan to all 100 queries; counts are integers; no rounding rule is stated, so the check is made under half-up, half-even and truncation
derivation: attainable means are k/100 for integer k; 7.3 x 100 = 730, an integer, so 730/100 = 7.30 is attainable and equals the printed value, which lies in the rounding interval under all three rules
derived_value_or_range: attainable set k/100; 730/100 = 7.30
comparison_rule: consistent if at least one k/100 lies in the rounding interval of the printed value at one decimal under every rounding rule considered
status: consistent
rounding_interval: [7.25, 7.35) half-up; [7.25, 7.35] half-even; [7.3, 7.4) truncation
nearest_achievable: 729/100 = 7.29 below; 730/100 = 7.30 exact; 731/100 = 7.31 above
