# Design: <title>

- **Date:** YYYY-MM-DD
- **Status:** draft | under critique | approved by <name> on YYYY-MM-DD
- **Critiques:** <links to docs/design/critiques/...>
- **Supersedes:** <earlier design, if any>

## 1. Question and claims

The question, in one paragraph.

| # | Claim (falsifiable) | Regime it applies to | Result that would refute it |
|---|---|---|---|
| C1 | | | |

Strongest objection to each claim if the result comes out as hoped, and where
this design answers it:

- C1: <objection> -> <section>

## 2. Arms

| Arm | What it is | Compared with | The one thing that differs | Held equal |
|---|---|---|---|---|
| | | | | |

A proponent's description of each arm (would they call this a fair set-up?):

- <arm>: ...

## 3. Decisions

One row per decision in the inventory, plus any added. No blanks: write
"not decided: needs <research / pilot / user input>".

| ID | Decision | Options considered | Choice | Evidence (measured / cited / pilot / assumed) | Favours | If wrong, affects | Status |
|---|---|---|---|---|---|---|---|
| A1 | | | | | | | open / provisional / locked |

Sources read for these decisions (title, URL, date accessed, what it supports):

1. ...

## 4. Cost accounting and matching rule

- Cost unit:
- What is included and excluded, per arm:
- How arms are matched (per query / on average; at what budgets):

## 5. Data protocol

- Development data (may be used for tuning):
- Evaluation data (touched once):
- Tuning budget per arm:
- Sampling, seeds, fingerprints:

## 6. Analysis plan

- Metrics, headline and secondary:
- Unit of analysis, number of units, repeats:
- Interval or test; handling of multiple comparisons:
- Breakdowns to be reported:
- Handling of failed, evicted or malformed runs:

## 7. Predictions

| Claim | Predicted result | Confidence | What would surprise us |
|---|---|---|---|
| | | | |

## 8. Pilots

Small runs needed to settle open decisions. Not reported as results.

| Pilot | Decision it informs | Size | Outcome -> choice |
|---|---|---|---|
| | | | |

## 9. Run plan and budget

| Run | Design section | Configuration | Est. GPU-hours | Hardware | Depends on |
|---|---|---|---|---|---|
| | | | | | |

Total GPU-hours: . Calendar: . What is cut first if time runs short:

## 10. Threats to validity that remain

- Construct:
- Internal (confounds):
- External (generality):
- Statistical:

## 11. Change log

| Date | Change | Prompted by (critique finding / result / user) | Runs invalidated |
|---|---|---|---|
| | | | |
