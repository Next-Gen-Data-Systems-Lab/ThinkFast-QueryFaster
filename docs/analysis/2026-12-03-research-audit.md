# Research audit and experiment priorities

The current evidence supports a useful conference-style measurement report with a staged GPU cost model. It does not yet establish a prospective optimizer that selects the cheapest strategy at a common quality target. The revised [report source](../../paper/main.tex) develops scan, shell, retrieval, batching and caching, then the consolidated model and its conditional best case. The main report uses reasoning-enabled agents. All historical data and the previous draft remain available.

## Evidence examined

The audit inventories all 145 settings files, covering practice, final, recorded, concurrency, instrumentation, reranking, caching and embedding experiments. All identify the same collection SHA-256, which matches the local collection. The corpus has 10,000 articles; development and evaluation have 47 and 100 disjoint query identifiers. Their gold sets share two documents. Evaluation contains 831 query–document matches over 819 distinct documents. Selecting the collection using every query's gold list creates a relevance-enriched evaluation collection. It does not expose labels to the agent, but it limits natural-corpus generalization.

The fresh numerical audit streams the retained traces for all 12 main agent servers, both full scans, the two additional BM25 concurrency runs, two matched-concurrency scan runs and six cache runs. It selects reasoning-enabled requests by their client identifiers. Those main requests account for 1,200 searches, 57,313 model requests and 2,929,223 token-bearing passes. Every selected step's aggregate uncached prompt tokens agrees with its recorded input work. Ten searches reach a step or context limit; all remain in the means. Raw GPU totals reproduce the existing breakdown tables after rounding.

The earlier `final` runs and later `rec` runs are different experimental stages. They must not count as interchangeable additional repeats without checking their settings, instrumentation and code snapshots. The retained request files from older `check` and L40S stages do not include the raw pass traces needed to repeat the present analysis. The old four-constant physical model, current three-constant decode model and current query-level accounting are separate formulations. Historical claims about one do not validate another.

The current protocol and executable code were inspected together: data construction, sampling, stopping limits, serial sub-agents, retrieval, prefix-cache scheduling, pass recording, allocation and quality analysis. This audit does not independently recompute every historical result or every line of archived model code. The inventory records available files so missing evidence remains visible. The midterm report is historical motivation; its numerical results are outside the current evaluation.

## New independent calculations

All detailed values are in [paper-audit.json](paper-audit.json). Run `python -m thinkfast.paper_audit --output docs/analysis/paper-audit.json` from the repository root, using the project's local environment. This reads local results and submits no experiments.

### Frozen decode calibration

Fit only the first reasoning-enabled Shell repeat. The target is the raw duration of passes containing only writers, before allocation or occupancy normalization:

\[
\widehat t_p = f_d + a_d n_p + c_d\sum_i K_{pi}.
\]

The coefficients are 4.7464 ms per pass, 0.09042 ms per request, and 10.4992 ns per context token. Calibration uses no retrieval run and no test server. Coefficients remain fixed in every test below. A comparison baseline charges a fixed rate per decode row, calibrated on the same observations.

| Held-out condition | Median absolute pass error | Aggregate signed error | Decode-row-only aggregate error |
| --- | ---: | ---: | ---: |
| Other main 12-search runs | 2.84–5.18% | −1.22 to +3.83% | −3.81 to +23.85% |
| BM25, admission 1 | 10.66% | −10.01% | −79.00% |
| BM25, admission 32 | 3.75% | +1.56% | +43.73% |

This is stronger validation than fitting a model to the same totals it then reconstructs. It is still retrospective: the dataset informed model development. It validates engine cost conditional on observed context, occupancy and generated work. It does not predict an unseen query's steps or output length. Millions of correlated passes do not supply millions of independent experiments.

### Held-out scan calibration

For each scan, calibrate an intercept plus computed-token slope on passes of at least 2,049 tokens from the first 50 complete queries. Test on all passes from the remaining 50. The script verifies that no pass mixes calibration and test requests.

| Scan | Intercept | Input slope | Held-out median pass error | Held-out aggregate error |
| --- | ---: | ---: | ---: | ---: |
| JEV | 6.381 ms | 29.585 µs/token | 0.779% | −0.030% |
| Qwen | 3.548 ms | 23.632 µs/token | 0.854% | +0.091% |

A token-only model also predicts aggregate time within 0.1%. Saturated input runs therefore support a simple model but do not, by themselves, establish the need for a pass intercept. These are two halves of one run per model, so temporal stability and independently restarted servers remain separate questions.

### Instrumentation and quality checks

Re-executing the retained `ovh1_1on` classify and Qwen scan checks reproduces exact matches against vLLM's iteration log for 52,763 and 157 token-bearing passes. All 6,004 classify requests and 1,500 scan requests appear, cached-prefix offsets and input counts agree, and no negative intervals occur. The request-timer checks report small differences; one extra writing pass follows classify replies in these traces. These checks validate the measurement implementation on those workloads. The older 172,629-pass validation claim was not repeated because the required set of traces is absent.

Re-executing the loss and matched-answer analysis reproduces the existing tables. Its paired intervals first average each query across the three repeats. The new recall intervals resample queries after averaging their repeats; they condition on the observed model samples. They do not estimate variation from future independent server runs.

## Reviewer concerns and concrete corrections

| Severity | Concern and evidence | Correction in the report | Additional evidence needed |
| --- | --- | --- | --- |
| CRITICAL | **Explaining an execution differs from predicting it.** Input/output volumes, contexts, occupancy and prefill rates came from the same traces as the reported agreement. | Label accounting identities and conditional predictions; add frozen raw-duration tests. | Forecast workload from development data, then test whole-query cost and strategy selection prospectively. |
| CRITICAL | **Strategies return different answer volumes and coverage.** Default JEV returns 37.5 articles/query; agents return 8–9. Incomplete labels prevent reliable precision estimates. | Present the cost–coverage trade-off. Describe matched answer counts as retrospective. | Deployable development-selected operating points, quality curves, and pooled manual judgments or another defensible precision measurement. |
| MAJOR | **The strongest simple comparator is missing.** A fixed retriever plus batched decision model can avoid agent generation while examining a small candidate set. | Identify it as a required comparison; avoid a blanket claim that adaptive agents dominate alternatives. | Run BM25/vector candidates plus Qwen and JEV judging with tuned candidate budgets. |
| MAJOR | **Admission and cache reuse are entangled with strategy.** Main scans admit 32 requests; agents admit 12 searches. Occupancy normalization depends on each run's fitted floor. | Lead with raw totals; report concurrency sensitivity and cache grouping separately. | Common admission sweeps, controlled cache state and resident memory, with independent repeats. |
| MAJOR | **The decode equation is not yet a complete predictive engine model.** It omits mixed passes, input attention/length effects and small-pass launch regimes. | State its domain and show the single-conversation error. | Context × occupancy × prefill-size microbenchmarks and component ablations. |
| MAJOR | **The physical split is an interpretation of a fit.** Context and occupancy correlate; the intercept absorbs fixed work beyond weight reads. | Remove causal weight-loading claims and universal percentage-saving limits. | Controlled interventions and, if making kernel claims, a kernel profile. |
| MAJOR | **The attribution credit was overstated.** StepSplit treats energy and includes a scheduler correction for continuous batching; the local code allocates time on the observed schedule and rescales mixed passes. | Explain the local rule, conservation and sensitivity; remove “without modification” and fairness implications. | Compare allocation alternatives; implement scheduler replay only if claiming counterfactual attribution. |
| MAJOR | **Index and embedding measurements use a different estimand.** NVML utilization integration measures busy time; agent intervals measure time between queue marks. A second server shares the GPU. | Mark the combined budget approximate and report isolated embedding/index costs separately. | Instrument both servers together and measure co-serving contention and actual occupied/reserved time. |
| MAJOR | **Scale and best-case claims exceeded the experiment.** One collection size cannot establish constant agent work or a reliable crossover; infinite batching violates memory limits. | Define quality-constrained feasible minimization and a partial hardware floor for specified work. | Corpus-size sweeps and held-out decisions under the same quality constraint. |
| MAJOR | **An interval containing zero does not prove equality.** Several matched-budget differences remain unresolved. | Replace equivalence language with unresolved differences; retain the BM25/Qwen difference whose interval excludes zero. | A predeclared equivalence margin and adequate power if equivalence is a research claim. |
| MINOR | **Provenance and conventions drifted.** The plan linked removed analysis files; bibliography had unverified inherited references; tie ordering in the quality code is descending article id. | Add current evidence links and retain historical decisions as historical. Use pinned model revisions. | Release a manifest with code/data/model hashes and trace retrieval instructions. |

These critiques concern claim strength and identification, not a requirement to rerun everything. The existing instrumentation, cache ablation and repeated agent trajectories remain useful evidence. The report should earn its argument from those observations while keeping unsupported extrapolations out of the headline claims.

The relevant editorial principles are claim–evidence alignment (1), precise terminology (2), mechanism and implication in headings (3), structural reframing (5), and evidence before a final introduction (1). The revisions apply them by rebuilding the argument around execution strategies rather than a list of measurements.

## Minimum experiment sequence

### Priority 1  Establish the engine model's domain

Use pinned checkpoints and vLLM, identical GPU memory allocation and graph settings, and independent restarted-server trials in randomized order. Vary active writer counts 1, 4, 12 and 32; contexts approximately 1k, 8k, 32k and 64k; and prefill chunks 0, 512, 2,048 and 8,192 tokens where memory permits. Declare infeasible combinations rather than evicting silently. Record actual cache occupancy, preemptions, host timing and both input and output rows. Use at least three independent trials per selected condition; choose repetition count from observed run-level variance and a predeclared error tolerance.

Calibrate a declared subset once. Compare token-only, fixed-plus-occupancy, fixed-plus-context, the full decode formula, and a mixed-pass extension. Evaluate signed total error, median and p95 absolute pass error, and residuals by context, occupancy and prefill size. Cluster uncertainty by independently executed trial. Keep admission one as a visible stress case. The current ~10% miss is a useful target for explaining a regime boundary, not a reason to discard the experiment.

### Priority 2  Add an executable quality-controlled baseline

Compare exhaustive Qwen and JEV scans, Shell, adaptive indexed agents, and fixed BM25/vector retrieval followed by batched Qwen/JEV judgments. On development queries choose candidate budgets such as 20, 50, 100 and 200 documents, deduplication, and score thresholds. Freeze them before evaluation. Report raw GPU time, makespan, mean and tail query latency, listed-match recall and answer count. For claims about useful answer quality, pool and blind-judge returned items, with a documented sampling/weighting scheme and agreement assessment. Include failures and zero-answer queries.

The offline scan scores already allow inexpensive exploratory ranking curves. They cannot establish the integrated runtime, co-serving contention, changed agent behavior, or a deployable policy that borrows an agent's realized answer count. Use those curves to select a small experiment, not as a replacement for it.

### Priority 3  Test prospective query cost

The development practice runs use the same shell prompt as the main runs, so they offer an initial workload-model training source after checking all other settings. Predict computed input, generated tokens, step counts, tool calls and context growth from query/corpus features. Separate workload-prediction error from engine error. Freeze both models before collecting new test queries; the existing 100 queries have already informed the analysis. Compare predicted versus measured total cost and, only at admissible quality targets, the selected strategy against the measured best eligible strategy. Report selection regret and cases where the model violates the quality requirement.

### Priority 4  Factor cache reuse and admission

Cross query grouping 1/10/100 with admission 32/64/128 on the same sample, then selected settings on the full collection. Hold prefix layout, memory capacity, document order and cache reset policy constant. Independently test agent caching enabled/disabled at a controlled admission level and then under a realistic memory budget. Reuse the mirrored-order cache design and independent repeats. Count actual reusable whole blocks and eviction loss; avoid assuming that every shared prefix survives.

The existing cache experiment is adequate evidence for a 2.6–3.0-fold sampled benefit. A full-collection grouped-scan run is necessary to turn the ~102 GPU-seconds/query extrapolation into a measurement. Increasing admission after grouping may further alter pass utilization, so grouping and admission require separate axes.

### Priority 5  Validate scope expansions only if claimed

For a cross-scale claim, vary corpus size while preserving all listed matches and separately vary distractor difficulty with a documented selection rule. For a portability claim, repeat selected calibration/validation conditions on another GPU or model family. For adapter overhead, compare merged and unmerged decision-serving paths with probability checks and matching engine settings. For total GPU cost, instrument the embedder and agent together. None of these interventions is necessary to state a carefully scoped H200 measurement result; each is necessary for its corresponding broader claim.

## Cost-model interpretation rules

1. A coefficient obtained as total time divided by total tokens explains that total by construction. Calibrate it elsewhere before reporting prediction error.
2. Use the actual sum of fixed shares, or output-weighted harmonic occupancy, rather than dividing by an arithmetic mean batch size.
3. Prefix cache hits reduce input computation. Retained cached tokens still cause attention traffic during generation.
4. Model sub-conversations separately before summing: parent observations and sub-agent observations are not automatically the same information state.
5. Distinguish one-time index cost, per-query work and query-arrival grouping. Amortization requires a stated number of future queries and an index-refresh policy.
6. A hardware floor describes specified arithmetic/traffic. It does not establish the least evidence or reasoning required for a correct answer.
7. Optimize under a quality requirement and a memory-feasible schedule. Saving all generation by returning no answers is outside the intended task.

## Sources and related-work corrections

The report credits the compute/prefill versus memory/generation distinction to [Splitwise](https://arxiv.org/abs/2311.18677), cache management to [PagedAttention](https://arxiv.org/abs/2309.06180), and mixed-phase scheduling to [Sarathi-Serve](https://arxiv.org/abs/2403.02310). These are foundations, not new findings of this project. [StepSplit](https://arxiv.org/abs/2611.13802) supports the common-plus-own energy analogy and explicitly includes an additional correction for continuous batching; it does not certify the local time split.

[LOTUS](https://arxiv.org/abs/2407.11418) and [Palimpzest](https://arxiv.org/abs/2405.14696) motivate the quality-constrained planning comparison. [Vidur](https://arxiv.org/abs/2405.05465) exemplifies a more detailed serving simulator. [Direct corpus interaction](https://arxiv.org/abs/2605.05242), [CRUMB](https://arxiv.org/abs/2509.07253) and [QUEST](https://arxiv.org/abs/2305.11694) establish the workload and retrieval context. The H200 bandwidth comes from [NVIDIA's specification](https://www.nvidia.com/en-us/data-center/h200/). The bibliography identifies the exact archived Qwen and JEV revisions; the JEV repository now redirects to a renamed model. Other inherited bibliography entries remain outside the cited subset and have not all been reverified.

## Reproduction and deliverables

From the repository root:

```sh
.pixi/envs/default/bin/python -m thinkfast.paper_audit --output docs/analysis/paper-audit.json
.pixi/envs/default/bin/python -m thinkfast.check_passes 2026 ovh1_1on:classify ovh1_1on:qwen
.pixi/envs/default/bin/python -m thinkfast.lost --agents rec_r1 rec_r2 rec_r3 --scans rec_jev rec_qwen
```

The audit reads artifacts without changing them or submitting jobs. The retained human-readable outputs are [measurement checks](2026-12-03-measurement-checks.txt) and [quality checks](2026-12-03-quality-checks.txt). `paper/main.tex`, `paper/main.pdf` and `paper/project_context.md` remain in the repository's existing ignored `paper/` directory; the audit and analysis script are outside it. The preceding draft, PDF and project context remain in `paper/old/`.

Build from `paper/` with `pixi exec tectonic --keep-logs --keep-intermediates main.tex`. Review the [PDF](../../paper/main.pdf) and [source](../../paper/main.tex). No GPU reruns, commits, publication, issues or pull requests occurred during this audit.

## Editorial and artifact checks

The rewrite reduces the LaTeX source from 93,610 to approximately 36,500 characters, about 61%. This is a structural rewrite around the staged-model argument, including removal of the mode comparison, rather than routine prose compression. The previous source and PDF remain available for comparison.

The sentence-level review covers all new prose. An automated length scan excludes equations, tables, figures and commands, and checks 252 prose segments with a maximum of 34 words. Manual review additionally checks agency, qualification, source support and mathematical interpretation.

| Style category | Found and fixed in the new draft |
| --- | ---: |
| Contrast clauses that obscured the affirmative claim | 2 rephrased |
| Missing external source on a hardware specification | 1 citation added |
| Sentences over 40 words after excluding LaTeX structure | 0 |
| Throat-clearing phrases | 0 |
| Vague promotional adjectives | 0 |
| Speculative hedging phrases | 0 |
| Passive-voice constructions requiring repair | 0 |

The introduction, method, evaluation and related-work checklists were applied. The report establishes motivation, defines metrics and scope, connects each claim to a comparison, ends model stages with an interpretation, and credits the underlying serving mechanisms. Open CRITICAL concerns are prospective cost prediction and a common deployable quality target; both appear in the experiment priorities above. MAJOR concerns are the missing simple retrieval baseline, mixed-pass and low-admission validation, co-serving measurement and generalization. These are empirical gaps rather than prose defects. A named system, coined abstraction and numbered system-contribution list are inapplicable to the established measurement-report framing. A headline figure in the first two pages is optional; the validation figure appears with its experiment.

| Mechanical check | Result |
| --- | --- |
| PDF length | 6 pages including references; no assigned page limit |
| Broken labels and citations | None; 16 cited entries resolve, no duplicate labels |
| Fonts | All 12 PDF fonts embedded |
| Figure quality | Vector PGFPlots figure with units, reference line, caption and text description |
| Layout | All six pages rendered and inspected; no overfull boxes or clipped equations/tables |
| Anonymization | No author, institution, cluster or course identifier in report text |
| Column balance | `balance` package present and applied before bibliography |
| Analysis code | Ruff lint and formatting pass; synthetic coefficient recovery and output coverage assertions pass |

The ACM class still requests publication-specific metadata such as CCS concepts and its reference-format block. This class report intentionally omits a conference identity and ACM publication block; those template warnings are separate from broken references or layout errors. Author identity and any eventual venue formatting remain future edits.
