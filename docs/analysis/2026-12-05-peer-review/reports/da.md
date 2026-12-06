contract_role: da
## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: block
trigger: "A claim in the abstract or conclusion has no reported measurement that supports it"
block_class: repairable

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

### Calibration Status

`NOT_CALIBRATED`

### Basis for the D3 score

No single finding below is rejection-level, so the CRITICAL table is empty. The block is the joint effect of four Major findings, each of which touches a sentence of the abstract. The clause of my Phase 1 plan that I bind to is the cost-model sentence: the abstract, Section 5.5 and Section 8 say the model explains why the four agents use similar GPU time, and the manuscript reports the size of no term of that model and no comparison of its estimates with measured time. The other three Major rows are a comparison read in one direction only, a cost ratio that holds for a workload the manuscript does not name, and a contrast between the plans that rests on one agent configuration. I class the block as repairable because every row can be closed by narrowing a sentence or by analysing logs and outputs the authors already hold. None needs a new thesis.

### What the manuscript does well

These are stated because they bear on how hard the challenges below can be pushed.

- The body is candid about several limits that cut against its own headline. Section 6 says the comparison shows the scan at its most expensive, Section 7 says no grouped full scan and no agent run at another collection size was made, and Section 4.2 says the adapter explanation was not tested. Anchor: `text: Section 7 "We did not run a grouped full scan."`
- The equal-answer-count column is a control the authors ran against their own favourable reading of the scan. Most comparisons of this kind stop at raw recall. Anchor: `table: Table 4, Same count column`
- The reported figures agree with each other where I recomputed them. 8.4 million tokens at 30.5 microseconds gives about 256 seconds against 25,543/100; the four columns of Table 3 sum to their totals; 37.50 minus 8.75 gives the 29 extra answers; 72.1 minus 59.6 gives 12.5; the two largest JEV queries hold 2,125 of 3,750 answers, which is 57%. Anchor: `table: Table 3, Total row`

### Strongest counter-argument

A scholar holding the opposite view would say that the comparative result is a property of the operating point the authors chose, and that the manuscript's own equations show it.

Scan cost is proportional to the number of articles, so the tenfold ratio is set by the choice of 10,000 articles; the manuscript itself puts parity near 1,000. Agent cost contains a fixed charge per pass divided by the number of requests sharing the pass, so the agent's 25 GPU-seconds is set by the choice of 12 concurrent searches. The Shell agent writes 18,300 tokens per query and pays for the equivalent of 1,878 full passes; answered alone it would pay for 18,300. The agent's decoding share is set by the choice to enable reasoning: 80 to 86% of written tokens are reasoning, and Figure 2 shows that without the reasoning segment the remaining writing (2.9 to 4.1 GPU-seconds) is about the size of reading (3.3 to 3.8). On recall, the equal-count comparison fixes the scan's list length to a number the agent produced, so the scan inherits every query on which the agent returned too little.

What remains general is the sentence that cost follows the kind of work given to the GPU. That sentence is close to a restatement of how prefill and decoding behave, which the manuscript attributes to prior work. The claims that go beyond it are the ones this review finds under-supported: that a three-term model explains the agents' similar totals, and that the scan's lead comes from longer lists. The one instrument that would let a reader move off the tested point is the cost model, and the manuscript neither shows that it fits nor reports the size of its terms.

If this counter-argument held in full, the manuscript would still have value as a carefully instrumented single point: the engine-level split of agent time and the tool timings stand on their own.

### Ignored alternative explanations and paths

1. The agent returns too few answers, as opposed to the scan returning too many. The collection holds 819 listed matches for 100 queries, at least 8.2 per query on average, and the agents return 5.29 to 8.75. A list cut to the agent's length cannot hold more matches than that length, so on every query where the agent returned fewer answers than there are listed matches the cut scan's recall is capped below 100% whatever its ranking. The same Table 4 numbers therefore also read as: the scan ranks at least as well as three of the four agents select, and the agents lose about ten points because they stop short. The manuscript presents only the first reading (row M2).

2. The two outlier queries do not carry the recall gap. Recall is averaged over queries with equal weight, so one query moves the average by at most one point. The two queries with 1,328 and 797 answers hold 57% of the scan's answers and can account for at most 2 of the 9.8 points the scan loses when cut to the Vector agent's counts. The other 98 queries average about 16.6 scan answers with a median of 8. The mean of 29 extra answers per query therefore describes mostly two queries, and the recall difference must come from somewhere the manuscript does not show (row M2).

3. Pass sharing may reflect the run's schedule as well as the tools. Section 5.5 attributes the indexed agents' higher fixed cost partly to shell waiting. By Table 3, shell commands take 10.5% of elapsed time for the BM25 agent, 5.8% for Both and 4.3% for Shell. If waiting in the shell were the only channel, sharing would fall by about 7% and 2%. The reported counts need more: full-pass equivalents rise by up to 54% while tokens written rise by at most 19%, so at least one agent pays roughly 29 to 34% more fixed cost per written token. A closed batch of 100 queries run 12 at a time ends with a tail in which few searches remain, and 2 of the 400 searches ran to the 250-reply limit. Tokens written in that tail are charged nearly a full pass each. The manuscript does not say how much of each agent's fixed cost falls in the tail (listed under Minor issues).

4. A third plan sits between the two compared: rank with the index, then run the decision model on the top-ranked articles only. The equal-count analysis already treats scan scores as a ranking, and the vector index is already built for 190 GPU-seconds. The manuscript frames the choice as binary and does not say why the intermediate plan is out of scope (listed under Minor issues).

### Missing stakeholder perspectives

Listed only; what each would argue is outside this seat.

- A user or operator with one query, or a few at a time, who cannot fill 12 concurrent searches or amortise an index over 100 queries.
- The person who must read the answers, including the 1,328 and 797 returned for two queries, with no precision figure.
- An operator with a latency target, given that grouping holds queries back and an agent search takes 252 to 287 seconds of elapsed time at the tested load.
- An operator whose collection is far larger than 10,000 articles or changes often enough that the index must be rebuilt.

### Unexamined premise

Two premises sit under the whole comparison and are not captured by a single section of the manuscript. Both are entered in the MAJOR table.

- A search agent is taken to be a reasoning-enabled model. The contrast that organises the paper, that a scan reads and an agent writes, is measured only in that configuration (row M4).
- The workload is taken to supply many queries over one collection at the same time. The agent's low cost depends on it, and the scan is compared without the equivalent benefit (row M3).

### Minor issues

Each item gives a typed anchor and a confidence. None changes a core claim.

- Sharing mechanism. The shell-waiting account of the indexed agents' fixed cost is hedged in the text but is quantitatively too small on the manuscript's own Table 3, as worked through in alternative 3 above. Splitting each agent's full-pass equivalents into the part of the run with 12 searches active and the tail would settle it. Anchor: `text: Section 5.5 "This is consistent with their shell time, the longest of the four agents"`. Confidence: 3, inference from reported aggregates; the manuscript does not say which agent holds which end of the reported ranges.
- Enriched collection. The 819 listed matches are 8.2% of the 10,000 articles and 0.25% of the 325,505 in the source collection, an enrichment of about 33 times. The manuscript notes the enrichment and does not say which way it moves each plan. A scan decides article by article, so its recall does not depend on match density; an agent's searches return a higher share of matches when matches are dense. The closing limitation mentions agent cost on larger collections and is silent on agent recall. Anchor: `text: Section 3.1 "the collection holds more known matches than a random sample of the same size would"`. Confidence: 4, arithmetic from reported counts; the direction of the effect on agents is my inference.
- Run-to-run variability. The agents sample at temperature 1.0, and Section 3.2 and the count of 400 searches imply one run per agent. Several statements rest on gaps of a few points or a few percent: the 2.7-point equal-count gap, BM25 against Shell recall, and the 24.0 to 27.0 GPU-second spread. No measure of per-query or run-to-run spread is given. [FIELD-NORM UNVERIFIED]: I cannot cite an external standard for this subfield that requires repeated runs, so this stays below Major. Anchor: `absence: Sections 3.3 and 7 — expected a measure of per-query or run-to-run variability for agent recall and GPU time; checked Sections 3.2, 3.3, 5.2, 5.5, 7, 8, 10, Tables 2 to 4, Figures 1 to 4`. Confidence: 3, general inference standard applied from an adjacent seat.
- Ceiling of the grouping saving. With one 576-token block reusable from a prompt that averages 839 to 872 tokens, the cache can supply about two-thirds of a repeated prompt, so the reported 67.5% and the factor of three are close to a ceiling set by the block size and the article lengths of this collection. The Section 6 takeaway states the factor without that dependence, and the manuscript does not say whether the block size is a setting. Anchor: `text: Section 6.1 "It stores a prompt in blocks of 576 tokens and reuses only complete blocks."`. Confidence: 3, arithmetic from reported values; I could not check the engine's block size against its documentation.
- Question asked against answer given. The introduction asks when a scan beats an agent. The manuscript answers at one collection size and one load, and the only condition it offers, parity near 1,000 articles, is an extrapolation that it qualifies itself. The research questions are worded more modestly than this sentence, and the sentence could be brought into line with them. Anchor: `text: Section 1 "In this work we ask when scanning with a decision model beats agentic search on cost and recall"`. Confidence: 4, direct comparison of the stated question with Sections 7 and 10.
- Intermediate plan not discussed. See alternative 4 above. [FIELD-NORM UNVERIFIED]: whether a measurement study of two plans is expected to include a retrieve-then-decide baseline is a field expectation I cannot ground in an external source, so this stays below Major. Anchor: `text: Section 2 "We compare two plans."`. Confidence: 3, argument from the manuscript's own components.

### Observations (non-defects)

- At the agents' answer counts the Qwen scan finds 48.3 to 63.7% and the JEV scan 48.1 to 62.3%, and the Qwen scan uses about 21% less GPU time. On this evidence the purpose-built decision model is ahead only through its longer lists. The manuscript does not claim otherwise, but the abstract leads with JEV.
- At the tested load an agent search takes 252 to 287 seconds of elapsed time and one JEV scan of one query takes about 255 GPU-seconds. Per query the wait is about the same; the plans differ in how many queries proceed at once.
- For a single query on a collection with no index yet, the Vector agent's GPU cost by the manuscript's figures is 190 for the index plus about 25 for the search, against 203 to 255 for one scan. This is a consequence of row M3, not a separate defect.
- The central sentence of the conclusion, that cost follows the kind of work given to the GPU, would hold whatever the measurements had shown. The contribution lies in the measured sizes. Whether that is enough for the venue is the editor seat's decision.
- I found no instruction addressed to reviewers in the manuscript.

### Questions for authors

1. For each agent, on how many of the 100 queries did it return fewer answers than the query has listed matches, and what recall would a perfect list of the agent's length reach?
2. What are the equal-count figures when the two queries with 1,328 and 797 scan answers are set aside?
3. For each agent, how many GPU-seconds does each term of Equation 3 contribute, and how far is the equation's estimate from the measured time per query?
4. How do an agent's GPU-seconds per query change when fewer than 12 searches share the GPU?

### What would resolve each Major row

These are minimum remedies. They name analyses, not expected results.

- M1. From the existing pass logs, report the GPU-seconds each term of Equation 3 contributes for each agent, and the estimate against the measured time, preferably on queries not used to set the coefficients. This can be done without printing coefficient values. Otherwise replace the word explains with wording that claims consistency only, in the abstract, Section 5.5 and Section 8.
- M2. Report the per-query distribution of agent answer counts against listed-match counts, the recall ceiling at the agent's count, the median alongside the mean, and the comparison without the two largest queries. State both readings of the equal-count result in the abstract sentence.
- M3. State in the abstract, Section 7 and Section 10 that the agent's cost was measured with 12 concurrent searches and with the index build left out or shared over 100 queries, and name the workloads this leaves out. A stronger option is a run at low concurrency.
- M4. Scope the abstract and conclusion sentences to reasoning-enabled agents built on this model, and add the model, the reasoning setting and the agent design to the limitations in Section 10. A stronger option is one agent run with reasoning disabled.

### Criterion-bound judgements

Criterion source for every row is the challenge dimension of the same number in this seat's agent file. No totals or weights are implied.

- 1 Core thesis: PARTLY_MEETS. Rows M3, M4. The thesis holds at the tested point; its general wording depends on the load and the reasoning setting. Scope limit: one configuration. Decision bearing: yes, through D3.
- 2 Evidence selection: MEETS. Table 4 and Section 7. Results that cut against the scan and against the agents are both reported. Scope limit: selection of cited literature not assessed. Decision bearing: no.
- 3 Confirmation bias: PARTLY_MEETS. Rows M2, M3. The equal-count result and the cost ratio are each read in the direction that favours the agents; the schedule caveat for the scan is stated. Scope limit: inference from wording. Decision bearing: yes, through D3.
- 4 Logic chain: DOES_NOT_MEET. Row M1. The step from counted quantities to an explanation of similar totals needs term sizes that are not reported. Scope limit: none identified. Decision bearing: yes, through D3.
- 5 Overgeneralisation: PARTLY_MEETS. Row M4. Section 10 limits collection, GPU and schedule but not the model, reasoning setting or agent design. Scope limit: none identified. Decision bearing: yes, through D3.
- 6 Alternative paths: PARTLY_MEETS. Section 2. The intermediate plan is not discussed. Scope limit: field expectation unverified. Decision bearing: no.
- 7 Stakeholder premises: PARTLY_MEETS. Row M3. The workloads that gain from the agent's cost are not named. Scope limit: none identified. Decision bearing: yes, through D3.
- 8 So what: NOT_ASSESSED. Sufficiency of the contribution is the editor seat's decision. Decision bearing: no.

#### CRITICAL

| # | Dimension | Issue Description | Evidence Anchor | Confidence | Field-Norm Boundary | Evidence-Crossing Rationale |
|---|-----------|-------------------|-----------------|------------|---------------------|-----------------------------|

#### MAJOR

| # | Dimension | Issue Description | Evidence Anchor | Confidence | Field-Norm Boundary | Evidence-Crossing Rationale |
|---|-----------|-------------------|-----------------|------------|---------------------|-----------------------------|
| M1 | 4 Logic chain | The abstract, Section 5.5 and Section 8 say the three-term model explains why the four agents use similar GPU time. The support offered is that one counted quantity falls (context tokens, by 18 to 32%) while two rise (full-pass equivalents by 24 to 54%, tokens written by 15 to 19%). Whether changes in opposite directions cancel depends on the size of each term, and the manuscript reports the size of no term, no estimate from Equations 1 to 3 set against measured GPU time, and no error. As written the account would fit any ordering of the four totals, so it cannot be said to explain the one observed. By my arithmetic from Table 2, Figure 2 and the Section 5.5 ranges, it can hold for the Both agent only if context reading is roughly half or more of the Shell agent's decoding time, which the logs could confirm or refute. The measured breakdown in Figure 2 is unaffected. | text: Section 5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients." | 4 — logical argument from the manuscript's own equations and counts | Not applicable: severity rests on the step from evidence to claim, not on a field norm | Not applicable |
| M2 | 3 Confirmation bias | The claim that the scan's lead comes from longer answer lists rests on cutting the scan, query by query, to the number of answers the agent returned. That number is an outcome of the agent arm. Where the agent returned fewer answers than a query has listed matches, the cut scan's recall is capped by the agent's shortfall, so the same figures equally support the reading that the agents lose recall by stopping short. The manuscript gives only one reading. The summary figures used for it, about 29 more answers per query and about four times as many, are means carried by two queries holding 57% of the scan's answers, while both scans have a median of 8 answers, close to the agents' counts. Because recall is averaged over queries, those two queries can account for at most 2 of the 9.8 points lost under the cut. Where the remaining points come from is not shown. | text: Section 7 "The scan's 12.5-point lead over the Vector agent therefore comes mostly from the additional answers it returns, about 29 more per query." | 4 — arithmetic from Table 4 and Section 7 | Not applicable: severity rests on an inference conditioned on one arm's outcome, not on a field norm | Not applicable |
| M3 | 7 Stakeholder premises | The headline that an agent costs about one-tenth of a scan depends on an unstated premise about the workload: many queries over one collection, available at the same time. The agent's fixed cost per pass is shared by up to 12 searches (the Shell agent pays for 1,878 full-pass equivalents per query while writing 18,300 tokens), and the vector index is left out of Table 4 and elsewhere shared over 100 queries. The scan is run one question at a time and is denied the matching benefit of grouping, which the manuscript measures only on a 1,000-article sample. The body states the caveat for the scan side only. It never says that the agent figure is at a favourable load, does not report agent cost at lower concurrency, and withholds the term sizes that would let a reader work it out. Who gains from the agent's lower cost, and which users are left out, is therefore not established. | text: Section 7 "The scoring runs batch requests within one question, whereas the agent runs batch requests across questions." | 4 — argument from Equation 3 and the reported pass counts; the size of the fixed term is not reported, so the size of the effect is unknown | Not applicable: severity rests on an unsupported premise of the headline ratio, not on a field norm | Not applicable |
| M4 | 5 Overgeneralisation | The contrast that organises the paper, that a scan reads and an agent writes, is stated for agents in general in the abstract and the conclusion. It was measured for one 9B model with reasoning always enabled, in one agent design. By the manuscript's own figures 80 to 86% of written tokens are reasoning, and in Figure 2 the non-reasoning writing (2.9 to 4.1 GPU-seconds) is about the size of reading (3.3 to 3.8). The decoding-dominated profile, and with it the cost ratio and the cost model's emphasis, therefore follow in large part from the reasoning setting. Section 10 limits the conclusions to recall, one collection, one GPU and the tested schedules. It does not list the model, the reasoning setting or the agent design. | text: Abstract "A scan mostly processes input text, whereas an agent mostly generates tokens." | 4 — direct reading of Sections 3.2, 5.2, 5.4 and 10 | Not applicable: severity rests on a claim wider than the tested configuration, not on a field norm | Not applicable |
