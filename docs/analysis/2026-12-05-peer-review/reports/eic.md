contract_role: eic

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: not_assessed

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: pass

### D6: venue_fit_and_contribution
score: warn
trigger: "the related-work positioning omits a direct comparison with the closest line of work the manuscript itself cites, or limits on generality are acknowledged only in passing rather than in a dedicated limitations or threats discussion"

## Review Body

### Reviewer Identity

Journal-Fit Reviewer (dispatch role `eic`): senior data-systems researcher with editorial experience handling experimental-analysis and measurement papers on LLM-backed query processing. No target venue is confirmed and this run is unbound (`criteria_binding_unavailable`), so this card names no outlet and makes no venue-alignment claim. D6 is judged as originality, significance and readiness of the contribution for peer-reviewed venues in this field in general. This seat issues no editorial decision.

Confidence in this card overall: 4 for structure, framing and contribution; 3 where a finding touches measurement attribution or IR evaluation practice, which the configuration card lists as blind spots.

Calibration status: `NOT_CALIBRATED`

Scope limits of this read: the manuscript was read as a converted reading copy. Figures were assessed from their captions and the plotted values listed under them, so I cannot judge their visual rendering. Several cited sources are 2025 and 2026 preprints, model cards, an API document and a blog post that I could not verify; I report none of them as nonexistent, and where a finding depends on what such a source contains I say so.

### Summary Assessment

The manuscript compares two ways of answering find-all questions over a text collection with an LLM: an exhaustive scan by a decision model and a search agent with shell, BM25 or vector tools. It runs both on 100 queries over one 10,000-article collection, times every engine pass on one GPU, and reports where GPU time goes, how query grouping changes scan cost, and how cost and recall compare. The paper states honestly that it is a measurement study, it is clearly organised around three research questions, and every abstract and summary number I checked agrees with the body. Its most valuable results are the in-engine breakdown of agent time and the equal-answer-count control that qualifies its own headline. The contribution is nevertheless not yet established at the level peer-reviewed venues in this field expect. The framing question asks when a scan beats an agent, but the evidence is one collection size, one language model with reasoning on, and one engine build; recall is the only quality measure; the plan most readers would expect between the two extremes is absent; the cost model is said to explain a result without any reported fit; and the closest cited work is set aside in one sentence. Limits are acknowledged, but in two closing sentences. These gaps are repairable in revision, and the writing itself needs little work.

### Score Rationale

D5 scores pass. The introduction states three checkable research questions with section pointers, the section order follows the roadmap, every table and figure is referenced from the text, terms are defined at or before first use with one exception (W13), and no abstract or summary number differs from the body. The presentation defects I found (W8 to W13) are local and few.

D6 scores warn rather than block. A contribution is stated and differentiated from named prior work, and the quantitative takeaways are worded as results for this collection, not as general results, so my Phase 1 block conditions are not met. The warn conditions are met: the positioning against the closest cited work is one sentence (W3), limits on generality sit in two sentences of the conclusion and omit several (W2), and the practical consequence for someone choosing a plan is left open (W1, W5, W6).

### S1: The kind of contribution is stated plainly and matches what is delivered

The introduction says what the paper is and is not. The body then delivers measurement, attribution and a descriptive cost formula, and never drifts into presenting a system. A reader knows what standard to hold the paper to from the first page.

**Evidence Anchor**: text: §1 "This is a measurement study, and we do not propose a new system."

### S2: Research questions are traceable from introduction to sections to summary

Each of the three research questions carries the section numbers that answer it, the sections appear in that order, and Section 8 restates the answers under the same three labels. I checked each Section 8 item against its source section and found each one supported there.

**Evidence Anchor**: text: §1 "Where does the time of a scan and of an agent go inside the inference engine"

### S3: The paper tests its own headline with an equal-answer-count control

The authors do not stop at the scan's higher recall. They cut the scan's answers to each agent's answer count and show how much of the lead remains. This is the single most informative result for a reader comparing the plans, and it is reported even though it weakens the scan's apparent advantage.

**Evidence Anchor**: text: §7 "The last recall column of Table 4 shows that the difference then nearly disappears."

### S4: Reported numbers are internally consistent and can be re-derived

I re-derived the ratios and totals that the text builds on, and they hold: Table 3 columns sum to their totals, per-query figures in Figure 1 match the totals in Table 4, the scan cost equals computed tokens times the stated per-token time, and the Figure 3 values reproduce the stated 2.6 and 3.0 factors, the 61.3% and 67.5% cache shares, and a per-token time near 30 microseconds in all three settings. Abstract and Section 8 numbers match the body.

**Evidence Anchor**: figure: Figure 3, GPU-seconds and computed-token labels for groups of 1, 10 and 100

### S5: The text says what was not run

Sections close with a takeaway, and the comparison section states which experiments were not done instead of implying them. This makes the scope of each claim easy to see at the point where the claim is made.

**Evidence Anchor**: text: §7 "We did not run a grouped full scan."

### S6: The agent-side finding gives system builders something to act on

The observation that tools cost almost nothing to run but that their output is paid for again with every later written token is a concrete design consequence: it points at tool-output length and reasoning length, not tool latency, as the levers. This is the part of the paper most likely to interest readers who build agent harnesses or serving systems.

**Evidence Anchor**: text: §6.4 "A long tool output therefore keeps costing GPU time for the rest of the search."

### S7: A worked example grounds the cost discussion

Section 5.1 walks through one search before any aggregate is shown, which makes the later statements about conversation growth and verification effort concrete for a reader who has not run such an agent.

**Evidence Anchor**: text: §5.1 "The agent found the listed match in four replies but kept searching for twenty more."

### W1: The framing question asks when a scan wins, but the evidence is one collection size

**Problem**: The introduction poses a conditional question, when one plan beats the other. Answering it needs at least one condition that varies. Scan cost is proportional to the number of articles, so the headline ratio (an agent at about one-tenth of the scan's cost) is set by the chosen collection size of 10,000, which Section 3.1 says was picked to be costly yet affordable. Section 7 offers a break-even near 1,000 articles, but only under the assumption that agent cost does not change with size, and then says agents were not run at any other size. Agent recall at other sizes is also unknown, and the collection was built to contain every listed match, so match density is higher than in a random sample, as Section 3.1 notes. The three research questions quietly replace the conditional question with the weaker one of how the plans compare.
**Why it matters**: The title promises a characterization of a trade-off. A single operating point shows one comparison, and the abstract's cost ratio would be a different number at any other collection size. A reader cannot take from this paper the thing its framing sentence asks.
**Suggestion**: Either run both plans at two or more further collection sizes so that agent cost and recall are measured as size changes and the break-even is observed, or restate the framing question as a single-point comparison and attach the collection size to the cost ratio wherever it appears, including the abstract.
**Severity**: Major
**Evidence Anchor**: text: §1 ¶4 "In this work we ask when scanning with a decision model beats agentic search on cost and recall"
**Confidence**: 4 — editorial judgement of claimed scope against the evidence the manuscript says it gathered

### W2: Limits on generality have no dedicated home, and the stated limits omit the model, engine and query selection

**Problem**: The limits appear as two sentences at the end of the conclusion and name three things: recall, one collection, one GPU under the tested schedules. Not named are that every agent uses one language model with reasoning always enabled, that the scan model is built on the same base model, that one engine version is used, that the 100 queries are film and book queries from one of the benchmark's eight tasks with no stated selection rule, and that one agent harness and prompt design is tested. Other caveats are scattered through Sections 3.1, 4.2, 6.3 and 7. Meanwhile the abstract and the first paragraph of the conclusion state the qualitative result in general terms (a scan mostly processes input, an agent mostly generates tokens).
**Why it matters**: The agent-side headline, that 66 to 74% of GPU time goes to writing reasoning, is a property of one reasoning model at its recommended sampling settings. A reader cannot tell which findings would carry to another model, to reasoning turned off, or to another engine, and the paper does not flag that this is open.
**Suggestion**: Add a limitations or threats section that collects every limit in one place, including those above, and qualify the general sentences in the abstract and conclusion accordingly. A stronger and costlier option is one additional configuration on the agent side (a second model, or the same model with reasoning off) to show which findings persist.
**Severity**: Major
**Evidence Anchor**: text: §10 ¶2 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."
**Confidence**: 4 — editorial experience with measurement papers; the omissions are checkable against §3 and §10

### W3: Originality rests on one sentence that sets aside the closest cited work

**Problem**: The claim that prior work does not answer the question is argued in one introduction sentence and one closing sentence of Related Work. By the manuscript's own descriptions, two cited works are close: one that models prefill, decoding and caching for batches of agent workflows, and one that characterizes the latency and energy of serving agents. A third, cited only in Section 4.2 for hardware limits on coefficients, has a title about jointly optimizing a query planner and an inference engine, and is not discussed in Related Work at all. The manuscript does not say what these works already report about decode-dominated agent cost or about a per-pass cost model, nor how Equations 2 and 3 differ from the model in the cited agent-workflow paper. I could not verify the content of these sources; a reader would need the arXiv identifiers 2509.02121 and 2506.04301 and the blog URL in the reference list to check them.
**Why it matters**: For a measurement study with no new system, the contribution is the findings. If a reader could predict the agent-side findings from the cited serving literature, the delta shrinks to the head-to-head numbers on one collection. The manuscript gives the reader no basis to decide.
**Suggestion**: Replace the closing sentence of each Related Work paragraph with a direct comparison: for each of the closest works, what it measures or models, on what workload, and which finding in this paper it does not contain. A small comparison table would do this efficiently.
**Severity**: Major
**Evidence Anchor**: text: §9 "These studies examine serving workloads on their own."
**Confidence**: 3 — positioning judged from the manuscript's own descriptions; the cited preprints and blog post could not be verified

### W4: The cost model is advertised as explaining a result, but no fit is reported

**Problem**: The abstract lists the cost model among the contributions and says it explains why agents with different tools use similar GPU time. Section 5.5 says it does so without coefficient values. What the section shows is a decomposition: one counted quantity falls by 18 to 32% and others rise by 15 to 54%. Whether those movements cancel to within a few percent depends on the relative size of the coefficients, which are not given. No comparison of predicted and measured GPU time is reported for Equations 2 or 3. For Equation 1 there is indirect support only (a stable per-token time in Section 6.3 and the pass-size effect in Section 4.2).
**Why it matters**: A formula whose terms are counted but never weighed cannot show that opposing changes offset. As written, the near-equal totals are an observation, and the model is a way of describing it. A claimed contribution is therefore not yet demonstrated.
**Suggestion**: Report how closely Equations 1 and 3 reproduce measured per-query GPU time, ideally on queries or runs not used to fit them, and show each agent's GPU time split by term so the offset is visible in seconds. If the authors prefer not to report fitted values, reword the claim from explaining to describing.
**Severity**: Major
**Evidence Anchor**: text: §5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."
**Confidence**: 4 — the logical gap is independent of measurement detail; depth of model validation is outside this seat's focus

### W5: The plan between the two extremes is neither evaluated nor ruled out

**Problem**: The study compares checking every article with checking whatever an agent chooses to read. It already has a vector index, a BM25 index and a decision model, and Related Work mentions rerankers that score articles returned by a retriever. A plan that applies the decision model only to the top results of an index is not among the evaluated plans, and no reason is given for leaving it out. The conclusion itself notes that a scan becomes cheaper by reading fewer articles.
**Why it matters**: Readers in data management and retrieval will ask first whether a retrieve-then-check plan gives most of the scan's recall at a fraction of its cost. Without it, the stated trade-off (about ten times the GPU time for 12.5 points of recall) may describe a choice few practitioners face, which limits the significance of the comparison.
**Suggestion**: Add the plan to Table 1 and Table 4 using the existing indexes and decision model at a few candidate-list sizes. At minimum, state why it is out of scope and what the present results do and do not imply about it.
**Severity**: Major
**Evidence Anchor**: absence: §3.2 and Table 1 — expected a plan that runs the decision model only on index-retrieved candidates, or a stated reason for leaving it out; checked §1, §2, §3.2, Table 1, §7, §9, §10
**Confidence**: 3 — expectation drawn from general practice in the field; baseline selection in retrieval is a listed blind spot

### W6: Recall is the only quality measure, so the comparison stops short of a plan choice

**Problem**: The scan returns 37.5 answers per query and the agents 5 to 9. The 100 queries have 819 listed matches in total, so the scan returns several times more answers than there are listed matches per query, and two queries alone account for 57% of its answers. The manuscript says twice that it cannot tell how many of the extra answers are correct. The equal-count analysis (S3) narrows the question but does not settle it: either the scan finds many true matches the benchmark does not list, or most of its extra answers are wrong, and the paper's answer to its third research question means something different in each case.
**Why it matters**: For a find-all task, a user needs to know what the additional cost buys. The practical consequence for someone choosing between the plans is therefore not spelled out, and cannot be from recall alone.
**Suggestion**: Estimate precision for each plan, for example by judging a sample of unlisted answers, and report it beside recall. At minimum, report precision against listed matches as a stated lower bound, and show the scan's results with and without the two queries that dominate its answer count.
**Severity**: Major
**Evidence Anchor**: text: §7 "we cannot say how many of these additional answers are correct"
**Confidence**: 3 — significance judgement; evaluation practice with incomplete judgments is a listed blind spot

### W7: Differences between sampled agents are interpreted without any measure of variability

**Problem**: The agents sample at temperature 1.0, and the 400 searches reported correspond to one execution per agent per query. No repeated executions and no uncertainty intervals over the 100 queries are reported. Sections 5.2 and 5.5 nevertheless interpret differences between agents in detail (recall of 48.7, 53.1 and 59.6%, GPU time of 24.0 to 27.0 seconds, shifts between cost terms), and Section 7 reads gaps of 0.6 to 5.4 points as near-equality.
**Why it matters**: The second half of the first research question, how search tools change the cost, rests on these between-agent differences. A reader cannot tell which of them exceed what a second execution of the same agent would produce.
**Suggestion**: Report intervals over queries for recall and GPU time (a paired resampling over the 100 queries needs no new runs), and, if resources allow, repeat executions to show run-to-run spread for the quantities that Sections 5.2 and 5.5 compare.
**Severity**: Major
**Evidence Anchor**: absence: §3.3 Running and Measuring the Experiments — expected repeated executions or uncertainty intervals for agent recall and GPU time; checked §3.3, §5.2, §5.4, §5.5, §7, Tables 2 to 4, captions of Figures 1, 2 and 4
**Confidence**: 3 — general reporting standard; statistical depth belongs to another seat

### W8: The abstract states the answer-count explanation more firmly than the body

**Problem**: The abstract and Section 8 say the scan's lead comes from returning more answers. Section 7 says it comes mostly from them and adds that the correctness of those answers is unknown. At the Vector agent's answer count the scan is still 2.7 points ahead in Table 4.
**Why it matters**: Many readers will read only the abstract. The qualifier and the caveat are what make the claim accurate.
**Suggestion**: Carry the word mostly and one clause on unjudged answers into the abstract and the Section 8 item.
**Severity**: Minor
**Evidence Anchor**: text: Abstract "The scan's lead comes from returning more answers"
**Confidence**: 4 — direct comparison of abstract, §7 and §8 wording

### W9: Several Section 5.2 statistics are attributed to Table 2 but appear only in prose

**Problem**: The paragraph that introduces Table 2 reports replies per query, the shares of `grep` and `cat` among shell commands, results requested per index search, the BM25 share of the Both agent's searches, sub-agent use, and the reasoning share of written tokens. None of these is a row of Table 2, and no per-agent value is given for most of them.
**Why it matters**: These figures carry the argument about how tools change behaviour. A reader cannot look up the per-agent values or check the ranges.
**Suggestion**: Add the rows to Table 2, or add a second small table for command mix and delegation.
**Severity**: Minor
**Evidence Anchor**: text: §5.2 "between 38 and 50 replies per query"
**Confidence**: 4 — checked Table 2 rows against the paragraph

### W10: The Same count column of Table 4 reports another plan's number in each agent row

**Problem**: In an agent's row, the Recall column is that agent's recall, but the Same count column is the JEV scan's recall cut to that agent's answer count. The caption explains this, yet the layout invites reading both as the agent's numbers. The corresponding Qwen scan values appear only as a range in the text.
**Why it matters**: This column carries the paper's most important qualification, and it is the easiest one to misread.
**Suggestion**: Rename the column so the plan is in the header (for example, JEV scan at this answer count), and add the Qwen scan equivalent as a column.
**Severity**: Minor
**Evidence Anchor**: table: Table 4, Same count (%) column header and its values in the four agent rows
**Confidence**: 4 — table read against its caption and §7

### W11: The summary and takeaway for grouping drop the conditions under which it was measured

**Problem**: The threefold saving was measured on a 1,000-article sample, with the cache emptied after each group, and Section 7 says no grouped full scan was run. The abstract keeps the sample qualifier. The Section 8 item and the Section 6 takeaway state the result without it.
**Why it matters**: Section 8 is where a reader looks for the answer to the second research question. As written there, the result reads as measured on the full collection.
**Suggestion**: Add the sample size to the Section 8 item and the Section 6 takeaway, as the abstract already does.
**Severity**: Minor
**Evidence Anchor**: text: §8 "Grouping queries that share articles lets the prefix cache supply 67.5% of prompt tokens and cuts scan GPU time threefold."
**Confidence**: 4 — compared §6.2, §6 takeaway, §7 and §8

### W12: Front matter is incomplete and no availability statement is given

**Problem**: Authors are listed by single names with no affiliations or contact, and there are no keywords. The manuscript does not say whether the harness, per-pass timings, agent transcripts or the collection's article list will be released.
**Why it matters**: A measurement study is most useful when others can reuse its traces and re-run its harness, and any peer-reviewed outlet will require complete author information.
**Suggestion**: Complete the author block, add keywords, and add a statement on what artifacts are available and where.
**Severity**: Minor
**Evidence Anchor**: absence: title block and end matter — expected author affiliations, keywords and a code or data availability statement; checked title block, Abstract, §3.3, §10, References
**Confidence**: 4 — checked the listed surfaces of the reading copy; the dispatch brief confirms the source front matter lacks these items

### W13: Sub-agents are counted in the costs but never described

**Problem**: Handing a task to a sub-agent is one of the five actions, sub-agent replies count toward the reply limit, and sub-agent tokens are included in the cost totals. The manuscript does not say what a sub-agent starts with, what tools it has, what it returns to its parent, whether its conversation counts toward the 220,000-token limit, or whether it can delegate further.
**Why it matters**: Sub-agent use differs by agent (2% of queries against 9 to 18%), so it is part of the tool comparison, and the term is used without the definition a reader needs to interpret that difference.
**Suggestion**: Add two or three sentences to Section 3.2 describing the sub-agent mechanism and its limits.
**Severity**: Minor
**Evidence Anchor**: text: §3.2 "hand a task to a sub-agent"
**Confidence**: 4 — searched §3.2, §3.3, §5.2, §5.4 and §5.5 for a description

### Criterion-Bound Judgements

These judgements are local to each criterion and are not totalled or mapped to a recommendation. The criterion source in every row is the shared review criteria framework, applied without a venue binding.

| Dimension | Judgement | Findings relied on | Rationale | Uncertainty or scope limit | Decision bearing |
|---|---|---|---|---|---|
| Originality | PARTLY_MEETS | W3, S1 | A head-to-head, in-engine comparison of the two plans is a defensible new measurement, but it is not differentiated from the closest cited work | Cited 2025 and 2026 sources not verified | Yes, bears on D6 |
| Methodological Rigor | NOT_ASSESSED | none | Outside this seat's scored remit; W4 and W7 are reported for the panel | none identified | No |
| Evidence Sufficiency | PARTLY_MEETS | W1, W2, W6, W7 | Measured claims are supported at one operating point; the framing question and general statements reach beyond it | Assessed at the level of scope only | Yes, bears on D6 |
| Argument Coherence | MEETS (structural coherence only) | S2, W1, W8 | Question, sections and summary line up; the framing question is broader than the three research questions | Internal validity of arguments not assessed by this seat | No |
| Writing Quality | MEETS | S2, S4, S5, S7, W8 to W13 | Clear, consistent, well signposted; defects are local | Figures judged from captions and values only | Yes, bears on D5 |
| Literature Integration | PARTLY_MEETS | W3 | Coverage is relevant and current, but integration is a list with one-sentence dismissals | Cited 2025 and 2026 sources not verified | Yes, bears on D6 |
| Significance and Impact | PARTLY_MEETS | S3, S6, W1, W5, W6 | Timely question and one actionable agent-side insight; the plan comparison does not yet support a practitioner's choice | none identified | Yes, bears on D6 |

### Detailed Comments

#### Fit for the field (no venue bound)

The topic sits squarely in the overlap of data management systems, LLM inference serving and retrieval evaluation. Readers in all three areas have a reason to care how a declarative find-all question should be executed on a GPU. At about 8,000 words excluding references, with four tables and four figures, the length is in the usual range for a full research paper. I make no claim about any particular outlet.

#### Originality

The new element is the pairing: the same questions answered by a scan and by agents, with cost attributed inside the engine. The mechanisms invoked (prefill against decoding, continuous batching, prefix caching, a fixed cost per pass) are credited to prior work by the manuscript itself. What is new is therefore the set of measured quantities and the two cost formulas. Of the findings, the scan being pure prefill and grouping making the prefix cache useful follow fairly directly from how the plans are constructed. The findings a reader could less easily predict are that tool execution is negligible while tool output is costly, that four tool sets give nearly the same GPU time, and that the scan's recall lead mostly reflects longer answer lists. The manuscript would be stronger if it said this itself and tied each less-expected finding to what the closest cited work does and does not show (W3).

#### Significance

The question is timely and will stay so as semantic operators and agents are both deployed over the same collections. The significance of the plan comparison is limited at present by the single operating point (W1), the recall-only quality measure (W6), and the missing intermediate plan (W5). The agent-side analysis has significance that does not depend on the comparison (S6), subject to W2.

#### Structural coherence

Title, abstract, research questions, sections, summary and conclusion tell one story in one order. The introduction's roadmap is accurate. The only structural gap is that the conditional framing question in the fourth introduction paragraph is not one of the three research questions and is not answered (W1). Section 2 largely repeats definitions already given in the introduction and given again in Sections 3.2 and 4.1. There is no discussion or limitations section; implications are carried by the per-section takeaways and the conclusion, which works for the findings but leaves the limits without a home (W2). Related Work, at about 250 words for 18 cited works, is short for the positioning it has to carry (W3).

#### Title and abstract

The subtitle describes the paper accurately, and its use of recall, not quality, matches what is measured. The main title does not describe the content and reads like a system name in a paper that proposes no system. The abstract is specific and numerically accurate. It states the collection and query counts but not that a single model, engine and GPU are used, and it states the answer-count explanation without the body's qualifier (W8).

#### Conclusion

The first paragraph restates the mechanism in general terms and draws two sensible design consequences. The second paragraph is the only place limits are gathered, and it is incomplete (W2). The conclusion does not over-claim on the numbers.

#### References

All 36 in-text citation keys resolve to an entry in the reference list, and I found no entry that is never cited. A sizeable share of the list is non-archival: model cards, an API document, vendor documentation, a blog post and preprints. Pinned revisions are given for two model cards, which helps a reader locate them; the other two model-card entries carry no revision. The central scan model is known to the reader only through its model card.

### Questions for Authors

1. How were the 100 film and book queries selected from the 423 Set-Ops queries, and were any queries excluded after results were seen?
2. Do you have any agent runs at another collection size, even on the 1,000-article sample used in Section 6? How do agent GPU time and recall change there?
3. What do the cited agent-workflow cost model and the cited characterization of agent serving already report about the share of agent cost spent on decoding, and which of your findings is absent from them?
4. Was each agent executed once per query? If repeated executions exist, how much do recall and GPU time vary between them?
5. Is the decision model's training data disjoint from the benchmark's queries and articles? The model card could not be checked in this review.
6. How well do Equations 1 and 3 reproduce measured per-query GPU time?

### Minor Issues

These are copyedit-level items below the finding threshold.

- Section 8, RQ1 item 3 says the indexed agents pay more fixed cost per pass. Section 5.5 says the fixed cost per pass is a constant of the deployment and that these agents pay for more full-pass equivalents. Align the wording.
- Section 3.3 reports that 2 of the 400 searches reach the reply limit under the heading Batch sizes. Move it to the agent description, and report how many searches reached the 220,000-token limit.
- Section 8 numbering restarts under each research question, so the second and third questions each have a single item numbered 1.
- The roadmap sentence at the end of Section 1 does not mention Sections 9 and 10.
- Consider whether Section 2 can be merged into the introduction or Section 3, since it repeats the definitions of the two plans.
- In the reading copy, several reference entries contain macro residue such as `\urldef\tempurl` before the DOI, and one author name contains raw accent commands. These may be artefacts of the conversion to the reading copy; check the compiled reference list.
- Table 1's caption mentions the separate caching study; a pointer to Section 6 there would help.
- Figures were supplied to me as captions and values. Their titles state the takeaway, which is helpful; I could not check axis labels or legends.
