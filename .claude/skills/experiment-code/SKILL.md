---
name: experiment-code
description: How to write, structure and review the Python code that implements ThinkFast-QueryFaster experiments - the scan, cascade and agent arms, the decision cache, retrieval, cost accounting, result rows, analysis scripts and job entry points - and how to manage every dependency with pixi. Use this whenever writing, editing, refactoring or reviewing any code in this repository, adding a module, dependency, script, test or CLI entry point, setting up or changing pixi.toml / pyproject.toml / pixi.lock, or when the user says "implement", "code this up", "write the runner", "add a package", "clean this up", even if they do not mention style or pixi.
---

# Experiment code

The code exists to run an approved design and nothing else. It is read far more
often than it is written: by teammates, by reviewers checking a number, and by
whoever reruns it in three months. Optimise for that reader. Clean, short,
obvious code beats clever or general code every time.

Before writing any experiment code there must be an approved design in
`docs/design/` (see `experiment-design`). Code implements decisions the design
made; a value the design did not fix is a question for the design, not a
constant to invent here.

## Rules

1. **No dead code.** No commented-out code, unused functions, unused
   parameters, unused config fields, "just in case" branches, or old versions
   kept beside new ones. Git keeps history; delete.
2. **Comments only when the code cannot say it.** No docstrings that restate
   the signature, no section banners, no narration. A comment is allowed only
   for a non-obvious *why* (a workaround for a named engine bug, a unit that
   is not visible in the name), and then it is one short line. If a comment
   explains *what*, rename or restructure instead.
3. **Names carry the meaning.** Full words, units in names where a unit
   matters (`wall_s`, `n_tokens`, `gpu_seconds`), the design's own terms
   (`s_doc`, `k_eq`, `self_stop_step`) so code and design read alike.
4. **Small, flat, explicit.** Short functions doing one thing. Early returns
   over nesting. Plain functions and frozen dataclasses; a class only when it
   holds state that changes. No inheritance hierarchies, no plugin registries,
   no factories, no metaclasses, no decorators that hide control flow.
5. **No speculative generality.** Write for the arms and settings the design
   has, not for ones it might have. A second caller is the reason to extract
   a helper; a third is the reason to generalise it.
6. **Fail loudly.** No bare or broad `except`, no silent fallbacks, no default
   that hides a missing value. Catch only the specific error you can handle,
   at the boundary where you can handle it (an HTTP retry, a malformed agent
   reply that the design says to count). Every such event is counted in the
   result row, never swallowed.
7. **One source of truth.** A setting lives in one config file and reaches the
   code as one typed object. No magic numbers in function bodies, no
   duplicated constants, no environment-variable side channels for settings.
8. **Determinism is explicit.** Seeds are arguments, recorded in the row. No
   global random state, no reliance on dict or set order for anything saved.
9. **Same path for every arm.** One data loader, one document renderer, one
   result-row writer, one timing helper. Arms differ only where the design
   says they differ.
10. **Type hints on every function signature.** Use them for readability, not
    for elaborate generics; `list[str]`, `dict[str, float]`, dataclasses.

## Layout

```
pyproject.toml          package metadata, pixi workspace, ruff and pytest config
pixi.lock               committed
configs/                one TOML per run configuration, named after the run
src/findall/
  data.py               loading, rendering capped text, nested bases, fingerprints
  retrieval.py          BM25, dense index, fusion
  judge.py              decision calls and the decision cache
  agent.py              the agent loop, tools, compaction
  costs.py              timing, attribution, bounds
  rows.py               the result-row dataclass and JSONL writer
  analysis.py           metrics, estimators, tests
  run.py                entry point: python -m findall.run configs/<run>.toml
tests/                  pytest: unit tests of pure functions, literal inputs
scripts/                figure and table generators only
```

Add a module when a file stops being readable in one sitting, not before. No
`utils.py` or `helpers.py`: a function lives with the thing it serves.

## Configs and entry points

- One entry point. A run is `pixi run -e gpu run configs/<run>.toml`. The TOML
  holds every value the run uses, so the config file is the record of what ran.
- Parse it with `tomllib` into a frozen dataclass. Unknown or missing keys are
  errors.
- Use `argparse` only for the config path. No other flags.

## Result rows

- One JSONL row per (arm, configuration, query, seed), written through
  `rows.py` and flushed as it is produced so an evicted job resumes from the
  rows already on disk.
- Field names follow `.claude/skills/experiment-workflow/scripts/validate_run.py`
  so the validator reads them without changes.
- Every row carries its identity: config name, code commit, model and
  revision, engine version, GPU, host, corpus fingerprint, seed.
- Per-document scores and agent traces go to their own files keyed by run and
  query, never into the summary row.

## Tests

- Nothing is mocked: no mock engine, no fake model, no toy or synthetic
  corpus, no stubbed client, no flag that swaps a real component for a stand-in.
- Code that needs the engine is checked on the real engine with real data:
  the design's smallest configuration (a few development queries on the
  smallest corpus), read by eye before anything larger runs.
- Unit tests for anything a number in the report depends on: recall, F1, the
  tail estimator, `k_eq`, cost attribution, compaction bounds.
- Tests are short and literal: build the input inline, assert the exact
  output. No fixtures that hide what is tested.

## Dependencies: pixi only

Every dependency, Python and system, is declared in `pyproject.toml` under
`[tool.pixi]` and locked in `pixi.lock`. No `pip install`, no `conda install`,
no `requirements.txt`, no virtualenvs. See `references/pixi.md` for the
manifest, environments, the CUDA pitfall on macOS, and how jobs on CHTC get the
environment. Start from `assets/pyproject.toml`.

- Add with `pixi add <pkg>` (conda-forge) or `pixi add --pypi <pkg>`; commit
  the lockfile in the same change.
- Prefer conda-forge for the `default` environment. The `gpu` environment
  takes vLLM and everything it pulls from PyPI, and no conda package other
  than `python` and the compilers may reach it (reference file explains why).
- Pin exactly what affects a measured number (`vllm`, `torch`, `transformers`):
  `==`. Everything else gets a lower bound only.
- Run everything through pixi tasks so teammates type the same commands:
  `pixi run test`, `pixi run lint`, `pixi run -e gpu run <config>`.

## Before calling code done

Run, in this order, and fix what they report:

```
pixi run fmt        # ruff format
pixi run lint       # ruff check, including unused code and commented-out code
pixi run deadcode   # vulture
pixi run test       # unit tests
```

Then read the diff once as a reviewer would:

- Is there any line a reader would ask "why is this here?" about? Delete it or
  make the reason obvious.
- Is any comment restating the code? Delete it.
- Is anything handled "just in case"? Delete it.
- Could a function be shorter by being plainer, not cleverer?
- Does any value in the code belong in the config or the design?

`/simplify` is a good final pass on a large change.
