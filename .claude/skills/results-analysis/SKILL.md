---
name: results-analysis
description: Analyze, compare and report experiment results in ThinkFast-QueryFaster - validating result files first, computing recall, precision and F1 with paired intervals, comparing arms at matched cost, replaying thresholds and scan depths offline from saved per-document scores, decomposing agent recall into coverage and selection, fitting the cost model, breaking results down by dataset, query type and answer-set size, and turning them into tables, figures and report numbers that stay in step. Use this whenever the user asks what the results say, wants a table or figure, asks "does the scan beat the agent", "compare these two runs", "is this difference significant", "break it down by dataset", "update the report numbers", or needs to know which file backs which claim. It analyzes runs of an approved design; results from earlier experiments in this project are not used.
---

# Results analysis

The analysis plan belongs to the design. `experiment-design` fixes the metrics,
the unit of analysis, the matching rule and the breakdowns before any result
exists, and this skill carries that plan out. Anything computed beyond the plan
is exploratory and is labelled so wherever it appears.

Only runs of an approved design are analyzed. Result files, numbers and
conclusions from earlier experiments in this project (the midterm report and
the work behind it) are considered wrong: do not load them, quote them, compare
against them or use them as a sanity check.

## Save enough to replay

The cheapest experiment is the one that needs no GPU. Have every run save:

- **one row per (arm, configuration, query)** with quality counts, timings,
  token and call counts, and the run's identity (model and pin, engine and
  version, GPU, host, settings, corpus fingerprint);
- **per-document scores per query** for any arm that scores documents, raw and
  unrounded, with the gold set;
- **any ranking** a plan depends on (for example the order in which a scan
  reads documents under a budget), with the corpus fingerprint;
- **the agent's trace**: each search, what it returned, what was kept, each
  reply.

With these, thresholds, reading depths, budgets and cascades can be re-evaluated
offline, and a question can often be answered from disk instead of with a new
job. Before proposing a new run, check whether saved outputs already answer it.

## Before analyzing a file

Run `experiment-workflow`'s `validate_run.py` on it and read raw outputs. An
analysis of a mixed-device, half-finished or garbled file is worse than no
analysis.

## Fairness rules

These are the difference between a finding and an artefact. The design's own
rules govern; these are the minimum any plan should meet.

1. **Matched cost.** Compare arms at the same cost under the design's matching
   rule, per query where the design is per query. Never compare arms that spent
   very different budgets by quality alone. Show the cost-quality curve for
   both, not one chosen point.
2. **Held-out tuning.** Any threshold, depth or setting chosen from data is
   chosen on data other than what it is scored on (leave-one-out over queries
   or corpora, or a separate development set). An in-sample best is an upper
   bound and is labelled as one.
3. **Charge what was used.** If an arm relies on a ranking, an index or a cache,
   its cost is in the comparison or its exclusion is stated with its size.
4. **Paired differences.** When arms ran the same queries, analyze per-query
   differences and give an interval (a paired bootstrap over queries is a
   reasonable default). Two means without an interval is not a comparison.
5. **Respect the unit of analysis.** Average over queries or corpora as the
   design says; do not pool documents across corpora, or one large corpus
   outweighs the rest.
6. **Matching fingerprints** between rows, scores and any ranking replayed with
   them.
7. **One stack for anything timed.** Rates from different engines, versions or
   devices do not mix. A rate measured under one concurrency or workload is not
   applied to another without saying so.
8. **Account for selection.** If many variants were tried, the best one's
   result is optimistic. Report how many were tried and confirm the winner on
   data not used to pick it.
9. **Label estimates.** Extrapolated or modelled numbers are marked as such
   next to the number, every time.

## What to report

For each comparison in the plan, per dataset:

- the quality metrics the design names, at the fixed operating point and at any
  held-out-tuned one;
- cost per query in the design's unit, and quality at matched cost;
- for agents: coverage (relevant documents the searches returned / all
  relevant), selection (relevant kept / relevant seen), documents read, share
  of runs ending at a cap, share of replies malformed or cut;
- the interval on each difference, and how many queries went each way;
- run-to-run variation where repeats exist.

Break results down rather than averaging across unlike things: by dataset, by
query type, by answer-set size, by corpus size. A claim that holds only on
development data, or only in the pooled average, is not yet a result.

Show a recall figure with its precision beside it; recall can be bought by
returning more, and a combined metric can reverse a recall ranking.

## Recipes

**Is run B better than run A?** Join rows on (dataset, corpus, query), check
the fingerprints match, take per-query differences, bootstrap the mean
(resample queries with replacement, a few thousand draws), report the mean and
its 95% interval.

**Quality at a budget, for a scan.** From saved scores and the reading order:
take the documents reachable within the budget at the measured rate, apply the
threshold, score against gold. Sweep the budget for the curve.

**Where does the agent's recall go?** `1 - coverage` is lost to retrieval and
stopping; `coverage x (1 - selection)` is lost to judgment. Report both shares;
they call for different fixes.

**Threshold sensitivity.** Sweep on a log scale as well as a linear one.
Uncalibrated scores can sit many orders of magnitude below 0.5, where a linear
grid sees nothing.

**Fitting the cost model.** Fit rates from token counts and timings on some
configurations, predict others, report the error (`inference-engine`).

## Figures and prose

- Generate every figure and table by script from result files, never by hand,
  so it can be regenerated when a number changes. Load the `dataviz` skill
  before designing a chart.
- Writing report or paper text is the `paper-writing` skill's job; this skill
  supplies the numbers and what they do and do not support.

## Keeping the record straight

- Keep an index (`results/README.md`) with one line per result file: the design
  section and run it came from, the job id, and which table or figure uses it.
- When a number changes, regenerate from the script, update every place that
  quotes it, and note the change and its cause in the lab notebook. Search for
  the old value to find the copies.
- Keep exploratory outputs out of `results/`; that folder is the record
  teammates read.
- A claim is reportable when it traces to an indexed file from an approved
  design, was analyzed as planned, states its budget and operating point, has
  an interval, and someone has read raw outputs from the run.
