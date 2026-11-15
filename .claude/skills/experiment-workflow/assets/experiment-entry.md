# Lab notebook

One entry per run, newest first. Fill in everything above "After the run"
before submitting. Index of result files: `results/README.md`.

---

## YYYY-MM-DD - <short name> (run `<name>`)

**Design.** `docs/design/<file>.md`, section <n> (approved <date>). Pilot: yes / no

**Question.** <one sentence a number can answer>

**Baseline.** `results/<file>.jsonl` - <what it is, its headline number>

**The one change.** <knob>: <baseline value> -> <new value>

**Held fixed.** GPU `<device regex>`; engine and image `<...>`; model and pin
`<...>`; dataset `<...>` at N = `<...>` (fingerprint `<...>`); text per document
`<...>`; operating point `<...>`; code commit `<...>`; other settings `<...>`.

**Prediction.** <expected value or direction, and what would be surprising>

**Decision rule.** If <outcome A>: <next step>. If <outcome B>: <next step>.

**Command.**

```bash
<exact submit command>
```

**Preflight.** [ ] unit tests  [ ] lint_submit  [ ] run name unused  [ ] queue checked before upload  [ ] pilot read by eye (if prompts/parser changed)

### After the run

**Job.** id `<id>`, host `<...>`, submitted `<time>`, ran `<duration>`, exit `<code>`

**Validation.** `validate_run.py`: <pass / what it flagged>. Raw outputs read:
<how many, what they looked like>. Baseline arm reproduced: <yes/no, numbers>.

**Result.**

| | <metric> | <metric> | <cost> | Notes |
|---|---:|---:|---:|---|
| baseline | | | | |
| this run | | | | |

Agents: coverage `<seen / relevant>`, selection `<kept / seen>`, runs ending at a
cap `<n / total>`, replies malformed or cut `<share>`.

**Reading.** <what it means; matches the prediction or not, and why>

**Decision.** <what happens next>

**Recorded.** [ ] `results/README.md` line  [ ] numbers updated wherever quoted  [ ] new pitfall noted  [ ] design question raised (if any)
