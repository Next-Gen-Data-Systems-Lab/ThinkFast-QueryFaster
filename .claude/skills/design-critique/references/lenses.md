# Critique lenses

Questions to put to a design or to completed work, grouped by the kind of
failure they catch. Go through every lens. For each question that exposes a
problem, write a finding; for each that does not, note in the decision table why
the choice holds.

## Contents

1. Construct validity: does it measure the claim?
2. Fairness between the arms
3. Confounds
4. Cost accounting
5. Data and labels
6. Contamination and leakage
7. Queries
8. Statistics and protocol
9. Logic, consistency and ambiguity
10. Baselines and related work
11. Engine, hardware and implementation
12. Reproducibility
13. Generality
14. Framing and wording

## 1. Construct validity: does it measure the claim?

- Is the task the one the motivation describes, or a convenient stand-in for it?
  Would the motivating user recognize the benchmark task as their problem?
- Does the quality metric reward what the user of such a system wants? Recall
  alone rewards returning everything; what stops that, and is precision or
  reviewing effort part of the claim?
- Does the cost metric match the claimed advantage (latency for an interactive
  user, GPU-seconds for an operator, tokens or dollars for a buyer)? Are these
  conflated?
- Is "the agent's answer" defined the way an agent's user would experience it?
- Does a fixed decision threshold measure the model or its calibration?
- Is a label such as "category" or "included in the review" the same thing as
  "matches the query text" that the model is asked about?

## 2. Fairness between the arms

- Would a proponent of each arm accept its configuration as competent and
  current? What would they change first?
- Does each arm see the same information per document? The same query?
- How much tuning did each arm receive, on what data, by whom? Is the effort
  recorded and comparable?
- Are constraints symmetric? A cap on steps, tokens, context or results for one
  arm with no analogue on the other needs a reason.
- Is one arm using its intended interface and the other an improvised one (for
  example a hand-rolled JSON loop instead of native tool calling; a chat model
  pressed into single-token classification)?
- Are failure-handling rules (retries, salvage, truncation) applied to one arm
  only, and do they add time or remove answers?
- When the arms use different models, is the result attributed to architecture
  anyway?
- Does the matched-budget rule give one arm a resource the other paid for (an
  index, a ranking, a warm cache)?
- Is the comparison made at a budget chosen because it flatters one arm? Is the
  whole cost-quality curve shown for both?

## 3. Confounds

- For each pair compared, list everything that differs. Is it exactly one thing?
- Model family, size, version, quantization, prompt template, context length,
  engine, engine version, GPU, host, batch size, concurrency, time of
  measurement: which vary between the things being compared?
- Could an implementation fault in one arm explain its weakness? What evidence
  rules that out beyond the absence of an error?
- Is an observed effect of a setting (snippet length, k, stop rule) separable
  from the others that changed with it?
- Does the order in which variants were developed mean later ones benefited from
  fixes earlier ones did not get?

## 4. Cost accounting

- What exactly is timed, from where to where? Is it the same boundary for both
  arms?
- Which fixed costs are excluded (model load, index construction, corpus
  embedding, tokenization, data loading, warm-up)? Who would pay them in
  practice, and how often?
- Is the amortization assumption stated (one query, or many over the same
  corpus)? Does the conclusion flip under the other assumption?
- Are single-stream latency and shared-GPU cost kept apart?
- Are rates measured in one setting applied in another (a throughput measured
  with many queries batched, used to predict one query alone; a rate from one
  dataset applied to another)?
- Is memory measured, or is a reservation being reported as a requirement?
- Are extrapolated numbers labelled as such?

## 5. Data and labels

- Why these collections, and what was considered and rejected? Is the set
  diverse enough for the claim's scope, or are they near neighbours?
- How were labels produced? What is their known error rate? Would a careful
  human agree with the label from the truncated text the model sees?
- Is the answer set really complete, or complete only within a pre-filtered
  pool (a candidate pool produced by a keyword search is already a retrieval
  step)?
- What is the distribution of answer-set sizes and prevalence? Is the claim
  restricted to the range covered?
- Does truncation remove the evidence for a share of positives? How large a
  share?
- Are corpus sizes large enough to be in the regime where the question matters?
  At small N, is a scan trivially affordable?
- Is one random sample with one seed being treated as the dataset?
- Are development and evaluation data separated?

## 6. Contamination and leakage

- Are the documents, labels or queries likely to be in the training data of any
  model used? Old, famous public datasets usually are.
- Were the decision models trained or tuned on data resembling the evaluation
  sets? What do their authors report?
- Does the text shown to a model contain the label or a proxy for it?
- Do the queries restate the label definitions in words the documents share?
- Does the retrieval embedding model have the same exposure, and does that
  favour the agent or the scan's reading order?

## 7. Queries

- Who wrote them, when, and with what knowledge of results?
- Are they representative of what a real user would ask, in length and
  specificity?
- Is there one phrasing per information need? How much does recall move under
  paraphrase, for each arm?
- Are query types balanced, and is each large enough to report alone?
- Does the query style suit one arm's interface more than the other's?

## 8. Statistics and protocol

- How many independent units are there really (queries, reviews, corpora)?
- Is there any estimate of run-to-run variance? One run per configuration
  cannot distinguish an effect from noise.
- Are intervals or tests reported for the comparisons the claims rest on? Are
  they paired where the design is paired?
- How many variants were tried? Is the reported best one the best of many, and
  is that selection accounted for?
- Were thresholds, prompts or settings chosen on the data they are reported on?
- Were hypotheses and the analysis fixed before the results were seen? Which
  analyses were added afterwards?
- Is an average hiding a split, with a few queries driving the mean?
- Are excluded or rerun results accounted for, with the rule that excluded them?

## 9. Logic, consistency and ambiguity

- Does each conclusion follow from the evidence presented for it?
- Are there contradictions between sections, tables and text, or between the
  document, the code and the result files?
- Do the numbers reconcile (totals, rates times time, percentages of stated
  counts)?
- Is any term used in two senses ("recall", "step", "cost", "time", "scan",
  "strongest")?
- Is any procedure underspecified enough to be implemented two ways?
- Is anything circular, or does a comparison quietly assume what it sets out to
  show?
- Are causal words ("because", "the bottleneck is") backed by an intervention,
  or only by a correlation?
- Is a negative or surprising result explained, or explained away?

## 10. Baselines and related work

- What would the field's default solution to this task be, and is it included?
- Are simple baselines present (keyword search, embeddings alone, a reranker,
  retrieve-then-classify)? If one is close to the proposed method, what is left
  of the contribution?
- Are domain-standard methods for the chosen datasets included?
- Is the agent a recognizable, documented design or a private one?
- Has the comparison been made before? Does this work cite it, differ from it,
  agree with it?
- Is the novelty claim accurate against what the search found?

## 11. Engine, hardware and implementation

- Is the engine version current enough that results describe today's systems?
  Are known defects in that version relevant?
- Do all arms run on one stack? If not, how is the difference bounded?
- Are engine settings tuned for one workload and applied to both?
- Is the hardware typical of the setting the claim is about?
- Have prompts, parsers and loops been tested against adversarial or malformed
  outputs, and are failure rates reported?
- Does the code do what the document says? Check the constants.

## 12. Reproducibility

- Are model revisions, dataset revisions, engine versions, seeds and prompts
  pinned and recorded?
- Can each reported number be traced to a file and a command?
- Are per-item outputs saved so analyses can be redone?
- Could someone outside the team rerun it with the stated resources?

## 13. Generality

- How far beyond the tested models, datasets, sizes and query types is the
  conclusion being stretched?
- Which untested condition is most likely to reverse it (a much stronger agent
  model, a better retriever, a far larger corpus, very rare positives, long
  documents, many concurrent users)?
- Is the conclusion a property of the approaches or of these particular
  implementations?

## 14. Framing and wording

- Do the title, abstract and conclusion claim more than the experiments show?
- Are limitations stated where a reader will see them, with their likely
  effect?
- Is the weaker arm described in terms its proponents would accept?
