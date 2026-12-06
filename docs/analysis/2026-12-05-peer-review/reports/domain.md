contract_role: domain

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: block
trigger: "a directly relevant body of prior work is missing or misrepresented so that the position of the study in the field is wrong"
block_class: repairable

### D3: argumentative_coherence
score: not_assessed

### D4: cross_disciplinary_relevance
score: not_assessed

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

### Reviewer Identity

Peer Reviewer 2 (Domain). Researcher in LLM-based semantic query processing and retrieval evaluation: semantic filter operators, benchmarks with incomplete relevance judgments, and agentic retrieval. Engine internals and GPU timing are outside my depth, and I say so where a comment touches them.

Confidence in this report: 4 of 5 on retrieval evaluation, semantic operators and the treatment of prior work; 2 of 5 on the engine mechanisms of Sections 4 to 6. Calibration status: `NOT_CALIBRATED`.

### Basis for the D2 score

I found no factual error in the statements I could check. The systems I know (Orca, vLLM, Sarathi-Serve, DistServe, Splitwise, QUEST, BM25, monoT5, LOTUS, Palimpzest) are described correctly, if briefly, and recall is defined in the accepted way with its restriction to listed matches stated every time. The block does not rest on an inaccuracy.

It rests on the joint effect of W1, W5, W6, W7 and W8. The manuscript presents the choice as one between an exhaustive scan and a search agent. In the retrieval literature and in the semantic-operator literature, the established way to use a relevance-decision model on a large collection is a third plan: retrieve candidates with an index, then apply the model only to those candidates. The benchmark the manuscript builds on uses that plan as its own baseline. The manuscript neither evaluates this plan nor argues for leaving it out, and Related Work does not cover the work on it. Related Work also omits earlier work that orders LLM requests to share cached prefixes (the subject of RQ2) and the high-recall retrieval literature (the task itself). Together these omissions draw the position of the study incorrectly: a reader is told that the plan space has two members and that earlier query processors reason about cost only through calls and tokens.

The block is repairable. The minimum repair is a rewritten Related Work and a stated reason for the two-plan scope. The stronger repair is one added plan (index candidates scored by the decision model), which the existing indexes and scan scores may already allow.

I checked my four Phase 1 fatal conditions and none holds. The headline quantity is recall on listed matches and is named as such. The mechanisms offered agree with the serving literature as far as I can judge. No reported result is impossible on its face. The main finding is not presented as new while restating a published result; the manuscript calls itself a measurement study.

### Summary Assessment

The manuscript compares two ways to answer find-all queries over 10,000 Wikipedia articles: a full scan with a yes-or-no decision model, and a search agent built on a 9B reasoning model with shell, BM25 and vector tools. It reports recall on the matches the benchmark lists, GPU time measured inside vLLM, and a pass-level cost model. The scan finds 72.1% of listed matches at about ten times the agent's GPU time, and the gap nearly closes when the scan is cut to the agent's answer count.

From the domain side, the paper is careful about what it measures. It never calls an unlisted answer wrong, it reports answer counts, and it adds a same-count control. Those are good habits and uncommon ones.

Four things limit what the recall comparison can support. The plan the field would expect between the two extremes is missing (W1). No form of precision is reported, although at least 78% of the scan's answers are unlisted (W2). The collection was built in a way that affects the two plans differently, and this is discussed for cost but not for recall (W3). The agents' instructions are not given, although the agents' answer counts carry the main explanation in Section 7 (W4). The remaining findings are minor.

### S1: Recall is scoped to listed matches throughout, and unlisted answers are not counted as wrong

The manuscript states that QUEST's judgments cover part of the collection, restricts its quality measure to the listed matches, and repeats that restriction in the abstract, the tables, Section 7 and Section 8. It does not present the scan's extra answers as either hits or errors. This is the correct reading of a benchmark with positive labels only.

**Evidence Anchor**: `text: §3.3 "We therefore report recall on listed matches and leave the relevance of unlisted answers open."`

### S2: The same-count column controls for answer-list length

Plans that return sets of very different size cannot be compared on recall alone. The manuscript sees this, reports mean answers per query, reports that both scans have a median of 8 answers and that two queries hold 57% of the JEV scan's answers, and recomputes scan recall at each agent's per-query answer count. A reader can separate the length of the list from the quality of its top.

**Evidence Anchor**: `table: Table 4, Same count column`

### S3: The benchmark fits the task

QUEST-derived set-operation queries are a recognised test for queries with several conditions that must hold together. Using whole articles removes chunking as a confound for both the indexes and the scan.

**Evidence Anchor**: `text: §3.1 "We take its set-operations task, Set-Ops, which is built on QUEST and whose queries combine conditions with operations such as AND and NOT"`

### S4: The four agents isolate the effect of the search tool

The agents share one model, one action set and one stopping rule, and differ only in the index they can query. The indexes are standard choices (BM25 and a current dense embedder). The resulting observation, that an index changes what the agent reads far more than how much it writes, is a useful one for work on agentic retrieval.

**Evidence Anchor**: `text: §3.2 "The four agents differ only in their search action"`

### S5: The serving systems I could check are characterised correctly

Iteration-level batching is attributed to Orca and vLLM, the interference of prefill and decoding to Sarathi-Serve and DistServe, and the different hardware demands of the two phases to Splitwise. These attributions match the cited papers.

**Evidence Anchor**: `text: §9 "Orca and vLLM schedule requests together at the level of a single model pass"`

### S6: The manuscript declines to extrapolate beyond what it ran

Section 7 says which runs were not done (agents at other collection sizes, a grouped full scan) and marks the resulting statements as conditional.

**Evidence Anchor**: `text: §7 "We did not run agents on smaller or larger collections, so we do not know how their cost changes with size."`

### W1: The plan space omits retrieve-then-decide, the field's standard plan, and the omission is not argued

**Problem**: The manuscript evaluates a decision model on every article and an agent that searches. It does not evaluate the plan that lies between them: take the top candidates from the BM25 or vector index and apply the decision model only to those. No section says why this plan is left out. Section 9 mentions a reranker in one clause and cascades not at all.

**Why it matters**: This is the plan a reader from either parent field will ask about first. In retrieval, a model that reads a query and a document and returns a relevance probability is normally applied to retrieved candidates, not to the corpus. In semantic-operator systems, the exhaustive filter is the reference algorithm, and the optimised plan replaces most model calls with a cheaper proxy. The manuscript's own same-count column shows that the top of the scan's ranking carries recall close to the agents', which is the property such a plan relies on. Without it, the statement that a decision model costs ten times an agent describes an unoptimised scan, and the question the introduction poses (when does scanning beat agentic search) is answered inside a plan space the field does not regard as complete. By Equation 1 the cost of such a plan follows from the number of candidates, so the manuscript already has the means to place it.

**Norm evidence**: QUEST, which the manuscript cites as the basis of its queries, uses a retriever followed by a cross-encoder relevance classifier as its end-to-end baseline. monoT5, which the manuscript cites, is defined as a reranker of retrieved documents. LOTUS, which the manuscript cites, optimises the semantic filter with model cascades under accuracy targets, and Kang et al. (2020) give the general method for selection with a proxy and guarantees. I state these from my knowledge of those papers; I could not re-read them in this session.

**Suggestion**: Minimum: state the two-plan scope as a limitation, explain it, and discuss the retrieve-then-decide and cascade literature in Section 9. Stronger: add the plan as a row of Table 4 for a few candidate counts, using the existing indexes and decision model.

**Severity**: Major
**Evidence Anchor**: `absence: §3.2 and Table 1 — expected a plan that applies the decision model only to index-retrieved candidates, or a stated reason for leaving it out; checked §1, §2, §3.2, Table 1, §6, §7, §9, §10`
**Confidence**: 4 — core expertise: semantic filter operators and retrieval pipelines

### W2: No form of precision is reported, although most scan answers are unlisted

**Problem**: The JEV scan returns 37.50 answers per query, 3,750 over the 100 queries. The collection holds 819 listed matches, so at most 21.8% of the scan's answers can be listed and at least 2,931 are unlisted. Two queries return 1,328 and 797 answers, which is 13% and 8% of the collection. The manuscript reports neither precision against listed matches (a lower bound), nor F1, nor a judged sample of the unlisted answers.

**Why it matters**: The task is to return a set, and recall of a set means little without a measure of what else is in it. The same-count column covers the top of the scan's list only. The headline figure of 72.1% is reached with the full list, and nothing in the manuscript tells a reader whether the 2,931 or more unlisted answers are unlisted matches or errors. The two readings lead to opposite conclusions about the scan: under one it is the only plan that finds the matches the benchmark missed, under the other it over-accepts. A query for which the model accepts 13% of a mostly random collection deserves a direct look.

**Norm evidence**: QUEST reports precision, recall and F1 of the predicted sets for exactly these queries. Buckley and Voorhees (2004), which the manuscript cites, establishes that incomplete judgments call for measures built to handle them, not for dropping the measure. Zobel (1998) is the standard reference on how unjudged documents affect recall-based comparisons. Stated from my knowledge of these papers, not re-read in this session.

**Suggestion**: Minimum: add precision and F1 against listed matches for every plan, labelled as lower bounds, and the share of each plan's answers that are unlisted. Stronger: judge a random sample of unlisted answers per plan (stratified so the two large queries do not dominate) and report estimated precision with its interval.

**Severity**: Major
**Evidence Anchor**: `text: §7 "Because the benchmark lists only part of the matches for each query, we cannot tell how many of these extra answers are relevant."`
**Confidence**: 5 — core expertise: evaluation with incomplete relevance judgments

### W3: The collection is built in a way that affects the two plans differently, and the effect on recall is not discussed

**Problem**: The collection contains every listed match of the 100 queries plus fill that is mostly random and excludes listed matches of every other CRUMB query. Listed matches are 8.2% of this collection and 0.25% of the benchmark's 325,505 articles, a 33-fold enrichment. The word most leaves part of the fill undescribed. The rule that selected 100 film and book queries from 423 is not given, and QUEST's other two domains are absent without comment.

**Why it matters**: A scan decides each article on its own, so its recall on listed matches does not depend on what else is in the collection. An agent's recall depends on it directly, because the fill decides what its searches return ahead of the matches. Excluding the listed matches of sibling queries removes the articles most likely to satisfy some but not all of a query's conditions, which are the hardest distractors for BM25, vector search and `grep` alike. The 12.5-point recall gap is therefore tied to this fill as much as the tenfold cost gap is tied to this size. Section 7 works through the size dependence of cost and Section 10 says agent costs may scale differently; neither says that agent recall, and the scan's count of unlisted answers, would also change. Readers will otherwise compare these recall figures with published CRUMB or QUEST numbers, which they should not.

**Norm evidence**: The severity rests on the asymmetry itself, not on a reporting convention. For the general dependence of effectiveness measures on collection size and sampling, see Hawking and Robertson (2003).

**Suggestion**: Minimum: describe the fill completely, give the query-selection rule, and add recall to the collection-size caveat in Sections 7 and 10. Stronger: repeat the agents on one collection with a different fill (a uniform sample, or one that keeps sibling-query matches) to show the direction and size of the effect.

**Severity**: Major
**Evidence Anchor**: `text: §3.1 "most of them drawn at random from articles that are not listed matches of any CRUMB query"`
**Confidence**: 4 — core expertise: benchmark construction for retrieval evaluation

### W4: The agents' instructions and the sub-agent protocol are not given

**Problem**: Section 3.2 specifies the model, the five actions, the tools, the sampling settings and the stopping limits. It does not give the instructions the agent receives: how the task is stated, whether the agent is told to find every match or only matches it is sure of, and what it is told about finishing. It does not say what a sub-agent is given, what it returns, or how search results are shown. The harness is not named.

**Why it matters**: The agents return 5 to 9 answers per query, and Section 7 explains the scan's lead by this difference in answer count. How many answers an agent records is governed largely by its instructions. Without them a reader cannot tell whether the short lists are a property of agentic search, of this model, or of a prompt that favours caution. The same holds for the Section 5.1 observation that most replies go to checking that nothing was missed. The agents are four of the six evaluated plans, and their instructions are the treatment.

**Suggestion**: Give the full agent and sub-agent prompts and the tool-output formats, in an appendix or an artifact. If the prompt does not ask for completeness, say so in Section 7, or add one run that does.

**Severity**: Major
**Evidence Anchor**: `absence: §3.2 Search agents — expected the instructions given to the agent and its sub-agents, including what they are told about completeness and when to finish; checked §3.2, §3.3, §5.1, §5.2, §7, §10`
**Confidence**: 3 — core expertise in agentic retrieval; the size of the repair depends on what the prompt says

### W5: The grouping result of RQ2 is not related to earlier work on sharing cached prefixes across LLM requests

**Problem**: Section 6 shows that sending all questions about one article together lets the prefix cache serve the article. Ordering the requests of an analytic LLM workload so that they share a cached prefix is a published optimisation. Liu et al. (2024) reorder rows and fields of relational LLM queries for this purpose and report gains of the same order. The manuscript's own reference list contains a source whose title describes joint optimisation of query planner and inference engine for AI-SQL (the Quail entry), cited only for hardware limits. I could not read that source and do not characterise its content.

**Why it matters**: RQ2 is one of three research questions and its result closes the abstract. The measurement is the manuscript's own and I do not doubt it, but a reader should be told how it relates to what is known, and what is new here (for example the block-boundary effect and the 100,000-pair measurement).

**Suggestion**: Cite and discuss this work in Sections 6 and 9, and state what the measurement adds.

**Severity**: Minor
**Evidence Anchor**: `absence: §6 and §9 — expected a discussion of earlier work that orders or groups LLM requests in analytic queries to share cached prefixes; checked §1, §4.2, §6.1 to §6.4, §9, References`
**Confidence**: 4 — core expertise: LLM query processing

### W6: The sentence that states the gap is broader than the literature allows

**Problem**: The sentence follows a list that includes monoT5 and a direct-corpus-interaction agent, which are not systems that estimate cost. For the query processors it does describe, it is too general: work exists that plans LLM queries with the engine's cache in view (W5). The parallel sentence in the introduction, that neither literature answers the question, inherits the same breadth.

**Why it matters**: This is the manuscript's statement of its gap. It should be exact about which systems it describes and should name the exceptions.

**Suggestion**: Restrict the sentence to the query processors, and acknowledge engine-aware query optimisation as the nearest earlier work.

**Severity**: Minor
**Evidence Anchor**: `text: §9 "These systems estimate cost from model calls and tokens."`
**Confidence**: 4 — core expertise: semantic query processing

### W7: Decision models are not connected to the pointwise reranking literature

**Problem**: Section 4.1 describes reading a two-label probability from the first output token. This is the technique of monoT5 and, before it, of BERT cross-encoders (Nogueira and Cho, 2019). The manuscript introduces decision models through model cards and an API document from 2026, and cites monoT5 only as something that reorders a retriever's output.

**Why it matters**: A retrieval reader will take decision model for a new kind of model, when it is a relevance classifier of a familiar kind with a calibration step. Stating the relation makes the method legible, grounds it in archival sources, and leads directly to the plan of W1.

**Suggestion**: Say in Section 1 or 4.1 that a decision model is a pointwise relevance classifier in the cross-encoder line, and what, if anything, differs.

**Severity**: Minor
**Evidence Anchor**: `text: §9 "A reranker such as monoT5 estimates the relevance of articles returned by a retriever"`
**Confidence**: 4 — core expertise: neural ranking; I could not read the 2026 model cards

### W8: The high-recall retrieval literature is absent

**Problem**: Finding every relevant document is a studied problem in retrieval, with its own evaluation tracks and a body of work on the question the manuscript meets in Section 5.1: when to stop if the number of matches is unknown. None of it is cited.

**Why it matters**: The observation that twenty of twenty-four replies go to checking for missed matches is the stopping problem of technology-assisted review. That literature offers stopping rules and recall estimates, and it gives the reader a known frame for why find-all queries are costly for an agent.

**Suggestion**: Add a short paragraph to Section 9, starting from Cormack and Grossman (2014).

**Severity**: Minor
**Evidence Anchor**: `text: §5.1 "The agent does not stop there, because it has no way of knowing how many matches exist."`
**Confidence**: 4 — core expertise: retrieval evaluation

### W9: The same-count comparison leaves cases undefined and runs in one direction only

**Problem**: The cut is set per query by the agent's own output. The manuscript does not say what happens when an agent returns no answers for a query, or more answers than the scan scored at 0.5 or above (whether the scan may then go below the cutoff). The agents do not rank their answers, so the reverse comparison cannot be made. The abstract's wording, that the lead comes from returning more answers, reads as a cause where the evidence is an accounting identity.

**Why it matters**: The column carries the central qualification of RQ3, so its construction should be unambiguous.

**Suggestion**: Define the edge cases. Add one cut that does not depend on any plan's output, such as each query's number of listed matches. Reword the abstract to say that the lead is confined to the answers beyond the agent's count.

**Severity**: Minor
**Evidence Anchor**: `text: §7 "we cut the scan's answers for each query to the number that the agent returned for that query"`
**Confidence**: 4 — core expertise: retrieval evaluation

### W10: One cutoff is used for a calibrated and an uncalibrated model, with no sensitivity shown

**Problem**: JEV-9B applies a learned bias and temperature before the cutoff; the Qwen scan applies none. Both use 0.5. Their mean answer counts differ by more than a factor of two. No recall-against-answer-count curve is shown for either.

**Why it matters**: The scan's reported recall is one point on a curve whose cost is constant along its whole length, as Section 4.1 notes. The same-count column gives a few more points. The full curve would show whether the JEV and Qwen scans differ in ranking quality or only in where 0.5 falls.

**Suggestion**: Report recall on listed matches against answers per query for both scans, marking the 0.5 point.

**Severity**: Minor
**Evidence Anchor**: `text: §4.1 "Both scans return an article when this probability is at least 0.5."`
**Confidence**: 4 — core expertise: semantic filter operators

### W11: The stated limits do not include the single agent model

**Problem**: All agents use one 9B model with reasoning on. The title and the conclusion speak of agentic search in general, and the limitations sentence names recall, the collection and the GPU, but not the model.

**Why it matters**: Agent recall, answer counts and tokens written all depend on the model. The cost mechanisms are likely to carry over; the recall figures and the near-tie at equal counts may not.

**Suggestion**: Add the agent model to the stated limits and qualify the general statements.

**Severity**: Minor
**Evidence Anchor**: `text: §10 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."`
**Confidence**: 3 — adjacent: I know of no source that fixes which agent model counts as representative, so I assert no norm

### W12: The training data of the decision model is not described

**Problem**: JEV-9B is described by its mechanism only. The manuscript does not say what data its decision weights were trained on, or how it was chosen over the other decision models named in Section 1.

**Why it matters**: QUEST's labels come from Wikipedia categories. If the training data included QUEST, CRUMB, or category-membership tasks over Wikipedia, the JEV scan's recall would not be a clean test. The Qwen scan, with original weights, gives a similar picture, which is why I rate this Minor.

**Suggestion**: Summarise the training data and the selection of the model in Section 3.2, since the only source is a model card.

**Severity**: Minor
**Evidence Anchor**: `text: §3.2 "JEV-9B is a decision model that adds a small set of weights trained for yes-or-no decisions and calibration settings for its answer scores"`
**Confidence**: 3 — I could not read the model card, so this is a request for information, not a claim of overlap

### W13: Several sources for the decision models are not pinned well enough to locate later

**Problem**: The JEV-9B and Qwen3.5-9B entries give a revision hash and the vLLM document is pinned to a release tag, which is good practice. The Kev-9B entry gives neither a revision nor an access date. The Laya entry gives an access date but no revision. The JEV-9B entry ends with a phrase that is not explained and suggests the repository name has changed. The blog entry has no access date.

**Why it matters**: The definition of a decision model, and the calibration step of Section 4.1, rest on these sources alone.

**Suggestion**: Give a revision and access date for every model card, explain the phrase in the JEV-9B entry, and add an archived copy for the blog post and the API document.

**Severity**: Minor
**Evidence Anchor**: `text: References, JEV-9B entry "archived model name"`
**Confidence**: 4 — general citation practice for non-archival sources

### Detailed Comments

#### Literature Review

- **Reference date**: unknown. The manuscript states no submission or version date; the access dates in its reference list are not version dates. Coverage date: 2026-12-05.
- **Coverage**: The serving literature is covered well for a short section. The retrieval side is thin: one citation for agentic search, one clause for reranking, nothing on cascades or proxies for semantic filters, nothing on high-recall retrieval, and nothing on evaluation with incomplete judgments beyond one citation in Section 3.3. See W1, W5, W7, W8.
- **Integration quality**: Related Work lists systems in two paragraphs and closes each with one contrast sentence. It does not compare the manuscript's findings with any earlier number.
- **Research gap argument**: The gap (no study measures both plans inside the engine on the same queries) is plausible and I know of no work that fills it. It is stated more broadly than this (W6).

#### Theoretical Framework

- **Appropriateness**: Two frames are in use. For quality, set retrieval with positive-only labels; recall on listed matches is the correct primary measure there, and it needs a companion measure (W2). For cost, a pass-level linear model; it is a reasonable choice, and I defer to the methodology seat on its fit.
- **Application depth**: The cost model is used to explain a result (Section 5.5), not only named. The evaluation frame is applied carefully but incompletely.
- **Alternative frameworks**: Measures built for incomplete judgments, and stopping and recall estimation from technology-assisted review.

#### Academic Argument Quality

- **Factual accuracy**: No error found in checkable statements. The description of QUEST's labels in Section 3.3 is correct. The corpus size of 325,505 matches QUEST's. I could not confirm the figure of 423 Set-Ops queries.
- **Argument logic**: Section 2 says retrieval does not limit a scan's recall. That is true, yet both scans miss about 30% of listed matches after reading every article. The manuscript does not examine these misses. Category-derived labels can list an article whose text does not support the condition, which would cap every plan's recall and change how the agents' figures should be read.
- **Terminology precision**: Recall, exhaustive scan, prefill, decoding and prefix cache are used in their accepted senses. Decision model needs anchoring (W7). Search plan is defined before use.

#### Contribution to the Field

- **Incremental contribution**: An empirical one. The manuscript shows, for one workload, that an agent over a fixed corpus spends its GPU time writing reasoning and not reading, that an index changes conversation length and recall but not total GPU time, and that a decision-model scan's recall advantage on listed matches lies in the tail of its answer list. The second and third are new to me and useful.
- **Positioning**: Incomplete, as set out under the D2 basis.
- **Overclaiming**: Low within the text; the manuscript hedges well. The title and the first sentence of the conclusion are more general than one model, one collection and two plans support (W11).

#### Sources I could not verify

These may postdate my knowledge. I do not question their existence; I list what a reader needs to locate them.

- JEV-9B, Kev-9B and Laya model cards, and the TypeSafe System One API document: stable revisions or archived copies (W13).
- Qwen3.5-9B model card and the vLLM v0.33.0 document on structured decisions: both are pinned; I could not check the model size, the sampling settings or the decision interface against them.
- Li et al. 2026 (arXiv:2605.05242), cited for the definition of a search agent, and Luo et al. 2026 (arXiv:2611.13802): the use made of each is consistent with its title; I could not check the content.
- Frye and Shankar 2026 (Modal blog): see W5.
- Russo et al. 2026 (Abacus) in PVLDB 19(5): I know the work as a 2025 preprint. I could not confirm the volume, pages, DOI or author order, and suggest the authors check the entry against the published version.

#### Missing Key References

- Liu et al. (2024), Optimizing LLM Queries in Relational Workloads: earlier work on ordering LLM requests to share cached prefixes; nearest antecedent of RQ2 (W5).
- Kang et al. (2020), Approximate Selection with Guarantees using Proxies: the general method behind proxy-based semantic filters; needed for W1.
- Nogueira and Cho (2019), Passage Re-ranking with BERT: origin of the retrieve-then-rerank pipeline with a relevance classifier (W1, W7).
- Cormack and Grossman (2014), Evaluation of Machine-Learning Protocols for Technology-Assisted Review in Electronic Discovery: entry point to high-recall retrieval and stopping (W8).
- Zobel (1998), How Reliable Are the Results of Large-Scale Information Retrieval Experiments?: recall under incomplete judgments (W2).
- Hawking and Robertson (2003), On Collection Size and Retrieval Effectiveness: dependence of measures on collection size (W3).
- Yao et al. (2023), ReAct: Synergizing Reasoning and Acting in Language Models: the reason-then-act loop the agents follow; the agentic side currently rests on one 2026 preprint.

Search leads, not attested references:

- `[UNVERIFIED]` Evaluations of deep-research agents over a fixed corpus that vary the retriever (work from 2025 under the name BrowseComp-Plus is one lead). Relevant to Section 5.2.
- `[UNVERIFIED]` The overview papers of the TREC Total Recall Track (2015 and 2016). Relevant to W8.
- `[UNVERIFIED]` A peer-reviewed version of the Palimpzest paper, if one exists, to replace the arXiv entry.

None of the works above was published in the 12 months before the review date.

#### Later Work the Authors May Want to Note

None.

~~~yaml suggested-references
- title: "Optimizing LLM Queries in Relational Workloads"
  authors: ["Liu, S.", "Biswal, A.", "Cheng, A.", "Mo, X.", "Cao, S.", "Gonzalez, J. E.", "Stoica, I.", "Zaharia, M."]
  year: "2024"
  doi: null
  arxiv_id: "2403.05821"
- title: "Approximate Selection with Guarantees using Proxies"
  authors: ["Kang, D.", "Gan, E.", "Bailis, P.", "Hashimoto, T.", "Zaharia, M."]
  year: "2020"
  doi: null
  arxiv_id: null
- title: "Passage Re-ranking with BERT"
  authors: ["Nogueira, R.", "Cho, K."]
  year: "2019"
  doi: null
  arxiv_id: "1901.04085"
- title: "Evaluation of Machine-Learning Protocols for Technology-Assisted Review in Electronic Discovery"
  authors: ["Cormack, G. V.", "Grossman, M. R."]
  year: "2014"
  doi: null
  arxiv_id: null
- title: "How Reliable Are the Results of Large-Scale Information Retrieval Experiments?"
  authors: ["Zobel, J."]
  year: "1998"
  doi: null
  arxiv_id: null
- title: "On Collection Size and Retrieval Effectiveness"
  authors: ["Hawking, D.", "Robertson, S."]
  year: "2003"
  doi: null
  arxiv_id: null
- title: "ReAct: Synergizing Reasoning and Acting in Language Models"
  authors: ["Yao, S.", "Zhao, J.", "Yu, D.", "Du, N.", "Shafran, I.", "Narasimhan, K.", "Cao, Y."]
  year: "2023"
  doi: null
  arxiv_id: "2210.03629"
~~~

The block lists only works the manuscript does not already cite.

### Questions for Authors

1. How were the 100 film and book queries chosen from the 423, and what is the part of the fill that was not drawn at random?
2. What instructions do the agent and its sub-agents receive? Are they told to return every match, and what are they told about when to finish?
3. Which two queries return 1,328 and 797 answers from the JEV scan, and what does a manual check of a sample of those answers show?
4. Of the listed matches that neither scan returns, how many are supported by the article text?
5. What data were JEV-9B's decision weights trained on, and how was JEV-9B chosen over the other decision models named in Section 1?
6. Why is the plan that scores only index-retrieved candidates with the decision model not evaluated?

### Minor Issues

- Section 3.2 cites the dense passage retrieval paper for ranking by cosine similarity. That paper ranks by inner product. Cite it for dense retrieval in general, or cite the embedding model's own paper for cosine.
- Section 9 says InferCept retains model state across tool calls. Its contribution is choosing among keeping, discarding and swapping that state during a call. A more exact phrase would help.
- Section 1 says keyword search handles such questions poorly, without a source. QUEST reports this and could be cited there.
- The BM25 parameters and tokeniser, and whether search texts are embedded with the embedding model's query instruction, are not stated.
- Section 3.1 does not say whether the 100 queries are all film and book queries in the evaluation set or a sample of them.
