# Decision inventory

Every decision a scan-versus-agent study has to make. `experiment-design` fills
one row of the design's decision table for each; `design-critique` reviews each.

No value is suggested here on purpose. Earlier experiments in this project are
considered wrong, so nothing is inherited from them, and round numbers that
"feel standard" are not evidence. The right-hand column says what to weigh.

Add rows for anything not listed. A decision missing from this file is still a
decision.

## Contents

- A. Claim and scope
- B. Task and ground truth
- C. Datasets
- D. Queries
- E. Scan arm
- F. Agent arm
- G. Parity between the arms
- H. Engine and hardware
- I. Metrics and cost
- J. Statistics and protocol
- K. Baselines and ablations
- L. Reporting

## A. Claim and scope

| Decision | What to weigh |
|---|---|
| Exact claim(s) to test | Falsifiable; no stronger than the arms and data can support |
| What "beats" means | Recall at equal cost, cost at equal recall, or a whole cost-quality frontier |
| Regime: corpus sizes and answer-set sizes | Where the question is actually open; a tiny corpus makes scanning trivially cheap |
| One query at a time, or a workload of many queries over one corpus | Changes amortization of index, model load and shared document passes |
| Static corpus or one that changes | An index has build and maintenance cost; a scan has none |
| One GPU or several | A scan parallelizes trivially; a single agent query does not |
| Interactive latency or batch throughput as the goal | Decides the cost unit and the concurrency setting |

## B. Task and ground truth

| Decision | What to weigh |
|---|---|
| Definition of "matches the query" | Must be decidable from the text a model is shown |
| Requirement that answer sets be complete | Recall is meaningless against pooled or sampled judgments |
| Label source, and how noisy it is | Would a careful human agree with the label, reading what the model reads? |
| Retrieval unit (document, passage, record) | Must be the same unit for both arms and for the labels |
| How much of each document is read | Truncation changes the task; cost grows with length |
| Cleaning and filtering of documents | Can remove or leak label information |
| What happens when the evidence lies beyond what is read | Counted as a miss, excluded, or measured separately |

## C. Datasets

| Decision | What to weigh |
|---|---|
| Which collections, and how many | Fit to the motivating use; diversity sufficient for the claim's scope |
| Role of each (development, evaluation, scale) | Evaluation data must not be used for tuning |
| Domains covered | Whether the conclusion is meant to generalize across them |
| Corpus sizes | Span the regime of the claim, including where a crossover is predicted |
| Sampling method and seeds | More than one sample if sampling is used |
| Answer-set size and prevalence distribution | Controlled or at least reported; the agent's difficulty depends on it |
| Exposure of the data to the models' training | Famous public datasets are probably memorized, labels included |
| Licence, access and build time | Obtainable and usable in the time available |

## D. Queries

| Decision | What to weigh |
|---|---|
| Source of query text | Real user needs vs written by the team; who wrote them and when |
| Number of queries | Enough for the planned interval or test |
| Query types and their balance | Each type large enough to report alone |
| Whether queries may be revised after results are seen | They should not be; if they are, for every arm with reruns |
| Query length and specificity | Affects each arm differently |
| Sensitivity to paraphrase | Whether to measure it |
| Same query text for both arms | And whether the agent may rewrite it |

## E. Scan arm

| Decision | What to weigh |
|---|---|
| Model(s) | A purpose-built decision model, a general model used as a classifier, or both |
| How a decision is read out | Single restricted token, trained head, generated answer; cost and calibration differ |
| Prompt wording, and query before or after the document | Affects quality and what can be cached or shared across queries |
| Decision threshold | Fixed in advance, or tuned on held-out data only |
| Calibration | Whether scores are comparable across queries |
| Batch size and concurrency | Throughput saturates; where, on this hardware? |
| Order in which documents are read under a budget | Any ordering uses a retrieval step whose cost must be accounted |
| Context length | Memory per sequence, and truncation |

## F. Agent arm

| Decision | What to weigh |
|---|---|
| Model | Same as the scan's for a controlled comparison; strength relative to current practice |
| Loop design | Custom, native tool calling, or an established framework a reader would recognize |
| System prompt | Who wrote it, how much it was iterated, on what data |
| Retrieval tool(s), retriever and index | Retriever quality bounds the agent; index cost is part of the arm |
| Results per search | Fixed or agent-chosen; interacts with context length |
| Text shown per result | Must be justified against what the scan reads |
| Whether results repeat across searches | Paging deeper vs seeing duplicates |
| What the agent remembers between steps | Full transcript, summary, or latest results; drives context growth |
| Step limit | A cap that binds turns the agent into a function of the cap |
| Stop rule | The agent's own judgment, an external rule, or both |
| Reply length cap | A cap that binds truncates answers |
| Handling of malformed or truncated replies | Retries and repairs cost time and shape results; must never silently end a run |
| Sampling temperature; reasoning or "thinking" mode | Determinism vs quality; reasoning tokens are cost |
| Context window | Memory and prefill cost per step |
| Queries in flight | Latency measurement vs cost measurement |
| How "the agent's answer" is defined | The set it marks, the set it returns at the end, or something else |

## G. Parity between the arms

| Decision | What to weigh |
|---|---|
| Same model in both arms, or not | Otherwise model quality and architecture are confounded |
| Text seen per document by each arm | Different evidence means different tasks |
| Prompt-engineering and tuning effort per arm | Budgeted and recorded |
| Data each arm is tuned on | Development data only |
| Which fixed costs are counted, for which arm | Model load, index build, corpus embedding, warm-up |
| Whether each arm's set-up would be endorsed by its proponents | Ask what they would change first |
| Failure handling counted in time and in answers | Symmetric treatment |

## H. Engine and hardware

| Decision | What to weigh |
|---|---|
| Inference engine | Support for the chosen models; batching and caching behaviour |
| Engine version | Current enough to describe today's systems; known defects |
| Whether all compared arms run on one stack | Timings across stacks are not comparable |
| In-process or server | What overhead is inside the measurement |
| Precision and quantization | Same for both arms |
| Engine settings (concurrency, tokens per step, memory fraction, caching, compilation) | Tuned per workload or shared; either way stated |
| GPU model and count | One device model for everything compared; availability on the cluster |
| Variation between hosts and runs | Measured, with repeats |
| Warm-up and what is excluded from timing | Same boundary for both arms |

## I. Metrics and cost

| Decision | What to weigh |
|---|---|
| Headline quality metric | Recall, with what guards against returning everything |
| Secondary quality metrics | Precision, F1, effort-based screening metrics |
| Cost unit | Wall seconds, GPU-seconds, tokens, dollars; matches the claimed advantage |
| Budgets at which arms are compared | A range or a curve, not one point picked after the fact |
| Common unit between arms | For example, scan decisions per agent step; define it exactly |
| Memory metric | What the workload needs, not what the engine reserves |
| Throughput metric | Documents or tokens per second, under which concurrency |
| Costs left out, and why | Stated explicitly |

## J. Statistics and protocol

| Decision | What to weigh |
|---|---|
| Unit of analysis | Query, corpus, or sample |
| Number of units | Sufficient for the effect sizes of interest |
| Repeats and seeds per configuration | Needed to separate effect from noise |
| Interval or test | Paired where the design is paired |
| Multiple comparisons across variants | How the best-of-many problem is handled |
| Development / evaluation split | Fixed before any tuning |
| Predictions written before running | Recorded in the design |
| Rule for excluding or rerunning a run | Written before it is needed |

## K. Baselines and ablations

| Decision | What to weigh |
|---|---|
| Non-LLM baselines | Keyword search, embeddings alone, rerankers |
| Cheaper-scan baselines | Retrieve-then-classify; cascades with a cheap proxy |
| Domain-standard baselines for the chosen data | What practitioners in that domain already use |
| A recognizable, strong agent baseline | So the agent is not a private strawman |
| Ablations over the decisions most likely to move the headline | On both arms |

## L. Reporting

| Decision | What to weigh |
|---|---|
| Breakdowns | By dataset, query type, answer-set size |
| Treatment of negative and null results | Reported |
| What is released (code, prompts, per-item outputs, pins) | Enough to rerun and reanalyze |
| Where estimates stand in for measurements | Labelled |
