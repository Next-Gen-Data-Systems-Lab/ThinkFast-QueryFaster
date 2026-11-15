---
name: experiment-workflow
description: The structured protocol for planning, running, validating and recording an individual run in the ThinkFast-QueryFaster research project (decision-model scans vs agentic search), once a design has been approved through the experiment-design and design-critique skills. Use this at the start of ANY run, rerun, pilot, ablation, sweep or configuration change, and whenever results come back and need to be checked before they are believed - including "let's try X", "run the agent with Y", "does Z change recall", "validate these runs", "is this result real", "why is recall so low", "log this experiment", or "what should we run next". Use it before the chtc-gpu-jobs skill, not instead of it.
---

# Experiment workflow

A comparison is only worth something if each number can be traced to one
configuration and one cause. Two failures destroy that more often than any
other: changing several things at once, so that a result cannot be attributed;
and trusting a score without reading what the model actually produced, so that
a silent fault passes for a finding. The protocol below exists to prevent both.
Follow the order.

## 0. Is there an approved design?

A run implements a decision that an approved design already made: which model,
which data, which settings, compared with what. If no design in `docs/design/`
covers the run, stop and use `experiment-design` (then `design-critique`)
first. The only runs allowed without approval are pilots that the design itself
lists, and their numbers are never reported as results.

Earlier experiments in this project (the midterm report's, and the code and
results behind them) are considered wrong. Do not reuse their configurations,
do not use their result files as baselines, and do not check new numbers
against theirs.

Related skills: `experiment-design`, `design-critique`,
`datasets-and-ground-truth`, `models-and-arms`, `inference-engine`,
`chtc-gpu-jobs`, `results-analysis`.

## 1. Plan: write the entry before the run

Add an entry to `docs/lab-notebook.md` (create it from
`assets/experiment-entry.md` if it does not exist). Fill in everything above
the "After the run" line *before* submitting. If the expected outcome cannot be
written down, the run is not ready: no result would change what happens next.

The entry names:

- **Design** - the document and section this run implements.
- **Question** - one sentence that a number can answer.
- **Baseline** - the run this one is compared against, as the design defines
  it. If the baseline has not been run under this design, run it first.
- **The one thing that changes** relative to the baseline. One knob per run. A
  combined configuration is allowed only when each component has been run
  alone, so the combination can be decomposed.
- **Prediction** - what is expected, and what would be surprising.
- **Decision rule** - what happens next for each outcome.
- **Exact command**, with every option, and a unique run name.

## 2. Hold the confounds fixed

A run that differs from its baseline in any of these, besides the knob under
test, does not answer its question.

| Confound | Rule |
|---|---|
| GPU | Same device model as the baseline. Timings across devices are not comparable. |
| Engine and software stack | Same engine, version and image for everything compared. |
| Model | Same model and pinned revision, unless the model is the knob. |
| Corpus | Same fingerprint (hash of document ids, query ids and gold sets). |
| Text seen | What each arm reads of a document, as the design sets it. |
| Operating point | Thresholds fixed in advance or tuned on held-out data only. |
| Budget | Arms compared at matched cost under the design's matching rule. |
| Concurrency | One query at a time measures latency; many in flight measures cost. Do not mix. |
| Code | Same commit, recorded with the run. |

## 3. Preflight

1. Run the unit tests (`pixi run test`). Nothing is mocked in this project:
   no mock model, no toy corpus.
2. If new code, a prompt, a parser or the agent loop changed, run the smallest
   real configuration first (a few queries on the smallest corpus, real engine)
   and read its output by eye before the full run. A pilot costs minutes; a
   wrong full run costs a day.
3. Lint the submit file and check the run name is unused (`chtc-gpu-jobs`).

## 4. Run

Hand off to `chtc-gpu-jobs`. Put the job id in the notebook entry the moment it
is printed.

## 5. Validate before believing anything

Scores come last. First establish that the run did what the entry says.

```bash
python .claude/skills/experiment-workflow/scripts/validate_run.py \
    results/<file>.jsonl --expect-queries <n> --expect-gpu '<device regex>' --show-bad 3
```

The validator reads one JSON row per (arm, configuration, query) and reports
row and query counts per group, duplicates, whether device, model, engine and
fingerprint are uniform, and for agents why runs stopped, how many replies were
unusable or cut, how many prompts were truncated, and coverage against
selection. It exits non-zero on anything that makes the file unsafe to use.
The row fields it looks for are listed at the top of the script; missing ones
are skipped. Have new code write those fields, or adapt the script to the
format the implementation uses.

Then do the part a script cannot:

- **Read the model's output.** Open the job log and read several complete
  agent turns and several scan decisions: the prompt, the reply, what was kept.
  Garbled text, replies cut mid-string, a stop on the first turn, or the same
  search repeated are all invisible in a recall number.
- **Check it against the prediction.** A result far from the prediction is a
  bug until shown otherwise. So is one that matches too well.
- **Check the baseline reproduces.** If the run includes its baseline arm, that
  arm should match the earlier baseline run within noise. If it moved,
  something other than the knob changed.
- **Look for a silent cap.** Did agents stop on their own or at a step limit?
  Was the context window hit? Were replies cut at the token limit? Did the job
  finish, or was it evicted with a partial file?

Only now compute the comparison, with `results-analysis`.

## 6. Diagnose low agent recall by decomposition

Agent recall is the product of two things that need different fixes:

- **Coverage** = relevant documents the searches returned / all relevant.
  Limited by the retriever, results per search, steps and the stop rule.
- **Selection** = relevant documents kept / relevant documents seen. Limited by
  the model's judgment and by how much of each document it is shown.

Record which relevant documents each search returned separately from which the
agent kept, so both can be computed. Report both; do not propose a retrieval
fix for a selection problem. To find which setting matters, change one at a
time from the design's baseline agent.

## 7. Record

Finish the notebook entry (result, validation notes, decision), then:

- Add a line to `results/README.md` for the new file: design section, job id,
  and which table or figure uses it.
- Add a new failure mode to
  `.claude/skills/chtc-gpu-jobs/references/pitfalls.md`.
- If the run exposed a decision the design did not make, or contradicts one it
  did, take it back to `experiment-design`; do not settle it in the next
  submit command.
- A superseded run is not deleted quietly: note what replaced it and why.

Negative results are results. Record a null outcome with the same care as a
win, or it will be rerun.

## What makes a claim reportable

- It traces to an approved design and was analyzed the way that design said.
- It comes from an indexed results file with a job id and a code commit.
- It holds per dataset and per query type, not only in a pooled average.
- It states its budget and operating point.
- It has an interval or a per-query spread, and where possible repeats.
- Someone has read raw outputs from the run.
