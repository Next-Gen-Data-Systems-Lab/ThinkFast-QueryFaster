contract_role: perspective

## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: domain_accuracy
score: not_assessed

### D3: argumentative_coherence
score: not_assessed

### D4: cross_disciplinary_relevance
score: warn
trigger: "an implication for an adjacent field is stated only in passing"

Basis for the score. None of my Phase 1 block conditions holds: the terms the comparison depends on are defined, every cost figure has a unit and a stated list of what it includes, the source of the relevance judgments is explained, and the implications aimed at other communities rest on a citation, a measurement or an argument. Three warn conditions hold. The dependence of the headline cost ratio on load and schedule, which is what an operator needs, is stated in single sentences (W1). The conclusion names cost levers without a stated limit on their effect on recall (W8). Some serving and modelling jargon has no gloss for the other two communities (W11). W2, W3 and W4 are Major from the seat of a reader who must choose a plan; they bear on usability of the comparison and are reported for the synthesizer, and they do not by themselves meet a Phase 1 block condition for D4.

### D5: writing_and_structure
score: not_assessed

### D6: venue_fit_and_contribution
score: not_assessed

## Review Body

### Reviewer Identity

Peer Reviewer 3 (Perspective). I read as an ML infrastructure engineer who does capacity planning and cost accounting for LLM serving of retrieval workloads, and who would have to choose between these plans from this paper. I am an outsider to retrieval evaluation and to statistical method, and I leave the soundness of the measurements, the fit of the cost models and the coverage of the literature to the other seats.

### Confidence Score

4. Serving cost, batching, caching and capacity questions are inside my competence. Evaluation design with incomplete relevance judgments is adjacent to it.

### Calibration Status

`NOT_CALIBRATED`

### Summary Assessment

The manuscript measures, inside vLLM on one H200, where GPU time goes when 100 find-all queries over 10,000 Wikipedia articles are answered by an exhaustive scan with a decision model or by four search agents, and it compares GPU time and recall on listed matches. For an outside reader it is unusually easy to follow: cost quantities have units and stated contents, the serving terms are explained in plain language, and limits are stated where they apply. Several results are directly useful to an operator, in particular that tool run time is negligible, that cached context still costs GPU time during decoding, and that the scan's recall lead disappears at the agents' answer counts.

The paper is less useful as a basis for a choice. The headline ratio of ten compares agents on a fully loaded GPU with a scan the paper itself calls its most expensive, and the reader cannot adjust it to another load because the agent cost model is given without values or error. The scan's extra answers are of unknown value and their review cost falls on whoever receives the list. The plan most deployments would consider first, the decision model applied to an index's top results, is not among the plans. These are repairable, mostly from data the authors already hold.

### Criterion-Bound Judgements

Judgements are local to each criterion and are not totalled or mapped to a recommendation.

| Dimension / criterion | Criterion source | Judgement | Evidence anchors | Rationale | Uncertainty or scope limit | Decision bearing? |
|---|---|---|---|---|---|---|
| D4 accessibility to a reader from one of the three communities | Contract D4; Phase 1 plan | MEETS | S1, S2; W11 | Central terms and cost quantities are defined at or near first use; residual jargon is peripheral | I already know the serving vocabulary, so I may underrate the load on a retrieval-evaluation reader | No; residual items are minor |
| D4 substantiation of claims about other communities | Contract D4; Phase 1 plan | PARTLY_MEETS | W5, W8 | The claim that call-and-token estimates do not answer the question is argued and never quantified; the conclusion's cost levers have no recall counterpart | The paper's own counts give partial support for the first claim | Yes, for the warn |
| Translation of GPU-seconds into operator quantities | Card focus 1 | PARTLY_MEETS | S1; W1, W9, W12 | Elapsed time and index costs are reported; load dependence, memory held and spread across queries are not | Low-load behaviour is unmeasured, so its size is unknown to me as well | Yes |
| Break-even and extrapolation against what was measured | Card focus 2 | PARTLY_MEETS | S4; W6 | Each extrapolation is conditional and says what was not run; only the small-collection direction is worked | none identified | No; scope is stated |
| Stakeholders and deployments covered | Card focus 3 | PARTLY_MEETS | S4; W1, W3, W7, W9, W10 | See Stakeholders under Detailed Comments | Reviewer judgment about which deployments matter | Yes |
| Usable guidance; figures and tables readable alone | Card focus 4 | PARTLY_MEETS | S3, S5, S6; W2, W4 | Figures and tables read alone; guidance is explanatory, and the cost model cannot be applied as given | none identified | Yes |

### S1: Cost quantities carry units and a stated list of what they include

GPU time, elapsed time, tool time and the GPU cost of building and querying the vector index are kept apart, each with a unit, and the text says which is the main measure and that a shared pass is counted once. The caption of Table 3 warns that its language-model row is elapsed time under sharing. A capacity planner can tell what each number does and does not contain, which is rare in papers that report a single cost figure.

**Evidence Anchor**: text: §3.3 "Elapsed latency is a different quantity, since it also includes tool execution and time spent waiting for the GPU."

### S2: Serving mechanics are explained so that a non-serving reader can follow the cost argument

Prefill, decoding, pass, prefix cache, computed tokens, context and fixed cost are each introduced with a one-sentence plain-language explanation before they are used in an equation. A data-management or retrieval reader can follow Sections 4 to 6 without consulting the serving literature.

**Evidence Anchor**: text: §4.2 "A pass with more tokens therefore takes longer, but it shares its fixed cost among more tokens."

### S3: The equal-answer-count comparison changes what the reader concludes

Cutting the scan's list to each agent's answer count shows that the scan's recall lead comes from list length. This is the single result in the paper most likely to change a decision: a reader who only saw 72.1% against 59.6% would conclude that the scan checks articles better, and the column shows that at equal list length it does not.

**Evidence Anchor**: table: Table 4, Same count column

### S4: Limits are stated at the point where they apply

The manuscript says that grouping makes queries wait and that this wait was not measured, that agents were not run at other collection sizes, that no grouped full scan was run, and that the main comparison shows the scan at its most expensive. An operator can see which extrapolations are the authors' measurements and which are not.

**Evidence Anchor**: text: §6.3 "Grouping has a price that GPU time does not show."

### S5: Tool run time is measured and shown to be negligible, with the exception identified

Shell and index time are timed per command under load. The finding that tools take 3 to 10 percent of elapsed time, and that a few process-spawning loops account for nearly all shell time, tells an operator where not to spend engineering effort (faster indexes) and what to guard against (unbounded loops).

**Evidence Anchor**: table: Table 3, Shell commands, BM25 searches and Vector searches rows against the Total row

### S6: The paper shows that a cached token is not free during decoding

Section 6.4 makes explicit that the prefix cache removes prefill work and leaves the per-token cost of reading context, so a long tool output is paid for on every later written token. This is actionable for anyone designing agent tools: output length is a recurring cost and a cache hit rate of 94 to 95 percent does not remove it.

**Evidence Anchor**: text: §6.4 "A long tool output therefore keeps costing GPU time for the rest of the search."

### W1: The headline cost ratio holds for agents at full load, and the reader cannot adjust it to another load

**Problem**: The ratio of about ten compares a scan that fills its own passes one question at a time with agents that share each decoding pass among 10 to 11 concurrent searches. Section 6 says the scan is shown at its most expensive. The matching statement for the agents is missing: they are shown close to their cheapest, because their fixed cost per pass is split among the searches that share it. From the manuscript's own counts, the Shell agent writes 18,300 tokens per query and pays for the equivalent of 1,878 full passes, so a search running alone would pay for roughly ten times as many full passes (my arithmetic; the range across agents is roughly 7 to 10). How much that raises total GPU time cannot be worked out, because the share of the 24 to 27 GPU-seconds that is fixed cost is not reported. The scan has no such dependence on load.

Related operator quantities are also left for the reader to derive. Per-query waiting time is about the same for both plans under the tested schedules (255 seconds of scan time against 252 to 287 seconds elapsed for an agent), while throughput differs by about ten (about 14 queries per GPU-hour against 130 to 150, my arithmetic from §7). A scan divides across GPUs and an agent's chain of steps does not, so on more than one GPU the wall-clock comparison in §7 reverses direction for a single query. None of this is in the abstract or the takeaway, which give the ratio without its condition.

**Why it matters**: An operator with a queue of a dozen concurrent find-all queries is the only reader for whom the ratio of ten applies as stated. One with occasional queries, or with several GPUs, would plan on a different ratio and cannot tell from the paper how different.

**Suggestion**: Minimum: state next to the ratio, including in the abstract, that it holds at 12 concurrent searches on one dedicated GPU, and add a short table of throughput and per-query waiting time for each plan. Stronger: run one agent at one and at four concurrent searches, or report the split of agent GPU time among the terms of Equation 3 so that the reader can rescale the fixed share.

**Severity**: Major
**Evidence Anchor**: text: §7 "The scoring runs batch requests within one question, whereas the agent runs batch requests across questions."
**Confidence**: 4 — core expertise: batching and capacity planning for LLM serving

### W2: The agent cost model is given in form only, so it cannot be applied or checked by a reader

**Problem**: Equations 2 and 3 are presented without values for their coefficients on the tested deployment, without a statement of how far their estimate is from measured GPU time, and without a description of how a reader would obtain the coefficients on another deployment. The manuscript presents this as a feature. No code, trace or instrumentation is said to be available. For scans the paper does give usable rates (24.1 and 30.5 microseconds per computed token, and the cost of small passes); for agents it gives none.

**Why it matters**: The abstract lists the model as a contribution, and the introduction positions the paper against query processors that estimate cost from calls and tokens. A planner or a query optimizer can use a cost model only with numbers and an error bound. As written, the model supports a qualitative reading of Table 2 and nothing a reader could take to their own deployment. Whether the model's fit is adequate is for the methodology seat; my point is that the reader is given no means to find out.

**Suggestion**: Minimum: report the fitted coefficients for this deployment as an example, the estimate's error per query against measured GPU time, and the per-term split of each agent's GPU time. Stronger: describe the measurement needed to fit the coefficients elsewhere and release the per-pass timing hook.

**Severity**: Major
**Evidence Anchor**: equation: Equation 3, the coefficients g_p, f_d, a_d and c_d, for which no fitted value or estimate error is reported
**Confidence**: 3 — core expertise for the planning use; model validation itself belongs to the methodology seat

### W3: The scan's extra answers are of unknown value, and the cost of reviewing them falls on whoever receives the list

**Problem**: The scan's lead is 12.5 points of recall on listed matches, obtained by returning about 29 more answers per query, and two queries return 1,328 and 797 answers. The manuscript says it cannot tell how many of the extra answers are correct. The person or downstream system that receives the list is a stakeholder the main measure leaves out: the plan that costs ten times the GPU time also hands over a list about four times as long, with unknown precision, and someone has to check it. The paper also does not use an advantage the scan has for that person. The scan scores every article at no extra GPU cost, so its operating point can be chosen after the run, whereas an agent's list is fixed. Only one cutoff (0.5) and the agents' counts are reported.

**Why it matters**: The trade the paper offers an operator is ten times the GPU time for 12.5 points of recall. Without any estimate of the precision of the extra answers, the operator cannot value what is bought, and the equal-count result (S3) suggests that at equal list length nothing is bought. The limitation is disclosed, so the claim as worded stands; what is missing is what a decision needs.

**Suggestion**: Minimum: from the scores already held, report scan recall and mean and median answer count at several cutoffs, so the reader sees the whole curve and not two points. Stronger, and the authors' choice given the effort: have a sample of unlisted answers judged, for the scan and for the agents, to bound precision; report the two very large queries separately.

**Severity**: Major
**Evidence Anchor**: text: §7 "two largest queries return 1,328 and 797 answers, 57% of all its answers"
**Confidence**: 3 — adjacent field: evaluation with incomplete judgments, applying general standards

### W4: The comparison assumes a choice between two plans and omits the plan in between

**Problem**: The paper frames the decision as exhaustive scan against search agent. A practitioner's first candidate is neither: take the top k articles from the keyword or vector index and apply the decision model only to those. The manuscript holds everything needed to place this plan on Figure 4. Its own figures give the cost: a JEV scan of 1,000 articles costs 26 GPU-seconds per query, the same as an agent on the full collection, plus an index query of milliseconds. Its recall can be computed without new GPU runs, because the full scan already scored every article for every query and the indexes already exist. Section 9 mentions rerankers of this kind and the plan list does not include one.

**Why it matters**: The paper asks when a scan with a decision model beats agentic search. If a decision model over an index's top 1,000 reaches recall near the full scan at an agent's cost, the practical answer to that question changes, and the reader cannot tell from the manuscript whether it does. The two-plan framing is an assumption about the reader's options that the reader does not share.

**Suggestion**: Minimum: state in §2 that retrieve-then-check plans are outside the study and say why. Stronger: add rows to Table 4 for JEV applied to the top k of each index at a few values of k, computed from existing scores and rankings, with cost from the per-article rate.

**Severity**: Major
**Evidence Anchor**: absence: §3.2 Table 1 and §7 Table 4 — expected a plan that applies the decision model only to the top-ranked articles of the BM25 or vector index; checked §2, §3.2, Table 1, §6, §7, Table 4, §9, §10
**Confidence**: 4 — core expertise: deployed retrieval pipelines commonly use this cascade

### W5: The claim that call-and-token cost estimates do not answer the question is argued and not quantified

**Problem**: The introduction and related work tell the data-management community that estimating cost from model calls and tokens is not enough. The paper never computes such an estimate for its own runs to show how far off it would be. Its own results cut both ways: the scan's cost is described as set by computed input tokens, which is a token count once cache hits are known, while the Shell agent writes 15 to 19 percent fewer tokens than the indexed agents for similar GPU time, which a per-output-token price would miss.

**Why it matters**: This is the paper's main statement to an adjacent community. A reader who builds query optimizers will want to know the size of the error they incur today.

**Suggestion**: From the recorded counts, compute a call-and-token estimate (separate rates for computed input, cached input and written tokens) and report its error against measured GPU time per plan beside the error of Equations 1 and 3.

**Severity**: Minor
**Evidence Anchor**: text: §9 "These systems estimate cost from model calls and tokens."
**Confidence**: 3 — adjacent field: familiar with token-priced cost accounting, less with the cited optimizers' internals

### W6: The break-even discussion covers only smaller collections

**Problem**: Section 7 works the direction in which the scan becomes cheaper and stops there. Most operators hold collections larger than 10,000 documents, and the benchmark's own collection has 325,505 articles. At the stated 25.5 ms per article a JEV scan of that collection would cost about 8,300 GPU-seconds, or 2.3 GPU-hours, per query (my arithmetic, using the proportionality the manuscript asserts). The manuscript says agent cost at other sizes is unknown, and it is silent on how agent recall would move on a collection where listed matches are a far smaller share than in the constructed one; it does note that the constructed collection holds more known matches than a random sample would.

**Why it matters**: The introduction asks when a scan beats an agent. The paper answers at one size and extrapolates toward the sizes where the question matters least.

**Suggestion**: Add the scan's cost at the benchmark's full size as a worked figure, and say explicitly that the direction of change of agent cost and agent recall with collection size is not known from these runs. The scope limit is already in §10; this is a matter of completing it.

**Severity**: Minor
**Evidence Anchor**: text: §7 "below that size the scan would be cheaper"
**Confidence**: 4 — core expertise: capacity extrapolation

### W7: Transfer from public Wikipedia film and book articles to other collections is not discussed

**Problem**: All queries concern films and books, and all articles are public Wikipedia pages of about 800 tokens that the models may have seen in training. On a private collection an agent cannot draw on prior knowledge to word its searches, and both models may judge unfamiliar content differently. Articles were also chosen to fit one request, which excludes long documents. The conclusion limits claims to one collection but does not name these properties as limits.

**Why it matters**: The deployments where an operator pays for this kind of query are mostly private collections with longer documents.

**Suggestion**: Name these properties in §10 as limits on transfer. No new experiment is needed for the claims as scoped.

**Severity**: Minor
**Evidence Anchor**: absence: §3.1 and §10 — expected a statement on whether results from public Wikipedia film and book articles transfer to private or longer-document collections; checked §3.1, §3.2, §7, §10
**Confidence**: 3 — general deployment experience; no measurement of the effect is known to me

### W8: The conclusion names ways to cut cost without saying what they do to recall

**Problem**: The conclusion tells the reader that a scan becomes cheaper by reading fewer articles and an agent by writing less and keeping conversations short. Neither lever was varied. Reasoning takes 66 to 74 percent of agent GPU time and no run limits or disables it; no run shortens tool output; a scan that reads fewer articles is no longer exhaustive (see W4). The cost side of each lever follows from the equations. The recall side is not addressed.

**Why it matters**: A reader may act on the levers. The manuscript elsewhere shows that the cheaper plan finds fewer listed matches, so cost levers without a recall statement invite a wrong inference.

**Suggestion**: Add one sentence stating that the effect of each lever on recall was not measured, or add a run with a reasoning limit.

**Severity**: Minor
**Evidence Anchor**: text: §10 "an agent by writing less and keeping its conversations short"
**Confidence**: 4 — core expertise: cost levers in agent serving

### W9: GPU memory held by each plan is not compared

**Problem**: The agents' server is given 78 percent of a 140 GiB GPU so that its cache can hold 12 full conversations, and the vector agents hold another 15 percent for the embedding server throughout. The memory setting of the scan servers is not given. GPU-seconds therefore treat a plan that occupies most of the card as equal to one that may need little more than the 14.8 GiB of weights.

**Why it matters**: On shared hardware, memory held decides what else can run on the card, and an agent's concurrency, on which its low GPU time per query depends (W1), is bounded by that memory.

**Suggestion**: Report the memory given to each scan server and the peak cache use of each plan, and say whether scans and agents were, or could be, run on the same card together.

**Severity**: Minor
**Evidence Anchor**: text: §3.3 "enough for 12 conversations at the limit"
**Confidence**: 4 — core expertise: GPU memory budgeting

### W10: The operating cost of giving a model a shell is outside every measure

**Problem**: The agents run model-written shell commands over text they did not write. The files are read-only, and the paper reports that some commands start several processes for each of 10,000 files. An operator must sandbox this, cap its CPU use and treat article text as untrusted input to a process that can act. A scan returns one probability per article and carries none of this.

**Why it matters**: This cost falls on the operator's platform and security staff and does not appear in GPU-seconds or elapsed time. It does not affect any measurement in the paper.

**Suggestion**: One sentence in §3.2 on how commands were confined, and one in §10 noting that the comparison leaves this cost out.

**Severity**: Minor
**Evidence Anchor**: text: §3.2 "The shell provides the standard Unix tools"
**Confidence**: 4 — core expertise: operating agent workloads

### W11: Some serving and modelling terms have no gloss for the other two communities

**Problem**: CUDA events, structured output, softmax and log-probability, calibrated temperature, top-p and top-k, and requests in flight are used without a short explanation, and the hardware limits on the coefficients are given only by reference. The word search is used both for one agent's whole run on a query and for a single index lookup.

**Why it matters**: None of these blocks understanding of the comparison. They slow a retrieval-evaluation or data-management reader in §3.3 and §4.1.

**Suggestion**: Add a clause for each at first use, and use a different word for an agent's run on a query.

**Severity**: Minor
**Evidence Anchor**: text: §3.3 "We time every pass inside the engine with CUDA events and count each pass once"
**Confidence**: 3 — I know these terms, so I am estimating another reader's difficulty

### W12: Agent cost and elapsed time are given as one value per agent, with no spread across queries

**Problem**: A scan costs the same for every query and is known before it runs. An agent's cost depends on how long it searches, and 2 of the 400 searches ran to the 250-reply limit. The figures and tables give one per-query value per agent.

**Why it matters**: Capacity is planned on the upper end of demand. Predictability is a property on which the two plans differ and the paper does not show it.

**Suggestion**: Report the median and an upper percentile of GPU-seconds and elapsed time per query for each agent. I make no comment on statistical treatment, which is outside my seat.

**Severity**: Minor
**Evidence Anchor**: figure: Figure 1, panel (a), one GPU-seconds value per agent with no spread across queries
**Confidence**: 3 — core expertise for the planning need; statistical reporting is a stated blind spot

### Detailed Comments

#### Assumption Audit

- **Explicit assumptions**: Cost is GPU time on one dedicated GPU; quality is recall on listed matches; the scan is ungrouped in the main comparison. All three are stated and scoped. From an operator's seat the first is a reasonable primary measure for a batch workload and an incomplete one for a shared or interactive deployment (W1, W9).
- **Implicit assumptions**: (1) The reader's choice is between an exhaustive scan and an agent (W4). (2) Queries arrive together and the GPU is kept busy; all 100 queries are available at the start of every run, which favours the agents' sharing of passes and hides queueing for the scan (W1). (3) The receiver of the answers values every listed match equally and bears no cost for list length (W3). (4) The collection is static, public and made of documents that fit in one request (W7). (5) A fixed cutoff of 0.5 is the scan's operating point, while each agent chooses its own answer count.
- **Paradigmatic assumptions**: The paper combines the systems-measurement habit of counting resource time on one machine with the retrieval-evaluation habit of scoring against a fixed list of judged items. Neither tradition prices the comparison at the margin. Read as a purchase, the JEV scan costs about 230 more GPU-seconds per query than the Vector agent for 12.5 points of recall on about eight listed matches per query, which is on the order of one additional listed match per query (approximate, since recall is averaged per query). Stating the comparison that way would serve a reader who has to justify the spend.

#### Cross-Disciplinary Connections

- **Parallel research**: High-recall retrieval for legal discovery and for screening studies in systematic reviews treats the same task, finding every relevant document, and measures it as recall reached for a given review effort, with explicit attention to the stopping decision. The example in §5.1, where the agent finds the match in four replies and spends twenty more checking, is that field's stopping problem.
- **Borrowing opportunities**: Cost-effectiveness analysis from health economics offers two tools that fit Table 4 directly: incremental cost per unit of effect between adjacent options, and removal of dominated options. On the reported numbers the Shell and BM25 agents have lower recall than the Both agent at no lower GPU time (adding the 190 GPU-second index build leaves the Both agent level with the Shell agent's cost), and the text does not say so.
- **Methodological borrowing**: Gain curves from the high-recall retrieval literature (recall against number of documents reviewed) would replace the two points per plan with a curve for the scan, at no GPU cost (W3).

#### Practical Impact

- **Real-world application**: Three results can be used as they stand: tool run time is not worth optimising (S5); tool output length is a recurring decoding cost even at a 94 to 95 percent cache hit rate (S6); a scan's list length, and not its checking, produces its recall lead here (S3). The scan rates per computed token let a reader price a scan of their own collection.
- **Implementation feasibility**: Grouping queries requires holding them, and the wait is unmeasured, as the paper says. The agent setup requires a sandboxed shell (W10) and most of a large GPU's memory (W9). The vector index must be rebuilt as the collection changes; at 190 GPU-seconds per 10,000 articles this is about 19 ms per article, close to the cost of one scan check, which is worth a sentence for readers with changing collections.
- **Stakeholders**: The paper assumes the actor is an operator who owns a dedicated GPU, has a batch of queries in hand and minimises total GPU time. Costs outside the main measure fall on: the user who waits (disclosed for grouping in §6.3; for the ungrouped scan the hundredth query in the queue finishes after 7.1 hours, which follows from §7 and is not said); the receiver of the answer list, who must check answers of unknown precision (W3); and the operator's platform staff, who carry memory reservation and shell confinement (W9, W10). Deployments the measures do not cover: a lightly loaded or interactive service (W1); several GPUs (W1); a reader who buys tokens from a provider and not GPU time, for whom the paper's counts imply roughly 1.4 to 1.9 million prompt tokens sent per agent query against 8.4 million per scan query (my arithmetic from §5.4), so the ratio depends on the price of cached input and of written tokens; and private or long-document collections (W7).

#### Broader Implications

- **Ethical dimensions**: None specific to this study. The data are public encyclopedia articles and a public benchmark.
- **Social impact**: The work bears on compute and energy use for a common workload. GPU-seconds are a reasonable stand-in, and the paper does not claim more.
- **Future directions**: The agent's cost at varying load; the decision model over an index's top results; a reasoning limit as a cost lever; judged samples of unlisted answers; one larger collection.

### Cross-Disciplinary Reading Recommendations

- Cormack and Grossman (2014), on evaluating technology-assisted review protocols in electronic discovery. Legal informatics. Relevant to W3 and to the stopping behaviour in §5.1: it frames find-all retrieval as recall reached per unit of review effort.
- Drummond and co-authors, Methods for the Economic Evaluation of Health Care Programmes. Health economics. Source for incremental cost-effectiveness and dominance as applied in the comments above to Table 4.
- Dean and Barroso (2013), The Tail at Scale. Datacenter operations. Relevant to W12: why planning uses the upper end of the latency distribution and not its mean.
- Kang and co-authors (2017), NoScope. This one is from the paper's own data-management community, in video analytics; I include it because it is a well-known statement of the cheap-filter-then-expensive-model cascade behind W4.
- [UNVERIFIED] search lead: the TREC Total Recall track overviews (around 2015 and 2016) for stopping rules and recall-effort reporting in find-all tasks. I have not checked titles or authors.

~~~yaml suggested-references
- title: "Evaluation of machine-learning protocols for technology-assisted review in electronic discovery"
  authors: ["Cormack, G. V.", "Grossman, M. R."]
  year: "2014"
  doi: null
  arxiv_id: null
- title: "Methods for the Economic Evaluation of Health Care Programmes"
  authors: ["Drummond, M. F.", "Sculpher, M. J.", "Claxton, K.", "Stoddart, G. L.", "Torrance, G. W."]
  year: "2015"
  doi: null
  arxiv_id: null
- title: "The Tail at Scale"
  authors: ["Dean, J.", "Barroso, L. A."]
  year: "2013"
  doi: "10.1145/2408776.2408794"
  arxiv_id: null
- title: "NoScope: Optimizing Neural Network Queries over Video at Scale"
  authors: ["Kang, D.", "Emmons, J.", "Abuzaid, F.", "Bailis, P.", "Zaharia, M."]
  year: "2017"
  doi: null
  arxiv_id: "1703.02529"
~~~

### Questions for Authors

1. What is an agent's GPU time per query when one search runs alone, or four? If that was not run, what share of the 24 to 27 GPU-seconds per query is the fixed-cost term of Equation 3?
2. Using the scan scores and index rankings you already hold, what recall does JEV reach when it is applied only to the top 1,000 articles of each index, and at smaller k?
3. For the two queries that return 1,328 and 797 answers, has anyone inspected a sample of the unlisted answers? What did they look like?
4. How much GPU memory was given to each scan server, and what was the peak cache use of each plan?
5. Will the per-pass timing instrumentation and the run records be available to readers?

### Minor Issues

- Table 4: the header Same count (%) sits in the agents' rows and reads as a property of the agent. A header naming the JEV scan would prevent the misreading without the caption.
- Abstract and §7 takeaway: add the condition of 12 concurrent searches on one GPU beside the phrase about one-tenth of the cost.
- §1: the statement that keyword search handles such questions poorly has no citation; the benchmark papers already cited would serve.
- §7: the phrase about needing at least the 7.1 hours of GPU time would be clearer as a statement of wall-clock time on one GPU.
- Table 1 caption refers to the caching study before the text introduces it.
- §8: finding numbers restart at 1 under each research question, which makes them awkward to cite.
- §5.3: a per-article figure for building the vector index would help readers whose collections change.
