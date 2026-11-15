---
name: experiment-design
description: Produce a written experiment design for ThinkFast-QueryFaster BEFORE any implementation, code change or cluster job - the claims to test, and an explicit, researched, justified choice for every decision (datasets, queries, ground truth, models, agent and scan configuration, engine, hardware, metrics, budgets, statistics, baselines). Use this at the start of the project and of every new study or phase, and whenever the user says "design the experiment", "plan the evaluation", "what should we compare", "which models/datasets should we use", "let's rethink the setup", or is about to implement or run something that has no approved design yet. The midterm report supplies only the overall idea; its experiments, results, models, datasets and values are discarded and must not be used as a starting point. Always follow it with the design-critique skill before anything is built.
---

# Experiment design

The job is to decide, on paper, what will be built and run and why, so that the
implementation executes a plan instead of accumulating choices made at the
keyboard. A design is finished when someone who disagrees with it could say
exactly which decision they disagree with.

## What the midterm report is for

The repository root holds a midterm report. Read its **Introduction, Problem
Statement and Background** to understand the idea. That idea is the only thing
carried forward:

> For a natural-language query that needs *every* matching document in a corpus,
> when does scanning the whole corpus with a decision model (a model that
> evaluates a predicate per document and returns a decision without decoding,
> so its cost is prefill and it batches) beat an LLM agent that searches
> iteratively with a retrieval tool, on cost and on recall? Characterize the
> trade-off and the conditions under which each wins.

Everything else in that report - its progress table, methodology, datasets,
models, agent configurations, preliminary results, lessons and timeline - comes
from earlier experiments that the user considers **wrong**. So does any code or
result file from that work (a teammate's implementation exists on the `main`
branch). Do not use any of it as evidence, as a default, as a baseline, as a
sanity anchor, or as a list of candidates that gets first consideration. Do not
quote its numbers. Do not start from its code. If something from it seems worth
reusing, it has to earn its place the same way any other option does, through
this design process, and the design should not mention where it came from as a
point in its favour.

Design from the question and from research, as if nothing had been run.

## The gate

No implementation, no new code path, and no cluster job for a study until:

1. a design document exists for it,
2. `design-critique` has reviewed it and its blocking findings are resolved or
   explicitly accepted by the user, and
3. the user has approved it.

If asked to implement something that has no design, say so and offer to write
the design first. A pilot whose only purpose is to *inform* a design decision is
allowed before approval, but it must be named in the design as a pilot, kept
small, and its numbers never reported as results.

## Process

### 1. Start from the claim

Write the claims the study should be able to support or refute, each as a
sentence that a result could contradict. For each, state the regime it is about
(corpus size, answer-set size, query type, one query or a workload of many, one
GPU or several, interactive or batch use). Vague claims produce unfalsifiable
designs: "the scan is better" has to become something like "at equal
GPU-seconds per query, the scan's recall exceeds the agent's on collections of
size N with answer sets above M".

Then ask what the *strongest objection* to each claim would be if the result
came out as hoped. The design has to answer those objections in advance; most of
the decisions below exist to do that.

### 2. Inventory the decisions

Work through `references/decision-inventory.md`. It lists every decision this
kind of comparison requires, grouped (claim and scope, task and ground truth,
datasets, queries, scan arm, agent arm, parity between arms, engine and
hardware, metrics and cost, statistics, baselines, reporting), with what to
weigh for each. Add decisions the inventory misses.

Every number is a decision. Document length limits, results per search, step
caps, token caps, thresholds, batch sizes, corpus sizes, the number of queries,
the number of seeds: none of these has a natural value, and each gets a row.

### 3. For each decision: options, evidence, choice

For every decision record:

- **Options** actually considered - at least two, including "do not do this".
- **Evidence** for choosing among them. In order of strength: published work or
  documentation that was read (cite it); a measurement from a pilot run under
  this design; a stated assumption. Label which it is.
- **Choice**, and the one-sentence reason.
- **What it favours.** Does this choice help the scan, the agent, or neither?
  A comparison is fair when the choices favouring each side are visible and
  roughly balanced, or when the favoured side is the one the claim is against.
- **Sensitivity.** If this choice is wrong, which claim changes? If the answer
  is "the headline", the design needs an ablation over this decision.
- **Status:** `open` (needs research or a pilot), `provisional`, or `locked`.

Use research, not recall. Models, benchmarks and engine releases move faster
than anyone's memory of them. For datasets, models and engine versions, search
the web (WebSearch; load it with ToolSearch if it is listed as deferred) and
read the primary source (the `web-fetch` agent, a model card, a data card, a
paper, release notes) before proposing one: confirm it exists, what it was
trained on or how it was labelled, its licence, its limits, and whether it runs
on the hardware available. Cite what was read, with the URL. Mark anything not
verified as an assumption. When several independent questions need digging,
research them in parallel with subagents.

Questions worth researching for this idea in particular:

- How do published comparisons of exhaustive LLM filtering and agentic or
  iterative retrieval define cost and fairness? What did they hold fixed?
- What are the established evaluation practices for high-recall retrieval
  (total-recall and technology-assisted-review work, systematic-review
  screening, e-discovery)? Which metrics, stopping rules and baselines do they
  treat as mandatory?
- Which collections have genuinely complete relevance labels, at what sizes and
  in which domains, and which are likely to be in a model's training data?
- Which decision models exist now, open or hosted, what were they trained and
  evaluated on, and how are they meant to be served?
- What does a strong, recognizable search-agent baseline look like today, so
  that the agent is not a strawman?
- Which inference engines and versions support the candidate models, and which
  of their features bear on prefill-heavy and decode-heavy workloads?
- What hardware is actually available on CHTC, and how contended is it?

### 4. Design the comparison itself

Beyond the individual choices, the design must state:

- **Arms and what differs between them.** For each pair compared, the single
  thing that differs and everything held equal. If more than one thing differs,
  the comparison cannot attribute its result: add the intermediate arm or
  narrow the claim.
- **The cost unit and the matching rule.** What is "the same cost": wall time,
  GPU-seconds, tokens, dollars? Matched per query or on average? What is
  included (model load, index build, embedding the corpus, warm-up), and for
  which arm?
- **Development vs evaluation data.** Which data may be used to tune prompts,
  thresholds and agent settings, and which is touched only once.
- **How much effort each arm gets.** A fixed tuning budget per arm, written
  down, so one side is not the product of a week of iteration and the other of
  an afternoon.
- **The analysis plan**, decided now: metrics, the unit of analysis, the test
  or interval, how many queries and repeats, how failures are handled, which
  breakdowns will be reported. Deciding it before seeing results is what stops
  the analysis from being chosen to fit them.
- **Predictions**, with numbers where possible, and the result that would
  falsify each claim.
- **Threats to validity** that remain, stated plainly.

### 5. Check feasibility

Estimate GPU-hours per run and in total, queue time for the hardware required,
and whether it fits the calendar (ask the user for the current deadlines rather
than assuming them). A design that cannot finish is not a design. When something
must be cut, cut breadth (fewer datasets or variants) before cutting what makes
the comparison fair (matched budgets, held-out data, repeats).

### 6. Write it down

Create `docs/design/<YYYY-MM-DD>-<slug>.md` from `assets/design-doc.md`. Fill
every section; write "not decided: <what is needed to decide>" rather than
leaving a gap or inventing a value. Keep the decision table complete: one row
per decision, including the ones that seem obvious.

### 7. Hand over for critique, then revise

Invoke `design-critique` on the document. Do not argue with the critique in
place: revise the design, and record in its change log which finding prompted
each change, or why a finding was not accepted. Repeat until no blocking finding
remains, then ask the user to approve. Record the approval and date in the
document header.

After approval the design is the reference for `experiment-workflow`: every run
names the design section it implements, and a run that needs a decision the
design did not make sends the question back here rather than settling it in a
submit command.

## Changing a design later

Results will suggest changes. That is fine, and it is also how forking paths
enter a study. When a locked decision changes after results have been seen:
record what was seen, what changed and why; rerun whatever the change
invalidates; and report the original plan alongside the revised one. Never edit
the design to match what was run.

## What a good design looks like

- A reader can reconstruct every run from it without opening the code.
- Every number has a reason next to it, or is marked as an assumption with a
  plan to test it.
- For each arm there is a sentence a proponent of that arm would accept as a
  fair description of how it was set up.
- It says what would make the authors wrong.
