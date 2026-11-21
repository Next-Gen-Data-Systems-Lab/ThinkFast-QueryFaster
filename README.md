# ThinkFast-QueryFaster

Measures what an LLM agent costs, in GPU time, to give a yes or no for every article in a collection, compared with a decision model doing the same job.

Design: [docs/design/2026-11-20-research-plan.md](docs/design/2026-11-20-research-plan.md)

## Setup

```bash
pixi install          # laptop environment
pixi install -e gpu   # GPU environment (Linux, CUDA)
```
