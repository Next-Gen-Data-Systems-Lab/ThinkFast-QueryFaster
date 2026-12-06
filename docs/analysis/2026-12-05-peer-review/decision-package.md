# Editorial Decision Package

## Calibration Resolution

`calibration_status: NOT_CALIBRATED`

Current runtime boundary: this package is not upgraded from any candidate or prose-named profile. `PROFILE_MEASURED` remains unavailable until a closed profile artifact and replay validator bind the exact target fields to the actual completed-panel `execution_topology_sha256`. Every seat's card also states `NOT_CALIBRATED`.

## Manuscript Information

- **Title**: ThinkFast, QueryFaster: Characterizing the Cost–Recall Trade-offs of Agentic Search and Exhaustive Semantic Scans
- **Manuscript ID**: none assigned
- **Submission Date**: none (pre-submission review)
- **Decision Date**: 2026-12-05
- **Review Round**: 1
- **Target venue**: no target venue was configured. The run is unbound: all five cards disclose `criteria_binding_unavailable` in their Phase 1 commitments (verified by the dispatcher). This package names no outlet and makes no venue-alignment claim.
- **Material read by the panel**: abstract, Sections 1 to 10, Tables 1 to 4, Equations 1 to 3, Figures 1 to 4 (captions and plotted values), and the 36-entry reference list. The manuscript has no appendix or supplementary material.

Naming note: `EIC`, `R1`, `R2`, `R3` and `DA` followed by a finding number (for example `R1:W2`) are review seats. `R<n>` in a Transport ref column, or written as "item R<n>", is a required roadmap item. `S<n>` is a suggested roadmap item. Transport refs are references, not ranks.

## Review Panel Provenance (#540/#740)

- **Typed artifact**: `panel-provenance.json`
- **Artifact SHA-256**: `577253bfbbf2043c38ff0e4a0f238fd15ea63eb171e5682a1eae2a2c0292e6ae`
- **Panel ID**: `thinkfast-review-round-1`
- **Normalized manifest SHA-256**: `7495ef4a718ecdff1371172532ec18ff2debca91e8d91b54077841923c827f9d`
- **Execution topology SHA-256**: `b7e84332d480b461e6a7a3ad6578006edda0842a2bb5d43f96ec083b62bb3094`
- **Fresh-context scope**: `within_panel_attempt_only` (does not compare retries or prior rounds)
- **Schema 6 carrier**: `review-panel-provenance-carrier/1.0`, status `valid`, review mode `reviewer_full`

| Seat | Role ID | Actor type | Context ID | Peer outputs visible | Model family | Provider | Human reviewer ID |
|---|---|---|---|---|---|---|---|
| EIC | eic | model | a67aa52a678c4ceb0 | unknown | claude | anthropic | unknown |
| R1 | methodology | model | a68e30be22fee571a | unknown | claude | anthropic | unknown |
| R2 | domain | model | a7707fdeee78e6d3e | unknown | claude | anthropic | unknown |
| R3 | perspective | model | ab979844b1f9df577 | unknown | claude | anthropic | unknown |
| DA | da | model | aa04f60432183a4c9 | unknown | claude | anthropic | unknown |

| Provenance axis | Status (`true` / `false` / `unknown`) |
|---|---|
| Role-separated | `true` |
| Within-panel invocation-context separation | `true` |
| Blind to peer outputs | `unknown` |
| Model-family distinct | `false` |
| Provider distinct | `false` |
| Human-reviewer distinct | `false` |

- **Binary independence claim**: Not computed. Persona or role diversity proves only `role_separated`; the panel is not relabelled as independent.
- **Correlated-error disclosure**: All model-executed review seats used one model family; role separation does not remove correlated-error risk.

## Sprint Contract Synthesis (mechanical)

Contract `reviewer/reviewer_full/v2`, mode `reviewer_full`, panel size 5. All five seats committed usable Phase 2 cards, so the panel is complete.

### Step 1: role-scoped scoring matrix

Criterion judgements are copied from the cards on their own scale (`judgement_scale: sprint_contract`). They are not translated to any other scale. A dash marks a seat that is not eligible for the dimension; every such seat scored `not_assessed`.

| Dimension | Priority | Eligible roles | EIC (`eic`) | R1 (`methodology`) | R2 (`domain`) | R3 (`perspective`) | DA (`da`) | Worst assessed eligible score |
|---|---|---|---|---|---|---|---|---|
| D1 methodology_rigor | mandatory | methodology | – | block (repairable) | – | – | – | block |
| D2 domain_accuracy | mandatory | domain | – | – | block (repairable) | – | – | block |
| D3 argumentative_coherence | mandatory | da, methodology | – | block (repairable) | – | – | block (repairable) | block |
| D4 cross_disciplinary_relevance | high | perspective | – | – | – | warn | – | warn |
| D5 writing_and_structure | normal | eic | pass | – | – | – | – | pass |
| D6 venue_fit_and_contribution | mandatory | eic | warn | – | – | – | – | warn |

Every dimension has at least one assessed eligible seat. No assessed eligible seat declared a fatal block.

### Step 2: failure conditions

| Condition | Severity | Quantifier | Expression | Evaluation | Fired |
|---|---|---|---|---|---|
| F1 | 95 | any | any mandatory dimension has a fatal block | No fatal block on D1, D2, D3 or D6; all three blocks are classed repairable | false |
| F2 | 90 | any | any mandatory dimension scores 'block' | D1, D2 and D3 are block | true |
| F3 | 70 | majority | two or more mandatory dimensions score 'warn' or worse | D1 (one seat, block), D2 (one seat, block), D3 (two seats, both block), D6 (one seat, warn): four mandatory dimensions qualify | true |
| F4 | 60 | any | any high-priority dimension scores 'block' | D4 is warn | false |
| F5 | 40 | any | any dimension scores 'warn' or worse | Five dimensions qualify | true |
| F0 | 10 | all | every dimension scores 'pass' | Only D5 is pass | false |

### Step 3: precedence and audit lines

F2 has the highest severity among the fired conditions. Its action is major revision. The DA's CRITICAL table has no rows.

dimension_verdicts: [D1=block, D2=block, D3=block, D4=warn, D5=pass, D6=warn]

fired_conditions: [F2, F3, F5]

da_critical_adjudications: []

editorial_decision=major_revision

---

## Part 1: Editorial Decision Letter

Dear Author(s),

Thank you for submitting your manuscript titled "ThinkFast, QueryFaster: Characterizing the Cost–Recall Trade-offs of Agentic Search and Exhaustive Semantic Scans". No target venue was configured for this review. Your manuscript has been reviewed through 5 role-separated review seats, including a Journal-Fit Reviewer role. Their execution provenance is reported above and is not reduced to a binary independence claim.

### Decision: Major Revision

### Reviewer Summary

| Reviewer | Role | Recommendation | Confidence |
|----------|------|---------------|------------|
| Journal-Fit Reviewer (EIC) | Senior data-systems researcher with editorial experience on experimental-analysis and measurement papers on LLM-backed query processing | None issued (the seat states that it issues no editorial decision) | 4; 3 where a finding touches measurement attribution or IR evaluation practice |
| Reviewer 1 (R1) | Performance-measurement methodologist for GPU inference systems | Major Revision (the seat's own view from D1 and D3) | 4 |
| Reviewer 2 (R2) | Researcher in LLM-based semantic query processing and retrieval evaluation | None stated in the card | 4 on retrieval evaluation, semantic operators and prior work; 2 on the engine mechanisms of Sections 4 to 6 |
| Reviewer 3 (R3) | ML infrastructure engineer doing capacity planning and cost accounting for LLM serving | None stated in the card | 4 |
| Devil's Advocate (DA) | Fixed adversarial seat | N/A — findings only | N/A — per-finding only |

Confidence is each seat's own disclosure of uncertainty and scope. It carries no weight in this synthesis.

### Consensus Analysis

Counts are over the four non-DA seats (EIC, R1, R2, R3). A seat that did not speak to a sub-claim is silent, not in agreement. A DA row is shown beside a sub-claim and is never counted. Positions are taken from numbered weakness entries only; a remark in a seat's Detailed Comments, Questions or Minor Issues list is not counted as a position. The full inventory is in Part 3.

#### Agreed strengths

- The equal-answer-count control tests the paper's own headline (EIC:S3, R1:S3, R2:S2, R3:S3; the DA lists it under what the manuscript does well).
- Untested points and limits are stated next to the claims they limit (EIC:S5, R1:S6, R2:S6, R3:S4; DA).
- Reported numbers reconcile across text, tables and figures (EIC:S4; R1:S5, from about forty recomputations; DA).
- The cost measure has a defined boundary and is kept apart from elapsed, tool and index-build time (R1:S1, R3:S1).
- The four agents differ in one factor only (R1:S2, R2:S4), and recall is scoped to listed matches throughout (R1:S8, R2:S1).
- The finding that tool run time is negligible while tool output keeps costing decoding time is usable as it stands (EIC:S6, R3:S5, R3:S6).

#### Points of Agreement (Consensus)

No sub-claim reached [CONSENSUS-4].

- [CONSENSUS-3] SC-6 — Equations 1 to 3 are never compared with measured GPU time and no term size is reported, so the claim that the model explains the agents' similar GPU time rests on counts alone. EIC:W4, R1:W2, R3:W2, all Major. Silent: R2, which defers to the methodology seat on the model's fit. DA row M1 (MAJOR) reports the same sub-claim.
- [CONSENSUS-3] SC-8 — The plan that applies the decision model only to index-retrieved candidates is neither evaluated nor ruled out with a stated reason. EIC:W5, R2:W1, R3:W4, all Major. Silent: R1, which raises it only as a question at the edge of its remit. A DA Minor row reports the same sub-claim and marks the field expectation as unverified.
- [CONSENSUS-3] SC-9 — Recall on listed matches is the only quality measure; no form of precision is reported, so the value of the scan's extra answers is unknown. EIC:W6, R2:W2, R3:W3, all Major. Silent: R1.

#### Below the Consensus Bar (#1100)

Few seats is not low importance; the criterion and the anchored evidence decide.

- [CORROBORATED] EIC, R1 — Agents sample at temperature 1.0 and are reported from one execution with no run count, spread or interval, while small differences are interpreted — SC-10. A DA Minor row reports the same sub-claim.
- [CORROBORATED] EIC, R2 — The abstract and Section 8 state the answer-count explanation more firmly than Section 7, and the wording reads as a cause — SC-11. DA row M2 (MAJOR) reports the same sub-claim.
- [CORROBORATED] R1, R3 — The one-tenth cost ratio holds for agents at 12 concurrent searches against an ungrouped scan, and that condition is not stated with the ratio — SC-19. DA row M3 (MAJOR) reports the same sub-claim.
- [CORROBORATED] R1, R2 — The agent's prompt, action schema and tool-output formats are not given — SC-20.
- [CORROBORATED] R1, R2 — The queries on which the prompt, limits and choice of decision model were settled are not stated — SC-22; JEV-9B's training data and any overlap with the benchmark are not described — SC-23.
- [SINGLE-REVIEWER] EIC — Limits have no dedicated section and omit the engine version and the scan model's shared base model — SC-3.
- [SINGLE-REVIEWER] EIC — Positioning against the closest cited work is one sentence — SC-5.
- [SINGLE-REVIEWER] EIC — Several Section 5.2 statistics are attributed to Table 2 but appear only in prose — SC-12.
- [SINGLE-REVIEWER] EIC — The Same count column of Table 4 reads as the agent's number — SC-13.
- [SINGLE-REVIEWER] EIC — The Section 8 item and the Section 6 takeaway drop the conditions of the grouping measurement — SC-14.
- [SINGLE-REVIEWER] EIC — Author block and keywords are incomplete — SC-15.
- [SINGLE-REVIEWER] R1 — The fixed-cost rise is attributed to tools, but it tracks realized concurrency, and the shell-wait account fails on the printed numbers — SC-18.
  - DA-corroborated: the DA reports the same sub-claim. The DA is not an independent seat and does not change the count.
- [SINGLE-REVIEWER] R1 — The within-pass attribution rule uses unreported constants and is not tested for sensitivity — SC-21.
- [SINGLE-REVIEWER] R1 — The mean answer count that carries the matched-count narrative is set by two queries — SC-25.
  - DA-corroborated: the DA reports the same sub-claim (row M2). The DA is not an independent seat and does not change the count.
- [SINGLE-REVIEWER] R2 — The grouping result is not related to earlier work on sharing cached prefixes — SC-26.
- [SINGLE-REVIEWER] R2 — The sentence that states the gap is broader than the literature allows — SC-27.
- [SINGLE-REVIEWER] R2 — Decision models are not connected to the pointwise reranking literature — SC-28.
- [SINGLE-REVIEWER] R2 — The high-recall retrieval literature is absent — SC-29.
- [SINGLE-REVIEWER] R2 — The same-count comparison leaves cases undefined and has no cut that is independent of a plan's output — SC-30.
  - DA-corroborated: the DA reports the same sub-claim (row M2). The DA is not an independent seat and does not change the count.
- [SINGLE-REVIEWER] R2 — Several sources for the decision models are not pinned — SC-32.
- [SINGLE-REVIEWER] R3 — Throughput, per-query waiting time and the multi-GPU case are left for the reader to derive — SC-33.
- [SINGLE-REVIEWER] R3 — The claim that call-and-token estimates do not answer the question is argued and not quantified — SC-34.
- [SINGLE-REVIEWER] R3 — Transfer from public Wikipedia film and book articles is not discussed — SC-35.
- [SINGLE-REVIEWER] R3 — The conclusion names cost levers without saying what they do to recall — SC-36.
- [SINGLE-REVIEWER] R3 — GPU memory held by each plan is not compared — SC-37.
- [SINGLE-REVIEWER] R3 — The operating cost of giving a model a shell is outside every measure — SC-38.
- [SINGLE-REVIEWER] R3 — Some serving and modelling terms have no gloss — SC-39.
- [SINGLE-REVIEWER] R3 — Agent cost and elapsed time have no spread across queries — SC-40.

#### Points of Disagreement

Eight sub-claims are [SPLIT]. Seven are severity disagreements on a problem and a remedy the seats share. One is a disagreement on the remedy. Severities are transported side by side and are not re-rated; the resolution sets the obligation class only.

**Disagreement 1: The framing question against one collection size (SC-1)**
- **EIC view** (W1, Major): the title promises a characterization of a trade-off, and the abstract's cost ratio would be a different number at any other collection size.
- **R1 view** (W10, Minor): RQ1 to RQ3 are answered by the design; because the limits are stated in Section 7, no core claim is affected.
- **R3 view** (W6, Minor): the paper answers at one size and works the break-even only toward smaller collections.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as S1, `should_fix`, with the remedy the three seats share. Adding collection sizes is the author's choice.
- **Resolution Rationale**: evidence first. R1's point that the body states what was not run is confirmed by EIC:S5 and R3:S4. EIC's concern is confined to the framing sentence and the unconditioned ratio, which the shared sentence-level remedy addresses. No seat lists the sub-claim in the basis of a block; it is in EIC's D6 warn basis.

**Disagreement 2: Stated limits omit the agent model and agent design (SC-2)**
- **EIC view** (W2, Major): the 66 to 74% reasoning share is a property of one reasoning model, and a reader cannot tell which findings carry to another model or to reasoning turned off.
- **R1 view** (W11, Minor): the takeaways are phrased for agents in general; add the model and agent design to the limits.
- **R2 view** (W11, Minor): the cost mechanisms are likely to carry over; the recall figures and the near-tie at equal counts may not.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as item R1, `must_fix`, at the sentence-level remedy all three seats give. A second configuration is the author's choice.
- **Resolution Rationale**: R1 lists W11 under conclusion conservatism, a criterion it marks decision-bearing for D3, which it scores block. The remedy is identical across the seats, so the severity difference does not change what is asked. DA row M4 (MAJOR) is shown beside the sub-claim and is not counted.

**Disagreement 3: Query-selection rule and fill composition (SC-4)**
- **EIC view** (W2, Major): the limits do not name that the 100 queries come from one task with no stated selection rule.
- **R2 view** (W3, Major): the word "most" leaves part of the fill undescribed, the selection rule is not given, and two QUEST domains are absent without comment.
- **R1 view** (W8, Minor): the rule, the non-random remainder and the seed are not given.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as S3, `should_fix`: state the rule, the composition of the remainder and the seed.
- **Resolution Rationale**: expertise first. Benchmark construction is R2's stated core field and a stated blind spot of R1. The remedy is the same in all three cards. R2 does not list W3 in the basis of its D2 block, and R1 marks data handling as not decision-bearing unless the answer to its Question 4 is adverse.

**Disagreement 4: Whether fitted coefficient values must be reported (SC-7)**
- **R3 view** (W2, Major): a planner or optimizer can use a cost model only with numbers and an error bound; the minimum is to report the coefficients for this deployment as an example.
- **EIC view** (W4): the authors may prefer not to report fitted values, in which case the claim is reworded.
- **R1 view** (W2): values may be withheld by choice, provided per-term seconds and prediction errors are shown.
- **Disagreement type**: Direction disagreement (remedy)
- **Editor's Resolution**: unresolved by the panel and left to the author, carried as S5, `should_fix`: either report the values as an example, or say they are withheld and describe the measurement a reader needs to fit them on another deployment.
- **Resolution Rationale**: author autonomy. Validation of the model (item R2) does not need printed values according to the methodology seat, whose field model validation is. R3's concern is applicability, which R3 itself says is also served by describing how to fit the coefficients (W2, stronger option) and by the per-term split (W1, stronger option). The DA's remedy for M1 also allows the analysis without printed values; that is shown for visibility and is not counted.

**Disagreement 5: Availability statement (SC-16)**
- **EIC view** (W12, Minor): the manuscript does not say whether the harness, timings, transcripts or article list will be released.
- **R1 view** (W5, Major): the contribution is the measurement; without the hooks and logs the breakdown cannot be audited.
- **R3 view** (W2, Major): no code, trace or instrumentation is said to be available, so a reader cannot check or apply the model.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as item R5, `must_fix`: add the statement. Releasing logs or hooks is each seat's stronger option and the author's choice.
- **Resolution Rationale**: expertise first. Reproducibility of engine-level measurement is R1's core field, and R1 marks it decision-bearing for D1, which it scores block. The minimum remedy is the same statement in all three cards.

**Disagreement 6: Sub-agent mechanism (SC-17)**
- **EIC view** (W13, Minor): sub-agents are counted in the costs but never described.
- **R1 view** (W5, Major) and **R2 view** (W4, Major): how sub-agents are launched, what they are given and what they return is part of an agent configuration that cannot be obtained from the manuscript.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as item R6, `must_fix`: describe the mechanism.
- **Resolution Rationale**: as for Disagreement 5; the sub-claim sits under R1's reproducibility criterion, and all three seats ask for the same description.

**Disagreement 7: Effect of the collection's construction on the agents' recall (SC-24)**
- **R1 view** (W8, Minor): random distractors make pattern search easier, which bears on the Shell agent's context cost and every agent's recall.
- **R3 view** (W6, Minor): the manuscript is silent on how agent recall would move where listed matches are a far smaller share.
- **R2 view** (W3, Major): a scan's recall does not depend on the fill and an agent's does; excluding sibling-query matches removes the hardest distractors, so the 12.5-point gap is tied to this fill.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as S14, `should_fix`: add recall to the collection-size caveat and say what the fill does to the agents. A run on a different fill is optional, as R1 ("if feasible") and R2 ("stronger") both frame it.
- **Resolution Rationale**: expertise first; this is a domain issue and R2's field. R2 does not list W3 in the basis of its D2 block. A DA Minor row ("Enriched collection") reports the same sub-claim and is not counted.

**Disagreement 8: One cutoff and no recall-against-answer-count curve (SC-31)**
- **R2 view** (W10, Minor): the reported recall is one point on a curve whose cost is constant; the curve would show whether the two scans differ in ranking quality or only in where 0.5 falls.
- **R3 view** (W3, Major): the scan's operating point can be chosen after the run, and the reader is shown two points.
- **Disagreement type**: Severity disagreement
- **Editor's Resolution**: carried as S17, `should_fix`: report the curve for both scans from the scores already held.
- **Resolution Rationale**: both seats give the same remedy. Evaluation with incomplete judgments is R2's core field and R3 describes it as adjacent. Neither seat lists the sub-claim in the basis of a block.

### Devil's Advocate Findings

The DA's CRITICAL table has no rows, so there is no DA-critical item to adjudicate and none in the roadmap.

The DA's four MAJOR rows are carried as DA rows beside the non-DA sub-claims they report: M1 with SC-6 (item R2), M2 with SC-11, SC-25 and SC-30 (S7, S15, S16), M3 with SC-19 (item R8), and M4 with SC-2 (item R1). Its Minor rows are carried the same way: "Question asked against answer given" with SC-1, "Intermediate plan not discussed" with SC-8, "Run-to-run variability" with SC-10, "Sharing mechanism" with SC-18, and "Enriched collection" with SC-24.

The DA binds its D3 block to M1 and names M2 to M4 as the rest of its joint basis. The rows that carry M2 are `should_fix` because no non-DA seat lists them in the basis of a block and a DA row does not change an obligation class. Re-review will score D3 against M1 to M4.

One DA Minor row, "Ceiling of the grouping saving", is reported by no other seat. It creates no sub-claim and no roadmap row, and it remains in the DA card for the author's reference.

### Decision Rationale

The decision is the mechanical outcome of the sprint contract. Three mandatory dimensions are scored block by their eligible seats, each classed repairable. R1 blocks D1 because agent results come from sampled decoding with no repeat, spread or interval (R1:W1). R2 blocks D2 because the study's position in the field is drawn incorrectly through the joint effect of R2:W1 and W5 to W8. R1 and the DA both block D3 because the claim that the cost model explains the agents' similar GPU time has no reported measurement behind it (R1:W2, R1:W3; DA M1, with M2 to M4). D6 (EIC) and D4 (R3) are warn, and D5 is pass. Conditions F2, F3 and F5 fire, and F2 takes precedence.

A stricter decision is not available: no seat declared a fatal block, so F1 does not fire. A milder one is not available either, because a fired condition's action is not softened.

The decision is consistent with the cards. The one seat that states a recommendation, R1, recommends major revision. Every block-scoring seat says its block can be closed by narrowing sentences or by analysing logs, scores and indexes the authors already hold. The seats also agree that the measurement is carefully bounded and that the reported numbers are internally consistent.

Eight disagreements were arbitrated. Seven are severity differences on a shared problem and remedy, resolved on evidence and on each seat's field. One, whether fitted coefficient values must be printed, is left to the author and recorded as unresolved.

Step 4b (cross-model blind decision check): not run, because cross-model verification is not active in this session.

### Blocking Issues (0–3, immutable source order)

| Transport ref | Blocking issue | Source reviewer(s) | Evidence anchor | Resolving roadmap item |
|---------------|----------------|--------------------|-----------------|------------------------|
| R2 | D3 block: the cost model is said to explain the agents' similar GPU time, but its estimates are never compared with measured time and no term size is reported | EIC:W4, R1:W2, R3:W2; DA row M1 | `text: §5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."` | R2 |
| R3 | D2 block: the plan space omits the retrieve-then-decide plan without argument, and Related Work does not cover it | EIC:W5, R2:W1, R3:W4; DA Minor row | `absence: §3.2 and Table 1 — expected a plan that runs the decision model only on index-retrieved candidates, or a stated reason for leaving it out; checked §1, §2, §3.2, Table 1, §7, §9, §10` | R3 |
| R4 | D1 block: agent results come from sampled decoding with no repeat, spread or interval, while small differences are interpreted | EIC:W7, R1:W1; DA Minor row | `absence: §3.3 Running and Measuring the Experiments — expected repeated executions or uncertainty intervals for agent recall and GPU time; checked §3.3, §5.2, §5.4, §5.5, §7, Tables 2 to 4, captions of Figures 1, 2 and 4` | R4 |

These three rows are the bound triggers of the three blocked dimensions. The other required items gate the same blocks: D1 also through items R5, R6, R8 and R9; D2 also through items R10 to R13; D3 also through items R1 and R7.

---

## Part 2: Revision Roadmap

> The `Sub-Claim(s)` column carries the Step 1b `sub_claim_id`(s) each item traces to, with its consensus label. No item in this roadmap lacks a sub-claim id.

Rules used in this roadmap:

- **Order**: rows follow source order, that is, the earliest card finding that takes a position on the sub-claim, in the order EIC, R1, R2, R3 and then by finding number. Order is not a work order.
- **Severity, anchor and confidence**: transported from the cards. The anchor and the confidence basis are those of the first finding that raised the sub-claim; the other findings' values are in the Finding Index in Part 3. Where seats tag different severities, all are shown.
- **Obligation class**: `must_fix` when a non-DA seat lists the finding in the stated basis of a block on a mandatory dimension, or under a criterion it marks decision-bearing for a dimension it scored block (R1: W1 to W5 and W11 for D1 and D3; R2: W1 and W5 to W8 for D2). `should_fix` when the finding is in the basis of a warn, is marked decision-bearing by its seat, is tagged Major by a non-DA seat, or concerns whether a stated result is accurately worded or fully specified. `consider` otherwise. Obligation is a gate, not a rank, and it does not follow from the number of seats: S6 is raised as Major by three seats and is `should_fix` because none of them lists it in the basis of a block.
- **Remedies**: each row states the minimum remedy the seats give. A stronger option is named where a seat offers one and is the author's choice.
- **Limits of this roadmap**: no block manifest and no closed consequence-code list were among the inputs to this synthesis. Rows therefore give typed locators (section, table, equation) and no block ids, and the Bounded consequence column states the consequence in words tied to a contract dimension and a manuscript target. The machine `revision-roadmap/1.1` artifact is not emitted here.

### Required Revisions (Must Fix)

> **Ordinal contract (#576/#670):** `R<n>` follows immutable roadmap source order filtered to `obligation_class == must_fix`; author-selected display order and triage never enter the derivation. Blocks are exactly `R1..R13`. Each Acceptance criteria value is a single-line bullet.

| Transport ref | Revision Item | Sub-Claim(s) | Severity | Evidence Anchor | Confidence | Source | Obligation class | Cost scope | Bounded consequence |
|---|--------------|--------------|----------|-----------------|------------|--------|------------------|------------|---------------------|
| R1 | Add the agent model, the reasoning setting and the agent design to the stated limits, and word the general sentences about agents for the tested configuration | SC-2 [SPLIT] | Major (EIC:W2); Minor (R1:W11, R2:W11); DA row M4: MAJOR | `text: §10 ¶2 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."` | 4 — editorial experience with measurement papers; the omissions are checkable against §3 and §10 (R1: 4; R2: 3; DA row: 4) | EIC:W2; R1:W11; R2:W11; DA row M4 | must_fix | sentence — Abstract; Section 5 takeaway; §10 | Gates the D3 block through R1's conclusion-conservatism criterion; target: scope sentences in the Abstract and §10 |
| R2 | Compare the cost model with measured GPU time: per agent, the seconds each term of Equation 3 contributes beside the measured total, with the residual | SC-6 [CONSENSUS-3] | Major (EIC:W4, R1:W2, R3:W2); DA row M1: MAJOR | `text: §5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."` | 4 — the logical gap is independent of measurement detail; depth of model validation is outside this seat's focus (R1: 4; R3: 3; DA row: 4) | EIC:W4; R1:W2; R3:W2; DA row M1 | must_fix | re_analysis — existing per-pass logs; reported in §5.5; wording in Abstract and §8 | Gates the D3 block (R1 trigger; DA trigger bound to M1) and R1's cost-model validation criterion for D1; target: the "explains" claim in the Abstract, §5.5 and §8 |
| R3 | State why the retrieve-then-decide plan is outside the study and discuss the literature on it, or evaluate it | SC-8 [CONSENSUS-3] | Major (EIC:W5, R2:W1, R3:W4); DA Minor row: Minor | `absence: §3.2 and Table 1 — expected a plan that runs the decision model only on index-retrieved candidates, or a stated reason for leaving it out; checked §1, §2, §3.2, Table 1, §7, §9, §10` | 3 — expectation drawn from general practice in the field; baseline selection in retrieval is a listed blind spot (R2: 4; R3: 4; DA row: 3) | EIC:W5; R2:W1; R3:W4; DA Minor row "Intermediate plan not discussed" | must_fix | section — §2 or §3.2 scope statement; §9 | Gates the D2 block (R2 basis); target: the two-plan framing in §2, Table 1 and §9 |
| R4 | Report uncertainty for agent results: an interval over queries for every interpreted recall and matched-count difference, and the number of executions per agent | SC-10 [CORROBORATED] | Major (EIC:W7, R1:W1); DA Minor row: Minor | `absence: §3.3 Running and Measuring the Experiments — expected repeated executions or uncertainty intervals for agent recall and GPU time; checked §3.3, §5.2, §5.4, §5.5, §7, Tables 2 to 4, captions of Figures 1, 2 and 4` | 3 — general reporting standard; statistical depth belongs to another seat (R1: 5; DA row: 3) | EIC:W7; R1:W1; DA Minor row "Run-to-run variability" | must_fix | re_analysis — existing per-query results; reported in §3.3, §5.2, §7, Tables 2 to 4 | Gates the D1 block (R1 trigger); target: between-agent and matched-count differences in §5.2, §5.5 and §7 |
| R5 | Add a statement on the availability of code, timing instrumentation, configurations and run logs | SC-16 [SPLIT] | Minor (EIC:W12); Major (R1:W5, R3:W2) | `absence: title block and end matter — expected author affiliations, keywords and a code or data availability statement; checked title block, Abstract, §3.3, §10, References` | 4 — checked the listed surfaces of the reading copy; the dispatch brief confirms the source front matter lacks these items (R1: 4; R3: 3) | EIC:W12; R1:W5; R3:W2 | must_fix | sentence — end matter or §3.3 | Gates the D1 block through R1's reproducibility criterion; target: availability statement |
| R6 | Describe the sub-agent mechanism and its limits | SC-17 [SPLIT] | Minor (EIC:W13); Major (R1:W5, R2:W4) | `text: §3.2 "hand a task to a sub-agent"` | 4 — searched §3.2, §3.3, §5.2, §5.4 and §5.5 for a description (R1: 4; R2: 3) | EIC:W13; R1:W5; R2:W4 | must_fix | sentence — §3.2 | Gates the D1 block through R1's reproducibility criterion; target: §3.2 agent description |
| R7 | Restate the fixed-cost comparison between agents on the steady part of each run and separate the tool from realized concurrency | SC-18 [SINGLE-REVIEWER, DA-corroborated] | Major (R1:W3); DA Minor row: Minor | `text: §5.5 "a search that waits for a command takes no part in the passes and leaves their fixed cost to fewer requests"` | 4 — core expertise: attributing shared batch cost; computation (2) assumes simple occupancy scaling (DA row: 3) | R1:W3; DA Minor row "Sharing mechanism" | must_fix | re_analysis — existing run logs; reported in §5.5 and the §8 RQ1 item | Gates the D3 block (R1 trigger); target: the tool-to-fixed-cost attribution in §5.5 and §8 |
| R8 | State the load and schedule condition with the one-tenth cost ratio, and give the agent's cost at other concurrency levels | SC-19 [CORROBORATED] | Major (R1:W4, R3:W1); DA row M3: MAJOR | `text: §6.4 "The comparison in the next section uses ungrouped scans, so it shows the scan at its most expensive."` | 4 — core expertise: load-level comparability in serving measurements (R3: 4; DA row: 4) | R1:W4; R3:W1; DA row M3 | must_fix | sentence — Abstract; §7 takeaway; §10. Model-based cost at other concurrency depends on item R2 | Gates the D1 block through R1's comparability criterion; target: the headline ratio in the Abstract and §7 |
| R9 | Provide the agent's prompt, action schema and tool-output formats | SC-20 [CORROBORATED] | Major (R1:W5, R2:W4) | `absence: whole manuscript — expected the agent prompt and action schema, the engine timing hooks, and a statement on availability of code, configurations and run logs; checked Sections 3.2, 3.3, 5 and 10, the reference list and the front matter` | 4 — core expertise: reproducibility of engine-level measurements (R2: 3) | R1:W5; R2:W4 | must_fix | section — new appendix or cited artifact; one sentence in §7 | Gates the D1 block through R1's reproducibility criterion; target: §3.2 and the answer-count explanation in §7 |
| R10 | Relate the grouping result to earlier work on ordering LLM requests to share cached prefixes, and state what the measurement adds | SC-26 [SINGLE-REVIEWER] | Minor (R2:W5) | `absence: §6 and §9 — expected a discussion of earlier work that orders or groups LLM requests in analytic queries to share cached prefixes; checked §1, §4.2, §6.1 to §6.4, §9, References` | 4 — core expertise: LLM query processing | R2:W5 | must_fix | section — §6 and §9 | Gates the D2 block (R2 joint basis); target: positioning of RQ2 |
| R11 | Restrict the gap sentence to the systems it describes and name the nearest earlier work | SC-27 [SINGLE-REVIEWER] | Minor (R2:W6) | `text: §9 "These systems estimate cost from model calls and tokens."` | 4 — core expertise: semantic query processing | R2:W6 | must_fix | sentence — §9 and the parallel sentence in §1 | Gates the D2 block (R2 joint basis); target: gap statements in §1 and §9 |
| R12 | Say that a decision model is a pointwise relevance classifier in the cross-encoder line, and what differs | SC-28 [SINGLE-REVIEWER] | Minor (R2:W7) | `text: §9 "A reranker such as monoT5 estimates the relevance of articles returned by a retriever"` | 4 — core expertise: neural ranking; I could not read the 2026 model cards | R2:W7 | must_fix | sentence — §1 or §4.1 | Gates the D2 block (R2 joint basis); target: definition of a decision model |
| R13 | Add the high-recall retrieval literature and its treatment of the stopping decision | SC-29 [SINGLE-REVIEWER] | Minor (R2:W8) | `text: §5.1 "The agent does not stop there, because it has no way of knowing how many matches exist."` | 4 — core expertise: retrieval evaluation | R2:W8 | must_fix | section — short paragraph in §9 | Gates the D2 block (R2 joint basis); target: §9 and the §5.1 stopping observation |

### Required Item Details

**R1: Stated limits omit the agent model, the reasoning setting and the agent design**
- **Problem**: §10 limits the conclusions to recall, one collection and one GPU under the tested schedules. It does not name the single 9B reasoning model with reasoning always on, or the single prompt, action set and stopping limits, while the abstract, the takeaways and the conclusion speak of agents in general.
- **Source**: EIC:W2 (Major), R1:W11 (Minor), R2:W11 (Minor). DA row M4 (MAJOR) reports the same sub-claim. Severity is split; see Disagreement 2.
- **Requirement**: add the model, the reasoning setting and the agent design to the stated limits and scope the general sentences accordingly (R1:W11, R2:W11, DA M4). One further agent configuration, a second model or reasoning disabled, is the stronger option in EIC:W2 and DA M4 and is the author's choice.
- **Acceptance criteria**: §10 names the agent model, the reasoning setting and the agent design as limits, and the sentences about agents in the abstract, the takeaways and the conclusion are worded for the tested configuration.

**R2: The cost model is never compared with measured time**
- **Problem**: Equations 1 to 3 have no reported fit, no predicted-against-measured comparison and no error. Section 5.5 says the model explains the agents' similar GPU time, but the counts show one term falling and two rising, and whether they cancel depends on term sizes that are not given.
- **Source**: EIC:W4, R1:W2, R3:W2 (all Major). DA row M1 (MAJOR) reports the same sub-claim.
- **Requirement**: fit Equation 2 on per-pass data and report, per agent, the seconds each term of Equation 3 contributes beside the measured total, with the residual; report all pass-size bins for Equation 1 (R1:W2 minimum). Stronger: fit on one agent's run and predict the other three, and predict the grouped scans from the ungrouped fit (R1:W2); test on queries not used for the fit (EIC:W4, DA M1). R1:W2 and DA M1 both say this can be done without printing coefficient values; see S5 for that separate point. EIC:W4 and DA M1 offer rewording "explains" as a fallback; R1:W2 and R3:W2 do not.
- **Acceptance criteria**: per-agent seconds for each term of Equation 3 and the estimate's error against measured GPU time are reported; if instead only the "explains" wording is replaced in the abstract, §5.5 and §8, that is the fallback offered by EIC:W4 and DA M1 alone, and whether it clears R1's D1 and D3 scores is for re-review.

**R3: The retrieve-then-decide plan is neither evaluated nor ruled out**
- **Problem**: the study compares checking every article with checking what an agent chooses to read. The plan that applies the decision model only to an index's top results is not among the plans, no reason is given, and Section 9 mentions rerankers in one clause and cascades not at all.
- **Source**: EIC:W5, R2:W1, R3:W4 (all Major). A DA Minor row reports the same sub-claim and marks the field expectation as unverified. R2 states its norm evidence from knowledge of the cited papers and did not re-read them in the session.
- **Requirement**: minimum, state the two-plan scope as a limitation with its reason, say what the present results do and do not imply about the plan, and discuss the retrieve-then-decide and cascade literature in §9 (EIC:W5, R2:W1, R3:W4). Stronger: add the plan to Tables 1 and 4 at a few candidate counts from the existing indexes, scan scores and per-article rate (all three seats).
- **Acceptance criteria**: the manuscript either reports the decision model applied to index-retrieved candidates at a few candidate counts in Table 4, or states that the plan is out of scope with a reason, and §9 covers the retrieve-then-decide and cascade work.

**R4: Agent results have no repeat, spread or interval**
- **Problem**: the agents sample at temperature 1.0. One value per agent is reported for recall, answer count, GPU-seconds and the counts of Table 2 and Section 5.5, with no number of runs, spread, seed or interval, while gaps of 0.6 to 5.4 recall points and a 24.0 to 27.0 GPU-second range are interpreted. R1 notes that the ten-fold cost gap does not depend on this.
- **Source**: EIC:W7 (Major), R1:W1 (Major). A DA Minor row reports the same sub-claim and marks the field norm as unverified.
- **Requirement**: minimum, report a paired bootstrap interval over queries for every recall and matched-count difference from the existing per-query results, and state how many times each agent was run (R1:W1; EIC:W7). Stronger: run each agent several times with different seeds and report the spread of recall, answer count, GPU-seconds and the Section 5.5 counts, recomputing the matched-count cut per run (R1:W1).
- **Acceptance criteria**: every interpreted recall and matched-count difference carries an interval over the 100 queries, and the manuscript states the number of executions per agent.

**R5: No availability statement**
- **Problem**: the manuscript does not say whether the harness, the engine timing hooks, the configurations, the per-pass timings and run logs, the agent transcripts or the collection's article list are available.
- **Source**: EIC:W12 (Minor), R1:W5 (Major), R3:W2 (Major). Severity is split; see Disagreement 5.
- **Requirement**: add a statement on which artifacts are available and where (EIC:W12, R1:W5). Stronger: release the per-pass and per-reply logs for the reported runs (R1:W5) and the per-pass timing hook (R3:W2).
- **Acceptance criteria**: the manuscript contains an availability statement that covers the harness, the timing instrumentation, the configurations and the run logs.

**R6: Sub-agents are counted in the costs but not described**
- **Problem**: handing a task to a sub-agent is one of the five actions and sub-agent tokens are in the cost totals, but the manuscript does not say what a sub-agent starts with, what tools it has, what it returns, whether its conversation counts toward the 220,000-token limit, or whether it can delegate further.
- **Source**: EIC:W13 (Minor), R1:W5 (Major), R2:W4 (Major). Severity is split; see Disagreement 6.
- **Requirement**: add two or three sentences to §3.2, or an appendix entry, describing the sub-agent mechanism, its instructions and its limits (EIC:W13, R1:W5, R2:W4).
- **Acceptance criteria**: §3.2 or an appendix describes what a sub-agent is given, which tools it has, what it returns and which limits apply to it.

**R7: The fixed-cost rise is attributed to tools, but it tracks realized concurrency**
- **Problem**: Section 5.5 and the RQ1 summary attribute the indexed agents' higher fixed cost to their tools, partly through shell waiting. R1's computations on printed values do not support this: the Vector agent shares each pass with at least 6.7% fewer requests than the Shell agent although it has the least shell time; for the agent with 2,889 full-pass equivalents, shell waiting accounts for under a third of the reduced sharing; and the average number of active searches differs between runs (11.1, 9.5, 10.5, 10.5). Tool and realized concurrency vary together across the four runs.
- **Source**: R1:W3 (Major). A DA Minor row ("Sharing mechanism") reports the same sub-claim from Table 3.
- **Requirement**: minimum, report per agent the distribution of requests per pass over written tokens and the full-pass equivalents computed over the steady part of the run only, with all 12 slots occupied, and restate the fixed-cost comparison on that basis (R1:W3). The DA asks for the same split between the 12-active part and the tail. Stronger: rerun with the queue kept full for the measured window, or replay logged requests at fixed concurrency (R1:W3).
- **Acceptance criteria**: the fixed-cost comparison between agents is reported for the steady part of each run with the per-agent distribution of requests per writing pass, and the attribution in §5.5 and §8 is restated to match.

**R8: The headline cost ratio is stated without its load condition**
- **Problem**: the scan is measured ungrouped, which the manuscript calls its most expensive schedule, and the agents with up to 12 searches sharing every decoding pass. Sensitivity is explored for the scan only. By Equation 3 the agent's fixed-cost share is proportional to the inverse of the number of sharing requests, and an agent running alone would pay for about 7 to 10 times as many full passes. The abstract gives the ratio without the condition.
- **Source**: R1:W4 (Major), R3:W1 (Major). DA row M3 (MAJOR) reports the same sub-claim and adds that the vector index build is left out of Table 4.
- **Requirement**: minimum, scope the ratio in the abstract and the takeaways to 12 concurrent searches on one dedicated GPU and an ungrouped scan, and give the model-based agent cost at other concurrency levels once Equation 3 is fitted (R1:W4; R3:W1). DA M3 asks for the same statement in §7 and §10, with the index-build exclusion and the workloads this leaves out. Stronger: run one agent at lower concurrency, including a single search (R1:W4, R3:W1, DA M3).
- **Acceptance criteria**: the one-tenth ratio is stated with its load and schedule condition in the abstract, the §7 takeaway and §10, and the manuscript gives the agent's cost at another concurrency level, measured or from the fitted Equation 3.

**R9: The agent's prompt and action schema are not given**
- **Problem**: the system prompt, the action schema enforced by structured output, the tool-output formats and the scheduling client are not given, and the harness is not named. Tokens written drive most of the agent's GPU time and depend on the prompt, and the agents' answer counts, which carry the Section 7 explanation, are governed largely by the instructions.
- **Source**: R1:W5 (Major), R2:W4 (Major).
- **Requirement**: give the full agent and sub-agent prompts, the action schema and the tool-output formats in an appendix or an artifact (R1:W5, R2:W4). If the prompt does not ask for completeness, say so in §7, or add one run that does (R2:W4).
- **Acceptance criteria**: the full agent prompt and action schema are available in an appendix or a cited artifact, and §7 says what the agent is told about completeness and about finishing.

**R10: The grouping result is not related to earlier work on shared cached prefixes**
- **Problem**: ordering the requests of an analytic LLM workload so that they share a cached prefix is a published optimisation, and neither Section 6 nor Section 9 discusses it. R2 names Liu et al. (2024) and notes that a planner-and-engine source already in the reference list is cited only for hardware limits; R2 could not read that source.
- **Source**: R2:W5 (Minor), named by R2 in the joint basis of its D2 block.
- **Requirement**: cite and discuss this work in §6 and §9 and state what the measurement adds, for example the block-boundary effect and the 100,000-pair measurement (R2:W5).
- **Acceptance criteria**: §6 or §9 relates the grouping result to earlier work on sharing cached prefixes across LLM requests and states what is new here.

**R11: The gap sentence is broader than the literature allows**
- **Problem**: the sentence follows a list that includes systems that do not estimate cost, and for the query processors it does describe it is too general, since work exists that plans LLM queries with the engine's cache in view. The parallel sentence in the introduction inherits the same breadth.
- **Source**: R2:W6 (Minor), named by R2 in the joint basis of its D2 block.
- **Requirement**: restrict the sentence to the query processors and acknowledge engine-aware query optimisation as the nearest earlier work (R2:W6).
- **Acceptance criteria**: the gap statements in §1 and §9 say which systems they describe and name the exceptions.

**R12: Decision models are not connected to the pointwise reranking literature**
- **Problem**: reading a two-label probability from the first output token is the technique of monoT5 and of BERT cross-encoders before it. The manuscript introduces decision models through model cards and an API document and cites monoT5 only as a reranker.
- **Source**: R2:W7 (Minor), named by R2 in the joint basis of its D2 block.
- **Requirement**: say in §1 or §4.1 that a decision model is a pointwise relevance classifier in the cross-encoder line, and what, if anything, differs (R2:W7).
- **Acceptance criteria**: §1 or §4.1 states the relation between a decision model and pointwise relevance classifiers and cites an archival source for it.

**R13: The high-recall retrieval literature is absent**
- **Problem**: finding every relevant document is a studied problem with its own work on when to stop if the number of matches is unknown, which is the situation Section 5.1 describes. None of it is cited.
- **Source**: R2:W8 (Minor), named by R2 in the joint basis of its D2 block.
- **Requirement**: add a short paragraph to §9 on high-recall retrieval and stopping; R2 suggests Cormack and Grossman (2014) as the starting point (R2:W8).
- **Acceptance criteria**: §9 contains a paragraph that places the find-all task and the stopping behaviour of §5.1 in the high-recall retrieval literature.

### Suggested Revisions (Should Fix)

| Transport ref | Revision Item | Sub-Claim(s) | Severity | Evidence Anchor | Confidence | Source | Obligation class | Cost scope | Bounded consequence |
|---|--------------|--------------|----------|-----------------|------------|--------|------------------|------------|---------------------|
| S1 | Restate the framing question to match RQ1 to RQ3, or add collection sizes; attach the collection size to the cost ratio wherever it appears; add the scan's cost at the benchmark's full size and say that the direction of change of agent cost and recall with size is not known | SC-1 [SPLIT] | Major (EIC:W1); Minor (R1:W10, R3:W6); DA Minor row: Minor | `text: §1 ¶4 "In this work we ask when scanning with a decision model beats agentic search on cost and recall"` | 4 — editorial judgement of claimed scope against the evidence the manuscript says it gathered (R1: 4; R3: 4; DA row: 4) | EIC:W1; R1:W10; R3:W6; DA Minor row "Question asked against answer given" | should_fix | sentence — §1 ¶4; Abstract; §7 | Bears on the D6 warn; target: framing sentence and cost ratio |
| S2 | Collect every limit in one limitations or threats section, including the engine version and the scan model's shared base model | SC-3 [SINGLE-REVIEWER] | Major (EIC:W2) | `text: §10 ¶2 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."` | 4 — editorial experience with measurement papers; the omissions are checkable against §3 and §10 | EIC:W2 | should_fix | section — new limitations section built from §10 ¶2 | Bears on the D6 warn; target: §10 |
| S3 | State the rule that selected the 100 queries from 423, the composition of the non-random part of the fill, and the sampling seed | SC-4 [SPLIT] | Major (EIC:W2, R2:W3); Minor (R1:W8) | `text: §10 ¶2 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."` | 4 — editorial experience with measurement papers; the omissions are checkable against §3 and §10 (R2: 4; R1: 3) | EIC:W2; R1:W8; R2:W3 | should_fix | sentence — §3.1 | No block or warn basis; target: collection and query description in §3.1 |
| S4 | Replace the one-sentence contrasts in §9 with a direct comparison against the closest cited works, including the planner-and-engine source now cited only in §4.2; a small comparison table would do | SC-5 [SINGLE-REVIEWER] | Major (EIC:W3) | `text: §9 "These studies examine serving workloads on their own."` | 3 — positioning judged from the manuscript's own descriptions; the cited preprints and blog post could not be verified | EIC:W3 | should_fix | section — §9 | Bears on the D6 warn; target: originality argument in §1 and §9 |
| S5 | Either report the fitted coefficients for the tested deployment as an example, or say they are withheld and describe the measurement a reader needs to fit them elsewhere. Author's choice; the panel did not resolve it | SC-7 [SPLIT] | Major (R3:W2); EIC:W4 and R1:W2 (both Major) accept withholding | `equation: Equation 3, the coefficients g_p, f_d, a_d and c_d, for which no fitted value or estimate error is reported` | 3 — core expertise for the planning use; model validation itself belongs to the methodology seat (EIC: 4; R1: 4) | R3:W2; disputed by EIC:W4 and R1:W2 | should_fix | sentence — §5.5, or other — a table of coefficient values | Bears on R3's usable-guidance criterion for D4; target: Equations 2 and 3 |
| S6 | Report precision and F1 against listed matches for every plan, labelled as lower bounds, and the share of each plan's answers that are unlisted. Stronger: judge a stratified sample of unlisted answers per plan and show the two largest queries separately | SC-9 [CONSENSUS-3] | Major (EIC:W6, R2:W2, R3:W3) | `text: §7 "we cannot say how many of these additional answers are correct"` | 3 — significance judgement; evaluation practice with incomplete judgments is a listed blind spot (R2: 5; R3: 3) | EIC:W6; R2:W2; R3:W3 | should_fix | re_analysis — existing answers; Table 4. Stronger option: new_data — judged sample | Bears on the D6 warn; target: RQ3 answer in §7 and Table 4 |
| S7 | Carry "mostly" and a clause on unjudged answers into the abstract and the §8 item, and word the lead as confined to the answers beyond the agent's count. DA M2 asks that both readings of the equal-count result be stated | SC-11 [CORROBORATED] | Minor (EIC:W8, R2:W9); DA row M2: MAJOR | `text: Abstract "The scan's lead comes from returning more answers"` | 4 — direct comparison of abstract, §7 and §8 wording (R2: 4; DA row: 4) | EIC:W8; R2:W9; DA row M2 | should_fix | sentence — Abstract; §8 RQ3 item | Accuracy of a summary claim; part of the DA's joint D3 basis (M2); target: Abstract and §8 |
| S8 | Put the per-agent statistics of §5.2 (replies per query, command mix, results per index search, BM25 share, sub-agent use, reasoning share) in Table 2 or a second small table | SC-12 [SINGLE-REVIEWER] | Minor (EIC:W9) | `text: §5.2 "between 38 and 50 replies per query"` | 4 — checked Table 2 rows against the paragraph | EIC:W9 | consider | other — Table 2 rows | No dimension gate; target: Table 2 |
| S9 | Rename the Same count column of Table 4 so the plan is in the header, and add the Qwen scan equivalent as a column | SC-13 [SINGLE-REVIEWER] | Minor (EIC:W10) | `table: Table 4, Same count (%) column header and its values in the four agent rows` | 4 — table read against its caption and §7 | EIC:W10 | consider | other — Table 4 header and one column | No dimension gate; target: Table 4 |
| S10 | Add the 1,000-article sample condition to the §8 item and the §6 takeaway, as the abstract already does | SC-14 [SINGLE-REVIEWER] | Minor (EIC:W11) | `text: §8 "Grouping queries that share articles lets the prefix cache supply 67.5% of prompt tokens and cuts scan GPU time threefold."` | 4 — compared §6.2, §6 takeaway, §7 and §8 | EIC:W11 | should_fix | sentence — §8 RQ2 item; §6 takeaway | Accuracy of a summary claim; target: §8 and §6 takeaway |
| S11 | Complete the author block and add keywords | SC-15 [SINGLE-REVIEWER] | Minor (EIC:W12) | `absence: title block and end matter — expected author affiliations, keywords and a code or data availability statement; checked title block, Abstract, §3.3, §10, References` | 4 — checked the listed surfaces of the reading copy; the dispatch brief confirms the source front matter lacks these items | EIC:W12 | consider | other — title block | No dimension gate; target: front matter |
| S12 | Report the share of GPU time in read-only, write-only and mixed passes, the constants of the attribution rule and their source, the breakdown under one alternative rule, and the slowdown from the timing hooks; reconcile the rule with the §5.5 treatment of mixed passes | SC-21 [SINGLE-REVIEWER] | Minor (R1:W6) | `text: §3.3 "each request takes an equal share of the pass's fixed cost, a request that writes a token adds its own cost"` | 4 — core expertise: attribution of shared pass time | R1:W6 | should_fix | re_analysis — existing pass logs; §3.3 and Figure 2 | Specification of the attributed shares; R1 marks it not decision-bearing; target: §3.3 rule and the 66 to 74% and 14% figures |
| S13 | State the development set and what was fixed before the 100 queries were run (prompt, limits, concurrency, choice of JEV-9B), and summarise JEV-9B's training data and whether it overlaps QUEST or CRUMB | SC-22, SC-23 [CORROBORATED] | Minor (R1:W7, R2:W12) | `absence: Sections 3 and 4.1 — expected a statement of which queries were used to develop the agent prompt, the stopping limits and the choice of decision model, and whether JEV-9B's training data overlaps the benchmark; checked Sections 3.1, 3.2, 3.3, 4.1, 7 and 10` | 3 — general evaluation-design standards; outcome depends on facts not in the manuscript (R2: 3) | R1:W7; R2:W12 | should_fix | sentence — §3.2 and §3.3 | Specification of the evaluation; R1 says the finding would rise in importance if the reported queries were used for development; target: §3.2, §3.3, §4.1 |
| S14 | Add recall to the collection-size caveat in §7 and §10 and say what the fill does to the agents. Optional: one agent run on a collection with a different fill | SC-24 [SPLIT] | Minor (R1:W8, R3:W6); Major (R2:W3); DA Minor row: Minor | `text: §3.1 "most of them drawn at random from articles that are not listed matches of any CRUMB query"` | 3 — sampling design is core; benchmark conventions are a stated blind spot (R2: 4; R3: 4; DA row: 4) | R1:W8; R2:W3; R3:W6; DA Minor row "Enriched collection" | should_fix | sentence — §7 and §10. Optional run: new_data | No block or warn basis; target: recall comparison in §7 and limits in §10 |
| S15 | Report median answer counts for all plans and the distribution of the per-query difference in count. DA M2 adds the comparison without the two largest queries | SC-25 [SINGLE-REVIEWER, DA-corroborated] | Minor (R1:W9); DA row M2: MAJOR | `text: §7 "JEV's two largest queries return 1,328 and 797 answers, 57% of all its answers"` | 4 — descriptive-statistics reporting (DA row: 4) | R1:W9; DA row M2 | should_fix | re_analysis — existing per-query answer counts; §7 and Table 4 | Accuracy of the answer-count narrative; part of the DA's joint D3 basis (M2); target: §7 |
| S16 | Define the same-count edge cases (an agent that returns no answers, or more than the scan scored at 0.5 or above) and add one cut that does not depend on any plan's output, such as each query's number of listed matches. DA M2 asks for agent answer counts against listed-match counts per query and the recall ceiling at the agent's count | SC-30 [SINGLE-REVIEWER, DA-corroborated] | Minor (R2:W9); DA row M2: MAJOR | `text: §7 "we cut the scan's answers for each query to the number that the agent returned for that query"` | 4 — core expertise: retrieval evaluation (DA row: 4) | R2:W9; DA row M2 | should_fix | re_analysis — existing scores and answers; §7 and Table 4 | Specification of the RQ3 control; part of the DA's joint D3 basis (M2); target: Same count column |
| S17 | Report recall on listed matches against answers per query for both scans from the scores already held, marking the 0.5 point, with mean and median answer count at several cutoffs | SC-31 [SPLIT] | Minor (R2:W10); Major (R3:W3) | `text: §4.1 "Both scans return an article when this probability is at least 0.5."` | 4 — core expertise: semantic filter operators (R3: 3) | R2:W10; R3:W3 | should_fix | re_analysis — existing scan scores; §4.1 or §7 | No block basis; R3 marks it decision-bearing for D4; target: scan operating point |
| S18 | Give a revision and access date for every model card, explain the phrase in the JEV-9B entry, and add an archived copy for the blog post and the API document | SC-32 [SINGLE-REVIEWER] | Minor (R2:W13) | `text: References, JEV-9B entry "archived model name"` | 4 — general citation practice for non-archival sources | R2:W13 | consider | other — reference list entries | No dimension gate; target: References |
| S19 | Add a short table of throughput and per-query waiting time for each plan, and note the multi-GPU case | SC-33 [SINGLE-REVIEWER] | Major (R3:W1) | `text: §7 "The scoring runs batch requests within one question, whereas the agent runs batch requests across questions."` | 4 — core expertise: batching and capacity planning for LLM serving | R3:W1 | should_fix | other — one small table in §7 | Bears on the D4 warn; target: §7 comparison |
| S20 | From the recorded counts, compute a call-and-token estimate with separate rates for computed input, cached input and written tokens, and report its error against measured GPU time per plan beside the error of Equations 1 and 3 | SC-34 [SINGLE-REVIEWER] | Minor (R3:W5) | `text: §9 "These systems estimate cost from model calls and tokens."` | 3 — adjacent field: familiar with token-priced cost accounting, less with the cited optimizers' internals | R3:W5 | should_fix | re_analysis — existing counts; §5.5 or §9 | Bears on the D4 warn; target: the claim to the data-management community in §1 and §9 |
| S21 | Name in §10 the properties of the collection that limit transfer: public Wikipedia, film and book topics, articles of about 800 tokens that fit in one request | SC-35 [SINGLE-REVIEWER] | Minor (R3:W7) | `absence: §3.1 and §10 — expected a statement on whether results from public Wikipedia film and book articles transfer to private or longer-document collections; checked §3.1, §3.2, §7, §10` | 3 — general deployment experience; no measurement of the effect is known to me | R3:W7 | should_fix | sentence — §10 | Bears on R3's stakeholder criterion for D4; target: §10 |
| S22 | State that the effect of each cost lever named in §10 on recall was not measured, or add a run with a reasoning limit | SC-36 [SINGLE-REVIEWER] | Minor (R3:W8) | `text: §10 "an agent by writing less and keeping its conversations short"` | 4 — core expertise: cost levers in agent serving | R3:W8 | should_fix | sentence — §10 | Bears on the D4 warn; target: §10 design consequences |
| S23 | Report the memory given to each scan server and the peak cache use of each plan, and say whether scans and agents could run on the same card together | SC-37 [SINGLE-REVIEWER] | Minor (R3:W9) | `text: §3.3 "enough for 12 conversations at the limit"` | 4 — core expertise: GPU memory budgeting | R3:W9 | should_fix | sentence — §3.3 | Bears on R3's operator-quantities criterion for D4; target: §3.3 |
| S24 | Add one sentence in §3.2 on how shell commands were confined and one in §10 noting that the comparison leaves this operating cost out | SC-38 [SINGLE-REVIEWER] | Minor (R3:W10) | `text: §3.2 "The shell provides the standard Unix tools"` | 4 — core expertise: operating agent workloads | R3:W10 | should_fix | sentence — §3.2 and §10 | Bears on R3's stakeholder criterion for D4; target: §3.2 and §10 |
| S25 | Add a clause at first use for CUDA events, structured output, softmax and log-probability, calibrated temperature, top-p and top-k, and requests in flight; use a different word for an agent's run on a query than for one index lookup | SC-39 [SINGLE-REVIEWER] | Minor (R3:W11) | `text: §3.3 "We time every pass inside the engine with CUDA events and count each pass once"` | 3 — I know these terms, so I am estimating another reader's difficulty | R3:W11 | should_fix | sentence — §3.3 and §4.1 | Bears on the D4 warn; target: first-use definitions |
| S26 | Report the median and an upper percentile of GPU-seconds and elapsed time per query for each agent | SC-40 [SINGLE-REVIEWER] | Minor (R3:W12) | `figure: Figure 1, panel (a), one GPU-seconds value per agent with no spread across queries` | 3 — core expertise for the planning need; statistical reporting is a stated blind spot | R3:W12 | should_fix | re_analysis — existing per-query data; Figure 1 or Table 4 | Bears on R3's operator-quantities criterion for D4; target: Figure 1 and Table 3 |

### Source-Traceability Checklist

> Source order is preserved and no work order is suggested. Author triage is collected later as an explicit, complete sidecar.

- [ ] R1 — obligation `must_fix`: add the agent model, reasoning setting and agent design to the stated limits and scope the general sentences (SC-2)
- [ ] R2 — obligation `must_fix`: compare the cost model with measured GPU time, per term and per agent (SC-6)
- [ ] R3 — obligation `must_fix`: state why the retrieve-then-decide plan is out of scope and cover its literature, or evaluate it (SC-8)
- [ ] R4 — obligation `must_fix`: report intervals over queries and the number of executions per agent (SC-10)
- [ ] R5 — obligation `must_fix`: add an availability statement (SC-16)
- [ ] R6 — obligation `must_fix`: describe the sub-agent mechanism (SC-17)
- [ ] R7 — obligation `must_fix`: restate the fixed-cost comparison on the steady part of each run (SC-18)
- [ ] R8 — obligation `must_fix`: state the load condition with the cost ratio and give agent cost at other concurrency (SC-19)
- [ ] R9 — obligation `must_fix`: provide the agent prompt, action schema and tool-output formats (SC-20)
- [ ] R10 — obligation `must_fix`: relate the grouping result to earlier prefix-sharing work (SC-26)
- [ ] R11 — obligation `must_fix`: narrow the gap sentence and name the nearest earlier work (SC-27)
- [ ] R12 — obligation `must_fix`: connect decision models to pointwise relevance classifiers (SC-28)
- [ ] R13 — obligation `must_fix`: add the high-recall retrieval literature (SC-29)
- [ ] S1 — obligation `should_fix`: align the framing question with RQ1 to RQ3 and attach the collection size to the ratio (SC-1)
- [ ] S2 — obligation `should_fix`: collect the limits in one section (SC-3)
- [ ] S3 — obligation `should_fix`: state the query-selection rule, fill composition and seed (SC-4)
- [ ] S4 — obligation `should_fix`: compare directly with the closest cited work (SC-5)
- [ ] S5 — obligation `should_fix`: report coefficient values or describe how to fit them elsewhere (SC-7)
- [ ] S6 — obligation `should_fix`: report precision in some form (SC-9)
- [ ] S7 — obligation `should_fix`: bring the abstract and §8 wording of the answer-count explanation in line with §7 (SC-11)
- [ ] S8 — obligation `consider`: tabulate the §5.2 per-agent statistics (SC-12)
- [ ] S9 — obligation `consider`: rename the Same count column and add the Qwen scan column (SC-13)
- [ ] S10 — obligation `should_fix`: add the sample condition to the §8 item and §6 takeaway (SC-14)
- [ ] S11 — obligation `consider`: complete the author block and keywords (SC-15)
- [ ] S12 — obligation `should_fix`: report the attribution rule's constants and its sensitivity (SC-21)
- [ ] S13 — obligation `should_fix`: state the development set and JEV-9B's training data (SC-22, SC-23)
- [ ] S14 — obligation `should_fix`: add recall to the collection caveat and say what the fill does to the agents (SC-24)
- [ ] S15 — obligation `should_fix`: report medians and the distribution of answer-count differences (SC-25)
- [ ] S16 — obligation `should_fix`: define the same-count edge cases and add a plan-independent cut (SC-30)
- [ ] S17 — obligation `should_fix`: report recall against answers per query for both scans (SC-31)
- [ ] S18 — obligation `consider`: pin the decision-model sources (SC-32)
- [ ] S19 — obligation `should_fix`: add throughput and per-query waiting time per plan (SC-33)
- [ ] S20 — obligation `should_fix`: quantify the error of a call-and-token estimate (SC-34)
- [ ] S21 — obligation `should_fix`: name the collection properties that limit transfer (SC-35)
- [ ] S22 — obligation `should_fix`: say that the levers' effect on recall was not measured (SC-36)
- [ ] S23 — obligation `should_fix`: report memory per scan server and peak cache use (SC-37)
- [ ] S24 — obligation `should_fix`: say how shell commands were confined and that this cost is left out (SC-38)
- [ ] S25 — obligation `should_fix`: gloss the serving and modelling terms (SC-39)
- [ ] S26 — obligation `should_fix`: report the median and an upper percentile of per-query agent cost (SC-40)

### Journal-Supplied Deadline (Optional Transport)

- **Exact deadline from source letter**: `NOT PROVIDED`
- No deadline, duration or work estimate is inferred.

### Response Letter Template

Please use the format in `templates/revision_response_template.md` to respond to every roadmap item, one by one. The response must include:

1. A response and a description of the change for each required item (R1 to R13).
2. A response for each suggested item (S1 to S26): adopted, or the reason for not adopting.
3. Change markup in the revised manuscript.
4. A cross-reference table of new page numbers or paragraphs.

### Closing

We encourage you to consider the reviewers' comments carefully and to submit a substantially revised manuscript. The revised manuscript will undergo another round of review.

---

## Part 3: Reviewer Report Summary (Appendix)

### Journal-Fit Review Report Summary
- Recommendation: none issued (the seat issues no editorial decision) | Confidence: 4; 3 where a finding touches measurement attribution or IR evaluation practice
- Scores: D5 pass, D6 warn
- Key Point: an honest, clearly organised measurement study whose contribution is not yet established: one operating point, recall as the only quality measure, no intermediate plan, a cost model with no reported fit, and one-sentence positioning; the gaps are repairable and the writing needs little work.

### Reviewer 1 (Methodology) Summary
- Recommendation: Major Revision (the seat's own view from D1 and D3) | Confidence: 4
- Scores: D1 block (repairable), D3 block (repairable)
- Key Point: the measurement is carefully bounded and the ten-fold cost gap and the prefill-against-decoding split are well supported for the tested condition, but agent numbers have no variance estimate and the cost model is never compared with measured time; both are repairable largely from logs the authors hold.

### Reviewer 2 (Domain) Summary
- Recommendation: none stated in the card | Confidence: 4 on retrieval evaluation, semantic operators and prior work; 2 on the engine mechanisms of Sections 4 to 6
- Scores: D2 block (repairable)
- Key Point: no factual error was found, but the study's position in the field is drawn incorrectly because the retrieve-then-decide plan and three bodies of prior work are missing; precision, collection construction and the agents' instructions limit what the recall comparison supports.

### Reviewer 3 (Perspective) Summary
- Recommendation: none stated in the card | Confidence: 4
- Scores: D4 warn
- Key Point: the paper is easy to follow for an outside reader and several results are directly usable by an operator, but it is less useful as a basis for a choice: the ratio holds at full agent load, the agent cost model cannot be applied as given, the extra answers are of unknown value, and the plan in between is missing.

### Devil's Advocate Summary
- Recommendation: N/A — findings only
- Scores: D3 block (repairable)
- Key Challenge: No unresolved Critical challenge; the CRITICAL table is empty. The four MAJOR rows argue that the comparative result is a property of the chosen operating point (collection size, 12 concurrent searches, reasoning enabled) and that the cost model, the one instrument that would let a reader move off that point, is not shown to fit.

### Step 1a: Reviewer Summary Matrix

| Dimension | Journal-Fit Reviewer | R1 (Methodology) | R2 (Domain) | R3 (Cross-disciplinary) |
|-----------|----------------------|-------------------|-------------|------------------------|
| Overall Recommendation | None issued | Major Revision | None stated | None stated |
| Confidence / scope disclosure | 4; 3 on measurement attribution and IR evaluation; figures read from captions and values; several 2025 and 2026 sources not verified | 4; retrieval-benchmark conventions are a stated blind spot | 4 on retrieval and prior work; 2 on engine mechanisms; several 2026 sources not read | 4; evaluation with incomplete judgments is adjacent; statistical method left to other seats |
| Key Strengths | S1 to S7: contribution type stated plainly; traceable research questions; equal-count control; consistent numbers; untested points stated; actionable agent-side finding; worked example | S1 to S8: defined cost boundary; one-factor agent comparison; matched-count control; controlled caching study; numbers reconcile; untested points named; settings pinned; incomplete judgments handled openly | S1 to S6: recall scoped to listed matches; same-count column; benchmark fits the task; agents isolate the tool; serving systems characterised correctly; no extrapolation beyond what was run | S1 to S6: cost quantities with units and contents; serving mechanics explained; equal-count comparison; limits stated where they apply; tool time measured as negligible; cached tokens shown not to be free in decoding |
| Key Weaknesses | (→ Step 1b) | (→ Step 1b) | (→ Step 1b) | (→ Step 1b) |
| # of Questions | 6 | 5 | 6 | 5 |
| # of Minor Issues | 8 | 8 | 5 | 7 |

The DA card has 4 questions and 6 Minor rows. Each seat's Questions for Authors and Minor Issues list is below the finding threshold and is not a roadmap row; they are in the full cards.

### Step 1b: Weakness Sub-Claim Inventory

A seat not listed for a sub-claim has the position `not-mentioned`. Counts are agree / conflict / silent over the four non-DA seats, with the silent seats named. A DA row is listed for visibility and is never counted. `disputed (severity)` marks a seat that tags the same sub-claim with a materially different severity; `disputed (remedy)` marks an incompatible remedy. Severity and confidence are copied from the parent finding; the typed anchors are in the Finding Index below.

| sub_claim_id | Sub-claim | Positions (seat: position, parent finding, severity, confidence) | agree / conflict / silent | Disposition | Roadmap |
|---|---|---|---|---|---|
| SC-1 | The framing question (when a scan beats an agent) is answered at one collection size; the cost ratio is set by that size and the break-even is an extrapolation | EIC: raised, W1, Major, 4 · R1: disputed (severity), W10, Minor, 4 · R3: disputed (severity), W6, Minor, 4 · DA row: Minor "Question asked against answer given", 4 | 1 / 2 / 1 (R2) | SPLIT | S1 |
| SC-2 | Stated limits omit the single agent model with reasoning on and the single agent design, while general sentences speak of agents | EIC: raised, W2, Major, 4 · R1: disputed (severity), W11, Minor, 4 · R2: disputed (severity), W11, Minor, 3 · DA row: M4, MAJOR, 4 | 1 / 2 / 1 (R3) | SPLIT | R1 |
| SC-3 | Limits have no dedicated section and omit the engine version and the scan model's shared base model | EIC: raised, W2, Major, 4 | 1 / 0 / 3 (R1, R2, R3) | SINGLE-REVIEWER | S2 |
| SC-4 | The query-selection rule and the composition of the fill are not specified | EIC: raised, W2, Major, 4 · R2: corroborated, W3, Major, 4 · R1: disputed (severity), W8, Minor, 3 | 2 / 1 / 1 (R3) | SPLIT | S3 |
| SC-5 | Positioning against the closest cited work is one sentence, with no direct comparison | EIC: raised, W3, Major, 3 | 1 / 0 / 3 (R1, R2, R3) | SINGLE-REVIEWER | S4 |
| SC-6 | Equations 1 to 3 are never compared with measured time and no term size is reported, so the "explains" claim rests on counts alone | EIC: raised, W4, Major, 4 · R1: corroborated, W2, Major, 4 · R3: corroborated, W2, Major, 3 · DA row: M1, MAJOR, 4 | 3 / 0 / 1 (R2) | CONSENSUS-3 | R2 |
| SC-7 | Fitted coefficient values for the tested deployment are not reported, so a reader cannot apply the model | R3: raised, W2, Major, 3 · EIC: disputed (remedy), W4, Major, 4 · R1: disputed (remedy), W2, Major, 4 | 1 / 2 / 1 (R2) | SPLIT | S5 |
| SC-8 | The retrieve-then-decide plan is neither evaluated nor ruled out with a reason | EIC: raised, W5, Major, 3 · R2: corroborated, W1, Major, 4 · R3: corroborated, W4, Major, 4 · DA row: Minor "Intermediate plan not discussed", 3 | 3 / 0 / 1 (R1) | CONSENSUS-3 | R3 |
| SC-9 | Recall is the only quality measure; no form of precision is reported | EIC: raised, W6, Major, 3 · R2: corroborated, W2, Major, 5 · R3: corroborated, W3, Major, 3 | 3 / 0 / 1 (R1) | CONSENSUS-3 | S6 |
| SC-10 | Sampled agents are reported from one execution with no run count, spread or interval, while small differences are interpreted | EIC: raised, W7, Major, 3 · R1: corroborated, W1, Major, 5 · DA row: Minor "Run-to-run variability", 3 | 2 / 0 / 2 (R2, R3) | CORROBORATED | R4 |
| SC-11 | The abstract and §8 state the answer-count explanation more firmly than §7; the wording reads as a cause | EIC: raised, W8, Minor, 4 · R2: corroborated, W9, Minor, 4 · DA row: M2, MAJOR, 4 | 2 / 0 / 2 (R1, R3) | CORROBORATED | S7 |
| SC-12 | Several §5.2 statistics are attributed to Table 2 but appear only in prose | EIC: raised, W9, Minor, 4 | 1 / 0 / 3 (R1, R2, R3) | SINGLE-REVIEWER | S8 |
| SC-13 | The Same count column of Table 4 reports the JEV scan's number in agent rows | EIC: raised, W10, Minor, 4 | 1 / 0 / 3 (R1, R2, R3) | SINGLE-REVIEWER | S9 |
| SC-14 | The §8 item and the §6 takeaway drop the conditions of the grouping measurement | EIC: raised, W11, Minor, 4 | 1 / 0 / 3 (R1, R2, R3) | SINGLE-REVIEWER | S10 |
| SC-15 | Author affiliations, contact and keywords are missing | EIC: raised, W12, Minor, 4 | 1 / 0 / 3 (R1, R2, R3) | SINGLE-REVIEWER | S11 |
| SC-16 | No statement on the availability of code, timing instrumentation, configurations or run logs | EIC: raised, W12, Minor, 4 · R1: disputed (severity), W5, Major, 4 · R3: disputed (severity), W2, Major, 3 | 1 / 2 / 1 (R2) | SPLIT | R5 |
| SC-17 | The sub-agent mechanism is not described | EIC: raised, W13, Minor, 4 · R1: disputed (severity), W5, Major, 4 · R2: disputed (severity), W4, Major, 3 | 1 / 2 / 1 (R3) | SPLIT | R6 |
| SC-18 | The fixed-cost rise is attributed to tools, but it tracks realized concurrency, and the shell-wait account fails on the printed numbers | R1: raised, W3, Major, 4 · DA row: Minor "Sharing mechanism", 3 | 1 / 0 / 3 (EIC, R2, R3) | SINGLE-REVIEWER, DA-corroborated | R7 |
| SC-19 | The one-tenth cost ratio holds for agents at 12 concurrent searches against an ungrouped scan, and the condition is not stated with it | R1: raised, W4, Major, 4 · R3: corroborated, W1, Major, 4 · DA row: M3, MAJOR, 4 | 2 / 0 / 2 (EIC, R2) | CORROBORATED | R8 |
| SC-20 | The agent's prompt, action schema and tool-output formats are not given | R1: raised, W5, Major, 4 · R2: corroborated, W4, Major, 3 | 2 / 0 / 2 (EIC, R3) | CORROBORATED | R9 |
| SC-21 | The within-pass attribution rule uses unreported constants and is not tested for sensitivity | R1: raised, W6, Minor, 4 | 1 / 0 / 3 (EIC, R2, R3) | SINGLE-REVIEWER | S12 |
| SC-22 | The queries on which the prompt, limits, concurrency and choice of decision model were settled are not stated | R1: raised, W7, Minor, 3 · R2: corroborated (choice of JEV-9B), W12, Minor, 3 | 2 / 0 / 2 (EIC, R3) | CORROBORATED | S13 |
| SC-23 | JEV-9B's training data and any overlap with QUEST or CRUMB are not described | R1: raised, W7, Minor, 3 · R2: corroborated, W12, Minor, 3 | 2 / 0 / 2 (EIC, R3) | CORROBORATED | S13 |
| SC-24 | The collection's construction affects the agents differently from the scan, and the effect on recall is not discussed | R1: raised, W8, Minor, 3 · R3: corroborated, W6, Minor, 4 · R2: disputed (severity), W3, Major, 4 · DA row: Minor "Enriched collection", 4 | 2 / 1 / 1 (EIC) | SPLIT | S14 |
| SC-25 | The mean answer count that carries the matched-count narrative is set by two queries | R1: raised, W9, Minor, 4 · DA row: M2, MAJOR, 4 | 1 / 0 / 3 (EIC, R2, R3) | SINGLE-REVIEWER, DA-corroborated | S15 |
| SC-26 | The grouping result is not related to earlier work on sharing cached prefixes | R2: raised, W5, Minor, 4 | 1 / 0 / 3 (EIC, R1, R3) | SINGLE-REVIEWER | R10 |
| SC-27 | The gap sentence is broader than the literature allows | R2: raised, W6, Minor, 4 | 1 / 0 / 3 (EIC, R1, R3) | SINGLE-REVIEWER | R11 |
| SC-28 | Decision models are not connected to the pointwise reranking literature | R2: raised, W7, Minor, 4 | 1 / 0 / 3 (EIC, R1, R3) | SINGLE-REVIEWER | R12 |
| SC-29 | The high-recall retrieval literature is absent | R2: raised, W8, Minor, 4 | 1 / 0 / 3 (EIC, R1, R3) | SINGLE-REVIEWER | R13 |
| SC-30 | The same-count comparison leaves cases undefined and has no cut independent of a plan's output | R2: raised, W9, Minor, 4 · DA row: M2, MAJOR, 4 | 1 / 0 / 3 (EIC, R1, R3) | SINGLE-REVIEWER, DA-corroborated | S16 |
| SC-31 | One cutoff is reported for the scans, with no recall-against-answer-count curve | R2: raised, W10, Minor, 4 · R3: disputed (severity), W3, Major, 3 | 1 / 1 / 2 (EIC, R1) | SPLIT | S17 |
| SC-32 | Several sources for the decision models are not pinned | R2: raised, W13, Minor, 4 | 1 / 0 / 3 (EIC, R1, R3) | SINGLE-REVIEWER | S18 |
| SC-33 | Throughput, per-query waiting time and the multi-GPU case are left for the reader to derive | R3: raised, W1, Major, 4 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S19 |
| SC-34 | The claim that call-and-token estimates do not answer the question is argued and not quantified | R3: raised, W5, Minor, 3 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S20 |
| SC-35 | Transfer from public Wikipedia film and book articles to other collections is not discussed | R3: raised, W7, Minor, 3 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S21 |
| SC-36 | The conclusion names cost levers without saying what they do to recall | R3: raised, W8, Minor, 4 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S22 |
| SC-37 | GPU memory held by each plan is not compared | R3: raised, W9, Minor, 4 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S23 |
| SC-38 | The operating cost of giving a model a shell is outside every measure | R3: raised, W10, Minor, 4 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S24 |
| SC-39 | Some serving and modelling terms have no gloss, and "search" has two senses | R3: raised, W11, Minor, 3 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S25 |
| SC-40 | Agent cost and elapsed time are one value per agent, with no spread across queries | R3: raised, W12, Minor, 3 | 1 / 0 / 3 (EIC, R1, R2) | SINGLE-REVIEWER | S26 |

Adjacent sub-claims kept apart: SC-10 concerns uncertainty for inference and SC-40 concerns the per-query distribution an operator plans on, and R3 states that it makes no comment on statistical treatment. SC-5, SC-27 and SC-34 anchor in the closing sentences of Section 9 but make different claims (comparison with the closest serving work, breadth of the gap sentence, size of the error of a call-and-token estimate).

### Finding Index

Severity, confidence and evidence anchor are copied from the cards as tagged.

**EIC (Journal-Fit Reviewer)**

| Finding | Severity | Confidence | Evidence Anchor | Sub-claim(s) |
|---|---|---|---|---|
| W1 | Major | 4 | `text: §1 ¶4 "In this work we ask when scanning with a decision model beats agentic search on cost and recall"` | SC-1 |
| W2 | Major | 4 | `text: §10 ¶2 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."` | SC-2, SC-3, SC-4 |
| W3 | Major | 3 | `text: §9 "These studies examine serving workloads on their own."` | SC-5 |
| W4 | Major | 4 | `text: §5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."` | SC-6, SC-7 |
| W5 | Major | 3 | `absence: §3.2 and Table 1 — expected a plan that runs the decision model only on index-retrieved candidates, or a stated reason for leaving it out; checked §1, §2, §3.2, Table 1, §7, §9, §10` | SC-8 |
| W6 | Major | 3 | `text: §7 "we cannot say how many of these additional answers are correct"` | SC-9 |
| W7 | Major | 3 | `absence: §3.3 Running and Measuring the Experiments — expected repeated executions or uncertainty intervals for agent recall and GPU time; checked §3.3, §5.2, §5.4, §5.5, §7, Tables 2 to 4, captions of Figures 1, 2 and 4` | SC-10 |
| W8 | Minor | 4 | `text: Abstract "The scan's lead comes from returning more answers"` | SC-11 |
| W9 | Minor | 4 | `text: §5.2 "between 38 and 50 replies per query"` | SC-12 |
| W10 | Minor | 4 | `table: Table 4, Same count (%) column header and its values in the four agent rows` | SC-13 |
| W11 | Minor | 4 | `text: §8 "Grouping queries that share articles lets the prefix cache supply 67.5% of prompt tokens and cuts scan GPU time threefold."` | SC-14 |
| W12 | Minor | 4 | `absence: title block and end matter — expected author affiliations, keywords and a code or data availability statement; checked title block, Abstract, §3.3, §10, References` | SC-15, SC-16 |
| W13 | Minor | 4 | `text: §3.2 "hand a task to a sub-agent"` | SC-17 |

**R1 (Methodology)**

| Finding | Severity | Confidence | Evidence Anchor | Sub-claim(s) |
|---|---|---|---|---|
| W1 | Major | 5 | `absence: Sections 3.3, 5 and 7 — expected a repeat count, a run-to-run spread, or a per-query interval for agent recall and GPU time; checked Sections 3.3, 5.2, 5.4, 5.5, 7, 8 and 10, Tables 2 to 4, and Figures 1, 2 and 4` | SC-10 |
| W2 | Major | 4 | `text: §5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."` | SC-6, SC-7 |
| W3 | Major | 4 | `text: §5.5 "a search that waits for a command takes no part in the passes and leaves their fixed cost to fewer requests"` | SC-18 |
| W4 | Major | 4 | `text: §6.4 "The comparison in the next section uses ungrouped scans, so it shows the scan at its most expensive."` | SC-19 |
| W5 | Major | 4 | `absence: whole manuscript — expected the agent prompt and action schema, the engine timing hooks, and a statement on availability of code, configurations and run logs; checked Sections 3.2, 3.3, 5 and 10, the reference list and the front matter` | SC-16, SC-17, SC-20 |
| W6 | Minor | 4 | `text: §3.3 "each request takes an equal share of the pass's fixed cost, a request that writes a token adds its own cost"` | SC-21 |
| W7 | Minor | 3 | `absence: Sections 3 and 4.1 — expected a statement of which queries were used to develop the agent prompt, the stopping limits and the choice of decision model, and whether JEV-9B's training data overlaps the benchmark; checked Sections 3.1, 3.2, 3.3, 4.1, 7 and 10` | SC-22, SC-23 |
| W8 | Minor | 3 | `text: §3.1 "most of them drawn at random from articles that are not listed matches of any CRUMB query"` | SC-4, SC-24 |
| W9 | Minor | 4 | `text: §7 "JEV's two largest queries return 1,328 and 797 answers, 57% of all its answers"` | SC-25 |
| W10 | Minor | 4 | `text: §1 "we ask when scanning with a decision model beats agentic search on cost and recall"` | SC-1 |
| W11 | Minor | 4 | `text: §10 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."` | SC-2 |

**R2 (Domain)**

| Finding | Severity | Confidence | Evidence Anchor | Sub-claim(s) |
|---|---|---|---|---|
| W1 | Major | 4 | `absence: §3.2 and Table 1 — expected a plan that applies the decision model only to index-retrieved candidates, or a stated reason for leaving it out; checked §1, §2, §3.2, Table 1, §6, §7, §9, §10` | SC-8 |
| W2 | Major | 5 | `text: §7 "Because the benchmark lists only part of the matches for each query, we cannot tell how many of these extra answers are relevant."` | SC-9 |
| W3 | Major | 4 | `text: §3.1 "most of them drawn at random from articles that are not listed matches of any CRUMB query"` | SC-4, SC-24 |
| W4 | Major | 3 | `absence: §3.2 Search agents — expected the instructions given to the agent and its sub-agents, including what they are told about completeness and when to finish; checked §3.2, §3.3, §5.1, §5.2, §7, §10` | SC-17, SC-20 |
| W5 | Minor | 4 | `absence: §6 and §9 — expected a discussion of earlier work that orders or groups LLM requests in analytic queries to share cached prefixes; checked §1, §4.2, §6.1 to §6.4, §9, References` | SC-26 |
| W6 | Minor | 4 | `text: §9 "These systems estimate cost from model calls and tokens."` | SC-27 |
| W7 | Minor | 4 | `text: §9 "A reranker such as monoT5 estimates the relevance of articles returned by a retriever"` | SC-28 |
| W8 | Minor | 4 | `text: §5.1 "The agent does not stop there, because it has no way of knowing how many matches exist."` | SC-29 |
| W9 | Minor | 4 | `text: §7 "we cut the scan's answers for each query to the number that the agent returned for that query"` | SC-11, SC-30 |
| W10 | Minor | 4 | `text: §4.1 "Both scans return an article when this probability is at least 0.5."` | SC-31 |
| W11 | Minor | 3 | `text: §10 "Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules."` | SC-2 |
| W12 | Minor | 3 | `text: §3.2 "JEV-9B is a decision model that adds a small set of weights trained for yes-or-no decisions and calibration settings for its answer scores"` | SC-22, SC-23 |
| W13 | Minor | 4 | `text: References, JEV-9B entry "archived model name"` | SC-32 |

**R3 (Perspective)**

| Finding | Severity | Confidence | Evidence Anchor | Sub-claim(s) |
|---|---|---|---|---|
| W1 | Major | 4 | `text: §7 "The scoring runs batch requests within one question, whereas the agent runs batch requests across questions."` | SC-19, SC-33 |
| W2 | Major | 3 | `equation: Equation 3, the coefficients g_p, f_d, a_d and c_d, for which no fitted value or estimate error is reported` | SC-6, SC-7, SC-16 |
| W3 | Major | 3 | `text: §7 "two largest queries return 1,328 and 797 answers, 57% of all its answers"` | SC-9, SC-31 |
| W4 | Major | 4 | `absence: §3.2 Table 1 and §7 Table 4 — expected a plan that applies the decision model only to the top-ranked articles of the BM25 or vector index; checked §2, §3.2, Table 1, §6, §7, Table 4, §9, §10` | SC-8 |
| W5 | Minor | 3 | `text: §9 "These systems estimate cost from model calls and tokens."` | SC-34 |
| W6 | Minor | 4 | `text: §7 "below that size the scan would be cheaper"` | SC-1, SC-24 |
| W7 | Minor | 3 | `absence: §3.1 and §10 — expected a statement on whether results from public Wikipedia film and book articles transfer to private or longer-document collections; checked §3.1, §3.2, §7, §10` | SC-35 |
| W8 | Minor | 4 | `text: §10 "an agent by writing less and keeping its conversations short"` | SC-36 |
| W9 | Minor | 4 | `text: §3.3 "enough for 12 conversations at the limit"` | SC-37 |
| W10 | Minor | 4 | `text: §3.2 "The shell provides the standard Unix tools"` | SC-38 |
| W11 | Minor | 3 | `text: §3.3 "We time every pass inside the engine with CUDA events and count each pass once"` | SC-39 |
| W12 | Minor | 3 | `figure: Figure 1, panel (a), one GPU-seconds value per agent with no spread across queries` | SC-40 |

**DA (rows listed for visibility; never counted)**

| Row | Band | Confidence | Evidence Anchor | Sub-claim(s) it reports |
|---|---|---|---|---|
| M1 | MAJOR | 4 | `text: Section 5.5 "The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients."` | SC-6 |
| M2 | MAJOR | 4 | `text: Section 7 "The scan's 12.5-point lead over the Vector agent therefore comes mostly from the additional answers it returns, about 29 more per query."` | SC-11, SC-25, SC-30 |
| M3 | MAJOR | 4 | `text: Section 7 "The scoring runs batch requests within one question, whereas the agent runs batch requests across questions."` | SC-19 |
| M4 | MAJOR | 4 | `text: Abstract "A scan mostly processes input text, whereas an agent mostly generates tokens."` | SC-2 |
| Minor: Sharing mechanism | Minor | 3 | `text: Section 5.5 "This is consistent with their shell time, the longest of the four agents"` | SC-18 |
| Minor: Enriched collection | Minor | 4 | `text: Section 3.1 "the collection holds more known matches than a random sample of the same size would"` | SC-24 |
| Minor: Run-to-run variability | Minor | 3 | `absence: Sections 3.3 and 7 — expected a measure of per-query or run-to-run variability for agent recall and GPU time; checked Sections 3.2, 3.3, 5.2, 5.5, 7, 8, 10, Tables 2 to 4, Figures 1 to 4` | SC-10 |
| Minor: Ceiling of the grouping saving | Minor | 3 | `text: Section 6.1 "It stores a prompt in blocks of 576 tokens and reuses only complete blocks."` | none (reported by the DA only) |
| Minor: Question asked against answer given | Minor | 4 | `text: Section 1 "In this work we ask when scanning with a decision model beats agentic search on cost and recall"` | SC-1 |
| Minor: Intermediate plan not discussed | Minor | 3 | `text: Section 2 "We compare two plans."` | SC-8 |

### Full Reviewer Reports

The five complete Phase 2 cards are the author's reference for every finding, question and minor issue:

- EIC: `/private/tmp/claude-501/s/766913558907/scratchpad/review/seat-eic/phase2.md`
- R1: `/private/tmp/claude-501/s/766913558907/scratchpad/review/seat-methodology/phase2.md`
- R2: `/private/tmp/claude-501/s/766913558907/scratchpad/review/seat-domain/phase2.md`
- R3: `/private/tmp/claude-501/s/766913558907/scratchpad/review/seat-perspective/phase2.md`
- DA: `/private/tmp/claude-501/s/766913558907/scratchpad/review/seat-da/phase2.md`


## Attachment: Suggested-Reference Check (advisory, #1001)

Suggested-reference check (script output, not a reviewer finding; #1001)
Seats read: R2, R3 (complete).

| Seat | # | Reference | Result |
|---|---|---|---|
| R2 | 1 | Liu, S. et al. (2024) "Optimizing LLM Queries in Relational Workloads" arXiv:2403.05821 | Found in an index |
| R2 | 2 | Kang, D. et al. (2020) "Approximate Selection with Guarantees using Proxies" | Found in an index |
| R2 | 3 | Nogueira, R. et al. (2019) "Passage Re-ranking with BERT" arXiv:1901.04085 | Found in an index |
| R2 | 4 | Cormack, G. V. et al. (2014) "Evaluation of Machine-Learning Protocols for Technology-Assisted Review in Electronic Discovery" | Found in an index |
| R2 | 5 | Zobel, J. (1998) "How Reliable Are the Results of Large-Scale Information Retrieval Experiments?" | Found in an index |
| R2 | 6 | Hawking, D. et al. (2003) "On Collection Size and Retrieval Effectiveness" | Found in an index |
| R2 | 7 | Yao, S. et al. (2023) "ReAct: Synergizing Reasoning and Acting in Language Models" arXiv:2210.03629 | Found in an index |
| R3 | 1 | Cormack, G. V. et al. (2014) "Evaluation of machine-learning protocols for technology-assisted review in electronic discovery" | Found in an index |
| R3 | 2 | Drummond, M. F. et al. (2015) "Methods for the Economic Evaluation of Health Care Programmes" | Found in an index |
| R3 | 3 | Dean, J. et al. (2013) "The Tail at Scale" doi:10.1145/2408776.2408794 | Found in an index |
| R3 | 4 | Kang, D. et al. (2017) "NoScope: Optimizing Neural Network Queries over Video at Scale" arXiv:1703.02529 | Found in an index |

"Found" means an index holds a record with this DOI or arXiv ID and title, or with this title. It does not show that the work supports the recommendation, or that the authors and year are right.


## Attachment: Reviewer Claim Check (advisory, #1002)

The judge answered 53 of 53 findings from 5 reviewers: it marked 2 as contradicted, and 0 cannot be checked from the manuscript alone.

The judge marked these findings as contradicted by the manuscript. The script checked only the words of each quote: that they occur in the manuscript, or, for words the finding quotes, that they do not. The judge gave the locations, and the script did not check them. Read each quote to decide:
- Reviewer 3 · W5: The claim that call-and-token cost estimates do not answer the question is argued and not quantified
  > “They write 15--19% more tokens and, for the BM25 and Both agents, generate more of them in passes shared by fewer requests.” (Section 5.5, What the model shows, second paragraph)
- Reviewer 1 · W8: The construction of the query set and the collection is under-specified
  > “The rest are other Wikipedia articles from the benchmark, most of them drawn at random from articles that are not listed matches of any CRUMB query.” (Section 3.1, second paragraph)

The author decides what to do with each row. This check does not change the decision, the consensus counts, or the Revision Roadmap. The judge is the session model; as this judge, the #1002 contrast test passed Claude Opus 5.5 and Claude Fable 5.1 (gpt-6-astra and Gemini 4 Argon passed it in part one, through other transports); other models are untested.


## Attachment: Acronym Check (advisory, #849)

### Acronym check (advisory; no reply needed)
Coverage: body, English abstract (partial)
Not in this input: Chinese abstract.

| Scope | Line | Rule | Acronym | Uses |
|---|---|---|---|---|
| Body | 14 | Not defined | GPU | 79 |
| Body | 18 | Not defined | API | 1 |
| Body | 18 | Not defined | JEV | 26 |
| Body | 20 | Not defined | CRUMB | 4 |
| Body | 20 | Not defined | LOTUS | 2 |
| Body | 20 | Not defined | vLLM | 7 |
| Body | 22 | Not defined | RQ1 | 2 |
| Body | 24 | Not defined | RQ2 | 2 |
| Body | 26 | Not defined | RQ3 | 2 |
| Body | 42 | Not defined | AND | 1 |
| Body | 42 | Not defined | NOT | 1 |
| Body | 42 | Not defined | QUEST | 2 |
| Body | 58 | Not defined | BM25 | 17 |
| Body | 75 | Not defined | GiB | 2 |
| Body | 79 | Not defined | NVIDIA | 1 |
| Body | 85 | Not defined | CUDA | 1 |
| Body | 172 | Not defined | CPU | 4 |
| Body | 320 | Not defined | SGLang | 1 |
| EN abstract | 10 | Not defined | CRUMB | 1 |
| EN abstract | 10 | Not defined | GPU | 6 |
| EN abstract | 10 | Not defined | JEV | 1 |
| EN abstract | 10 | Not defined | vLLM | 1 |
