# Pixi in this project

Facts below were read from the pixi documentation and release page on
2026-11-14 (pixi v0.84.2, released 2026-11-10). Pixi changes quickly; check
https://pixi.prefix.dev/latest/ when something here does not match.

The template requires pixi 0.84 or later (`requires-pixi`), because the CUDA
platform syntax below does not parse in older releases. Update with
`pixi self-update`.

## Manifest

The workspace lives in `pyproject.toml` under `[tool.pixi.workspace]`
(`[project]` in `pixi.toml` is the deprecated name). `assets/pyproject.toml`
is the starting point.

- `[tool.pixi.dependencies]`: conda-forge packages.
- `[tool.pixi.pypi-dependencies]`: PyPI packages. The project itself is
  installed editable here: `findall = { path = ".", editable = true }`.
- `[tool.pixi.feature.<name>.*]`: dependencies and platforms for one purpose.
- `[tool.pixi.environments]`: named sets of features, each with its own entry
  in the lockfile.
- `[tool.pixi.tasks]`: the commands everyone runs.

## Two environments

| Environment | Features | For |
|---|---|---|
| `default` | analysis, dev | data building, analysis, figures, unit tests |
| `gpu` | gpu | vLLM, the judge, the agent, embeddings; cluster jobs only |

The CUDA platform is declared once in the workspace and referenced by name in
the feature (a table inside a feature's `platforms` does not parse in 0.84.2):

```toml
[tool.pixi.workspace]
platforms = ["osx-arm64", "linux-64", { name = "linux-64-cuda", platform = "linux-64", cuda = "12" }]

[tool.pixi.feature.gpu]
platforms = ["linux-64-cuda"]
```

## Keep conda packages out of the gpu environment

Pixi solves conda dependencies first and pins them for the PyPI solve. Any
conda package in the top-level `[tool.pixi.dependencies]` lands in every
environment, including `gpu`, and can clash with what vLLM requires. Tested:
conda `numpy` 2.5.4 made `vllm==0.33.0` unsolvable (its `numba` needs
numpy < 2.5). So the top-level table holds only `python`; analysis packages go
in the `analysis` feature; the `gpu` feature takes vLLM and everything it
pulls (torch, transformers, numpy) from PyPI. Never add conda `pytorch` or
`numpy` to anything the `gpu` environment includes.

## Locking

`pixi lock` on the Mac resolves both environments, including the Linux CUDA
wheels for `gpu` (checked with pixi 0.84.2: vLLM 0.33.0 with torch 2.14.0). If
a future solve fails on macOS, lock in the official Linux image instead:
`docker run --rm -v "$PWD":/w -w /w ghcr.io/prefix-dev/pixi:0.84.2 pixi lock`.

Never hand-edit `pixi.lock`. A change to `pyproject.toml` and the matching
`pixi.lock` go in the same commit.

## Getting the environment onto CHTC

The job installs the locked environment itself, inside the
`ghcr.io/prefix-dev/pixi` container, so nothing is built on the access point
and nothing is resolved in the job:

1. Transfer `pyproject.toml`, `pixi.lock` and `src` with the job.
2. In the job script, after the GPU header: `pixi install --frozen -e gpu`,
   then `eval "$(pixi shell-hook --frozen -e gpu)"`.
3. Set `PIXI_CACHE_DIR` to job scratch; the container's home is not writable.

What this needs, all checked on 2026-11-15:

- Every PyPI package in the gpu environment must lock to a wheel, never a
  source archive. The CUDA platform declares `glibc = "2.35"` because pixi's
  default (2.28) made `llguidance` lock as source. After any `pixi lock`, look
  for `.tar.gz` entries under the gpu environment.
- The image is Ubuntu 24.04 (glibc 2.39), has no entrypoint, and has `bash`
  and `awk` but no `curl` and no `git`: use Python for HTTP in job scripts.
- The locked torch wheels are CUDA 13 builds, so the submit file must require
  `CUDADriverVersion >= 13.0`.
- vLLM needs a C compiler at startup (Triton builds a driver module) and the
  image has none: the gpu feature carries conda-forge `gcc` and `gxx`. These
  are the only conda packages besides `python` allowed there.
- vLLM's precompiled FlashInfer kernels are separate packages:
  `flashinfer-cubin` and `flashinfer-jit-cache`, pinned to the version of
  `flashinfer-python` that vLLM requires, from FlashInfer's own index. Without
  them vLLM logs "FlashInfer kernels are disabled" and timings change.
- Verify a changed lockfile first on the laptop:
  `docker run --platform linux/amd64 ghcr.io/prefix-dev/pixi:<version>` with
  the project mounted, then `pixi install --frozen -e gpu` and the unit tests.

## Everyday commands

| Want | Command |
|---|---|
| Add a conda-forge package | `pixi add <pkg>` |
| Add a PyPI package to the gpu feature | `pixi add --pypi --feature gpu <pkg>==<version>` |
| Install exactly the lockfile | `pixi install --frozen` |
| Fail if the lockfile is stale | `pixi install --locked` |
| Run a task | `pixi run test`, `pixi run -e gpu run configs/<run>.toml` |
| Check detected CUDA | `pixi info` (look for `__cuda`) |
