# Review Letter

Manuscript: ThinkFast, QueryFaster: Characterizing the Cost–Recall Trade-offs of Agentic Search and Exhaustive Semantic Scans. Review round 1, 2026-12-05. No target venue was configured, so this letter makes no claim about fit to any venue.

## Decision

Major revision. Three core criteria were judged not yet met, each in a way the reviewers call repairable. The agent results come from sampled decoding and carry no measure of uncertainty. The paper's position in the field leaves out the plan that sits between its two plans, together with three bodies of prior work. The claim that the cost model explains the agents' similar GPU time has no reported measurement behind it. No reviewer found a fatal flaw and the Devil's Advocate raised no rejection-level issue; every reviewer who withheld a pass says the gap can be closed by narrowing sentences or by analysing logs, scores and indexes you already hold.

## Strengths

- The equal-answer-count control tests the paper's own headline result instead of leaving it unexamined. All four scoring reviewers and the Devil's Advocate note this.
- Untested points and limits are stated next to the claims they limit, for example the unmerged adapter in §4.2 and the grouped full scan that was not run in §7.
- The reported numbers reconcile across text, tables and figures. The methodology reviewer recomputed about forty sums, ratios, shares and rates by hand and found no inconsistency.
- The cost measure has a defined boundary and is kept apart from elapsed time, tool time and index-build time.
- The four agents differ in one factor only, and recall is scoped to listed matches throughout.
- The finding that tool run time is negligible, while tool output keeps costing decoding time for the rest of a search, is usable by an operator as it stands.

## Required Changes

**Scope of the claims**

1. [Abstract; Section 5 takeaway; §10] The stated limits read “Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules.” They do not name the single 9B reasoning model with reasoning always on, or the single prompt, action set and stopping limits, while the abstract, the takeaways and the conclusion speak of agents in general. Add the agent model, the reasoning setting and the agent design to the limits, and word the general sentences about agents for the tested configuration. A second configuration (another model, or reasoning turned off) is a stronger option and is your choice.
2. [Abstract; §7 takeaway; §10] The one-tenth cost ratio compares an ungrouped scan, which §6.4 calls the scan at its most expensive, with agents whose decoding passes are shared by up to 12 concurrent searches. Sensitivity is explored for the scan side only, and the abstract gives the ratio without the condition. State the load and schedule condition with the ratio wherever it appears (12 concurrent searches on one dedicated GPU, ungrouped scan, vector index build excluded), and give the agent's cost at another concurrency level, measured or from the fitted agent cost equation. Running one agent at lower concurrency, including a single search, is the stronger option.

**The cost model and what it explains**

3. [§5.5; Abstract; §8] Section 5.5 says “The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients.” Equations 1 to 3 have no reported fit, no comparison of estimate against measured time and no error. The counts show one term falling and two rising; whether they cancel depends on term sizes that are not given. Fit the per-pass decoding equation on the pass data and report, for each agent, the seconds each term of the agent equation contributes beside the measured total, with the residual; report all pass-size bins for the scan equation. The reviewers say this can be done without printing coefficient values. Stronger options: fit on one agent and predict the other three, predict the grouped scans from the ungrouped fit, or test on queries not used for the fit. Two reviewers offer rewording the explanation claim as a fallback; the other two do not, so whether rewording alone is enough would be judged at re-review.
4. [§5.5; §8, RQ1 item] The indexed agents' higher fixed cost is attributed to their tools, partly through the sentence that “a search that waits for a command takes no part in the passes and leaves their fixed cost to fewer requests”. The methodology reviewer's arithmetic on the printed values does not support this: the Vector agent has the least shell time yet shares each pass with fewer requests than the Shell agent, and shell waiting accounts for under a third of the reduced sharing for the agent with the most full-pass equivalents. Tool choice and realized concurrency vary together across the four runs. Report, for each agent, the distribution of requests per writing pass and the full-pass equivalents over the steady part of the run only (all 12 slots occupied), and restate the fixed-cost comparison on that basis. Stronger: rerun with the queue kept full, or replay logged requests at fixed concurrency.

**Uncertainty in the agent results**

5. [§3.3; §5.2; §7; Tables 2 to 4] The agents sample at temperature 1.0, and one value per agent is reported for recall, answer count, GPU-seconds and the counts of Table 2 and §5.5, with no number of runs, spread, seed or interval. Gaps of 0.6 to 5.4 recall points and a range of 24.0 to 27.0 GPU-seconds are then interpreted. The ten-fold cost gap does not depend on this. Report an interval over the 100 queries (for example a paired bootstrap) for every interpreted recall and matched-count difference, from the per-query results you hold, and state how many times each agent was run. Stronger: run each agent several times with different seeds and report the spread.

**The missing plan and the paper's place in the literature**

6. [§2 or §3.2; Table 1; §9] The study compares checking every article with checking what an agent chooses to read. The plan that applies the decision model only to an index's top results is not among the plans, no reason is given, and §9 mentions rerankers in one clause and cascades not at all. Three reviewers raise this. Either state the two-plan scope as a limitation with its reason, say what the present results do and do not imply about that plan, and discuss the retrieve-then-decide and cascade literature in §9; or add the plan to Tables 1 and 4 at a few candidate counts, which the reviewers note can be computed from the existing indexes, scan scores and per-article rate.
7. [§6; §9] Ordering the requests of an analytic LLM workload so that they share a cached prefix is a published optimisation, and neither §6 nor §9 discusses it. Relate the grouping result to that work and state what your measurement adds, for example the block-boundary effect and the 100,000-pair measurement. The domain reviewer names Liu et al. (2024), Optimizing LLM Queries in Relational Workloads, and notes that the planner-and-engine source already in your reference list is cited only for hardware limits.
8. [§1; §9] The gap sentence “These systems estimate cost from model calls and tokens.” follows a list that includes systems that do not estimate cost, and it is too general for the query processors it does describe, since work exists that plans LLM queries with the engine's cache in view. Restrict the sentence, and its parallel in §1, to the systems it describes, and name engine-aware query optimisation as the nearest earlier work.
9. [§1 or §4.1] Reading a two-label probability from the first output token is the technique of monoT5 and of BERT cross-encoders before it. The manuscript introduces decision models through model cards and an API document and cites monoT5 only as a reranker. Say that a decision model is a pointwise relevance classifier in the cross-encoder line, cite an archival source, and say what, if anything, differs.
10. [§9; §5.1] Finding every relevant document is a studied problem with its own work on when to stop if the number of matches is unknown, which is the situation §5.1 describes. None of it is cited. Add a short paragraph to §9 on high-recall retrieval and the stopping decision; the domain reviewer suggests Cormack and Grossman (2014) as a starting point.

**Reproducibility**

11. [end matter or §3.3] The manuscript does not say whether the harness, the engine timing hooks, the configurations, the per-pass timings and run logs, the agent transcripts or the collection's article list are available. Add an availability statement that covers them. Releasing the logs and the timing hook is the stronger option.
12. [§3.2] Handing a task to a sub-agent is one of the five actions and sub-agent tokens are in the cost totals, but the manuscript does not say what a sub-agent starts with, which tools it has, what it returns, whether its conversation counts toward the 220,000-token limit, or whether it can delegate further. Describe the mechanism and its limits in two or three sentences.
13. [§3.2; §7; new appendix or cited artifact] The agent's system prompt, the action schema enforced by structured output, the tool-output formats and the scheduling client are not given. Tokens written drive most of an agent's GPU time and depend on the prompt, and the answer counts that carry the §7 explanation are governed largely by the instructions. Provide the full agent and sub-agent prompts, the action schema and the tool-output formats, and say in §7 what the agent is told about completeness and about finishing.

## Suggested Changes

14. [§1 ¶4; Abstract; §7] The framing question asks when a scan beats agentic search, but the study answers at one collection size, and the cost ratio would be a different number at any other size. Restate the question to match RQ1 to RQ3 or add collection sizes; attach the collection size to the ratio wherever it appears; add the scan's cost at the benchmark's full size and say that the direction of change of agent cost and recall with size is not known.
15. [§10] The limits have no dedicated section and omit the engine version and the fact that the scan model shares the agents' base model. Collect every limit in one limitations or threats section.
16. [§3.1] The rule that selected the 100 queries from 423 is not given, and the fill is described only as “most of them drawn at random from articles that are not listed matches of any CRUMB query”. State the selection rule, the composition of the part of the fill that was not drawn at random, and the sampling seed.
17. [§9] Positioning against the closest cited work is one sentence per group. Replace the one-sentence contrasts with a direct comparison against the closest cited works, including the planner-and-engine source now cited only in §4.2; a small comparison table would do.
18. [§5.5; Equations 2 and 3] The reviewers disagree on whether fitted coefficient values must be printed. The perspective reviewer holds that a planner can use a cost model only with numbers and an error bound; the journal-fit and methodology reviewers accept withholding the values provided the model is validated (item 3). The panel did not resolve this and leaves it to you: either report the values for the tested deployment as an example, or say they are withheld and describe the measurement a reader needs to fit them on another deployment.
19. [§7; Table 4] Recall on listed matches is the only quality measure, and of the scan's extra answers the manuscript says “we cannot say how many of these additional answers are correct”. Three reviewers raise this. Report precision and F1 against listed matches for every plan, labelled as lower bounds, and the share of each plan's answers that are unlisted. Stronger: judge a stratified sample of unlisted answers per plan and show the two largest queries separately.
20. [Abstract; §8, RQ3 item] The abstract and the summary state the answer-count explanation more firmly than §7 does, and the wording reads as a cause. Carry the hedge and a clause on unjudged answers from §7 into both, and word the lead as confined to the answers beyond the agent's count. The Devil's Advocate asks that both readings of the equal-count result be stated.
21. [§5.2; Table 2] Several per-agent statistics in §5.2 (replies per query, command mix, results per index search, BM25 share, sub-agent use, reasoning share) appear only in prose although the paragraph points to Table 2. Put them in Table 2 or a second small table.
22. [Table 4] The header of the same-count column reads as if the number belonged to the agent in that row. Rename the column so the plan is in the header, and add the Qwen scan equivalent as a column.
23. [§8, RQ2 item; §6 takeaway] The summary item and the takeaway drop the conditions of the grouping measurement. Add the 1,000-article sample condition, as the abstract already does.
24. [title block] The author block has no affiliations and there are no keywords. Complete both.
25. [§3.3; Figure 2] The rule that splits a pass among its requests uses constants that are not reported and is not tested for sensitivity. Report the share of GPU time in read-only, write-only and mixed passes, the constants of the rule and their source, the breakdown under one alternative rule, and the slowdown from the timing hooks; reconcile the rule with the treatment of mixed passes in §5.5.
26. [§3.2; §3.3; §4.1] The queries on which the prompt, the limits, the concurrency and the choice of JEV-9B were settled are not stated, and JEV-9B's training data is not described. State the development set and what was fixed before the 100 queries were run, and say whether JEV-9B's training data overlaps QUEST or CRUMB.
27. [§7; §10] The collection-size caveat covers cost but not recall, and the fill may affect the agents and the scan differently, since a scan's recall does not depend on the fill and an agent's does. Add recall to the caveat and say what the fill does to the agents. One agent run on a collection with a different fill is optional.
28. [§7; Table 4] The mean answer count that carries the matched-count narrative is set by two queries. Report median answer counts for all plans and the distribution of the per-query difference in count; the Devil's Advocate adds the comparison without the two largest queries.
29. [§7; Table 4] The same-count comparison leaves cases undefined (an agent that returns no answers, or more than the scan scored at 0.5 or above) and has no cut that is independent of a plan's output. Define the edge cases and add one such cut, for example each query's number of listed matches.
30. [§4.1 or §7] The reported scan recall is one point on a curve whose cost is constant. Report recall on listed matches against answers per query for both scans from the scores you hold, marking the 0.5 point, with mean and median answer count at several cutoffs.
31. [References] Several non-archival sources are not pinned. Give a revision and access date for every model card, explain the archived-model-name note in the JEV-9B entry, and add an archived copy for the blog post and the API document.
32. [§7] Throughput, per-query waiting time and the multi-GPU case are left for the reader to derive. Add a short table of throughput and per-query waiting time for each plan, and note the multi-GPU case.
33. [§5.5 or §9] The claim that estimates from calls and tokens do not answer the question is argued and not quantified. From the recorded counts, compute a call-and-token estimate with separate rates for computed input, cached input and written tokens, and report its error against measured GPU time per plan beside the error of the paper's own equations.
34. [§10] Transfer from public Wikipedia film and book articles is not discussed. Name the properties of the collection that limit transfer: public Wikipedia, film and book topics, and articles of about 800 tokens that fit in one request.
35. [§10] The conclusion names cost levers for an agent without saying what they do to recall. State that the effect of each lever on recall was not measured, or add a run with a reasoning limit.
36. [§3.3] GPU memory held by each plan is not compared. Report the memory given to each scan server and the peak cache use of each plan, and say whether scans and agents could run on the same card together.
37. [§3.2; §10] The operating cost of giving a model a shell is outside every measure. Add one sentence in §3.2 on how shell commands were confined and one in §10 noting that the comparison leaves this cost out.
38. [§3.3; §4.1] Some serving and modelling terms have no gloss for a reader from an adjacent field. Add a clause at first use for CUDA events, structured output, softmax and log-probability, calibrated temperature, top-p and top-k, and requests in flight; use a different word for an agent's run on a query than for one index lookup.
39. [Figure 1; Table 3] Agent cost and elapsed time have no spread across queries. Report the median and an upper percentile of GPU-seconds and elapsed time per query for each agent.

## Questions for the Authors

- Were any queries excluded after results were seen?
- Do agent runs exist at another collection size, even on the 1,000-article sample of §6? If so, how do agent GPU time and recall change there?
- Which two queries return 1,328 and 797 answers from the JEV scan?
- Of the listed matches that neither scan returns, how many are supported by the article text?
- How do the fixed costs of a prefill pass and of a decoding pass compare on the same deployment?

## Appendix

### How This Review Was Run

This is an AI-simulated review. Five role-separated reviewer seats ran: a Journal-Fit Reviewer, a methodology reviewer, a domain reviewer, a perspective reviewer, and a Devil's Advocate. Each seat first committed its scoring criteria without seeing the paper, then reviewed the paper against those criteria. A separate editorial synthesis combined the five reports, and the decision follows mechanically from the seats' scores under a fixed rule set; a checker recomputed that arithmetic and it passed.

All five seats ran on one model family from one provider, so their errors may be correlated; separate roles do not remove that risk. Each seat ran in its own context. Whether each seat was blind to the others' output is recorded as unknown: no seat was given another seat's report and each was told not to open the others' files, but the files sat on the same disk and nothing prevented it.

This letter is for reading. A re-review or the revision coach takes the decision package, not this letter.

### Limits of This Review

- It is AI-simulated and it is not calibrated against human reviewers.
- The whole manuscript was read: abstract, sections 1 to 10, the four tables, the three equations, the four figures and the reference list. The reviewers worked from a plain-text reading copy converted from the LaTeX source, in which each figure appears as its caption and its plotted values.
- No reviewer used the web. Sources from 2026 that a reviewer did not recognise (model cards, the API document, the engine documentation, the blog post, recent preprints) were treated as unverified, not as wrong.
- The session restarted while the five paper-visible reviews were running. Each seat resumed in its own saved context and no seat was replaced.
- Each seat ran the structural format checker on its own draft before committing. That checker reads grammar only, never the substance of a review.

### Reviewer Summaries

- **Journal-Fit Reviewer.** An honest, clearly organised measurement study whose contribution is not yet established: one operating point, recall as the only quality measure, no intermediate plan, a cost model with no reported fit, and one-sentence positioning. The gaps are repairable and the writing needs little work.
- **Methodology reviewer.** The measurement is carefully bounded, and the ten-fold cost gap and the split between prefill and decoding are well supported for the tested condition. Agent numbers have no variance estimate and the cost model is never compared with measured time; both are repairable largely from logs you hold.
- **Domain reviewer.** No factual error was found, but the study's position in the field is drawn incorrectly because the retrieve-then-decide plan and three bodies of prior work are missing. Precision, collection construction and the agents' instructions limit what the recall comparison supports.
- **Perspective reviewer.** The paper is easy to follow for an outside reader and several results are directly usable by an operator. It is less useful as a basis for a choice: the ratio holds at full agent load, the agent cost model cannot be applied as given, the extra answers are of unknown value, and the plan in between is missing.
- **Devil's Advocate.** No rejection-level challenge. Its four major challenges argue that the comparative result is a property of the chosen operating point (collection size, 12 concurrent searches, reasoning enabled) and that the cost model, the one instrument that would let a reader move off that point, is not shown to fit.

### Advisory Checks

These checks do not change the decision, and nothing above comes from them.

- **Suggested-reference check.** All 11 works the domain and perspective reviewers suggested were found in a bibliographic index. Found means a record with that title or identifier exists; it does not show the work supports the recommendation.
- **Reviewer claim check.** A separate judge compared all 53 reviewer findings with the manuscript and marked 2 as contradicted by it: one finding of the perspective reviewer on token-count estimates, and one finding of the methodology reviewer on how the collection was built. The decision package lists both with the manuscript sentences the judge cites; read them before acting on those two findings.
- **Acronym check.** The script flagged 22 acronyms or names as not defined at first use in the body or the abstract, among them GPU, vLLM, CRUMB, JEV and BM25. Many are proper names; the list is in the decision package.

### Item Map

| Item | Record ref |
|------|------------|
| 1 | R1 |
| 2 | R8 |
| 3 | R2 |
| 4 | R7 |
| 5 | R4 |
| 6 | R3 |
| 7 | R10 |
| 8 | R11 |
| 9 | R12 |
| 10 | R13 |
| 11 | R5 |
| 12 | R6 |
| 13 | R9 |
| 14 | S1 |
| 15 | S2 |
| 16 | S3 |
| 17 | S4 |
| 18 | S5 |
| 19 | S6 |
| 20 | S7 |
| 21 | S8 |
| 22 | S9 |
| 23 | S10 |
| 24 | S11 |
| 25 | S12 |
| 26 | S13 |
| 27 | S14 |
| 28 | S15 |
| 29 | S16 |
| 30 | S17 |
| 31 | S18 |
| 32 | S19 |
| 33 | S20 |
| 34 | S21 |
| 35 | S22 |
| 36 | S23 |
| 37 | S24 |
| 38 | S25 |
| 39 | S26 |
