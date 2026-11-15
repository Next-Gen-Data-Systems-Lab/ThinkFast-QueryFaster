# Lab notebook

One entry per run, newest first. Fill in everything above "After the run"
before submitting. Index of result files: `results/README.md`.

---

## 2026-11-15 - First contact with the cluster (runs `check_index`, `check_rank`, `check_judge`, `check_s3_off`, `check_s3_on`)

**Design.** `docs/design/2026-11-14-scan-vs-agent-find-all.md`, section 8 (approved 2026-11-14). Pilot: yes. This is the smallest real configuration, run before P3, P4 and E1; none of its numbers are results.

**Question.** Does the job run end to end on an H200: environment install, both servers with the design's flags, the decision endpoint, embeddings, and the agent's tool loop in both thinking modes?

**Baseline.** None; first GPU run.

**The one change.** Not applicable.

**Held fixed.** GPU `H200$`, CUDA driver >= 13.0; image `ghcr.io/prefix-dev/pixi:0.84.2`; vLLM 0.33.0 from `pixi.lock`; judge and agent `Qwen/Qwen3.5-9B` at c2022362; embedder `Qwen/Qwen3-Embedding-8B` at 1d8ad4ca; dataset `data/crumb_1k` (the first 1,000 base documents of the 100K build plus all gold, 2,120 documents); text cap 1,024 tokens (provisional, P2 decides); development queries only; code commit `15068ec`.

**Prediction.** Environment install under 10 minutes; both servers healthy within 15. Judge: 47 queries x (100 base + gold), about 5,000 pairs; label mass above 0.9 on most pairs; mean yes-probability clearly higher on gold than on base documents. Agent: 4 development queries at N = 100, one seed; every run ends by a rule of F10 and calls `finish`; under 10% of steps malformed; reasoning present with thinking on; cached prompt tokens above zero after the first step.

**Decision rule.** If all five runs complete and the outputs read sensibly by eye: write the P3, P4 and E1 runs. If a server flag, request shape or tool-call format fails: fix locally, rerun this check. If label mass is low or tool calls are mostly malformed: back to the design (E2s, F2).

**Command.**

```bash
condor_submit RUNS=check_index,check_rank,check_judge,check_s3_off,check_s3_on jobs/gpu_job.sub
```

**Preflight.** [x] unit tests  [x] lint_submit (one warning, checked: the image has no entrypoint)  [x] run name unused  [x] queue checked before upload (empty)  [ ] pilot read by eye (this run is the pilot)

Checked on the laptop before upload: client request and response shapes, server flags and parser names against the vLLM 0.33.0 source; the agent's messages rendered through the model's own chat template; the locked environment installed in the job's container image.

### After the run

**Job.** id `20909.0`, submitted 2026-11-15 13:04 from `learn.chtc.wisc.edu`; started 13:11 on `dbrundage-chtcgpu5000` (H200, driver 590.48.01, CUDA 13.1); ran 1 min 46 s; exit 1.

**Result (attempt 1, failed in setup; no model call was made).**

- Worked: the locked environment installed on the node in about a minute; torch 2.14.0+cu130 saw the H200; the 13 unit tests passed; every server flag was accepted; both models downloaded in about 30 s each and loaded (16.7 GiB and 14.1 GiB).
- Failed: both servers stopped at their first profiling pass with `Failed to find C compiler`. Triton compiles a small driver module at startup and the container image has no compiler.
- Also seen: `FlashInfer kernels are disabled` because the precompiled kernel packages were not installed. vLLM would have run without its intended kernels, which changes timings.
- Recorded for P4: with prefix caching on, vLLM set this model's cache block to 576 tokens ("attention block size 576 to match the mamba page size").
- Script fault: `tail -50` with several files is rejected by the image's `tail`; now `tail -n 50`.

**Fix.** `gcc` and `gxx` (conda-forge) and the pinned `flashinfer-cubin` and `flashinfer-jit-cache` 0.7.2.post1 wheels added to the locked gpu environment. Neither fault could be seen on the laptop: vLLM does not start without a GPU.

**Attempt 2 (failed in setup; no model call was made).** Same command and configs at code commit `780dd39` (the fix above, nothing else changed). Job id `20918.0`, submitted 2026-11-15 15:53; started 16:32 on `gpu5001` (H200, driver 590.48.01) after 39 minutes idle; ran 2 min 32 s; exit 1.

- Worked: the 20 GB environment installed in under a minute; the compiler fault is gone; the language-model server selected the FlashInfer kernels and finished graph compilation (17.7 s).
- Failed: the embedding server stopped with `Available KV cache memory: -17.73 GiB`. vLLM measures its memory use as the change in device-wide free memory during startup; the two servers started together, so the embedder's profile included the other server's 16.7 GiB of weights.
- From the same number: the embedder's own use outside the cache is at most 17.6 GiB, against 16.8 GiB at the design's 0.12 share. So 0.12 cannot be guaranteed to leave any cache even when the server starts alone.
- Not reached: the language-model server was still in its first profiling pass, more than 12 s in, when the job ended. FlashInfer builds a kernel for this model at first use; whether that completes is not yet known.

**Fix 2.** The language-model server starts first and the embedder only after it is healthy. Embedder share 0.15 (21.1 GiB, leaving at least 3.5 GiB of cache) with `--max-model-len 8192`, which needs 1.1 GiB for one full-length input (the model's default 40,960-token limit would need 5.6 GiB). The limit changes no embedding: under the embedder's tokenizer the longest capped document is 1,076 tokens at the 1,024 cap and 4,610 at a 4,096 cap. Design H6 (open) updated.

---

## 2026-11-14 - P1 data build, CRUMB part (run `build_crumb`)

**Design.** `docs/design/2026-11-14-scan-vs-agent-find-all.md`, section 8, pilot P1 (approved 2026-11-14). Pilot: yes

**Question.** Does the CRUMB SetOps data build as the design describes (C5d, D2, B1), and what are the answer-set and document-length distributions?

**Baseline.** None; first run.

**The one change.** Not applicable.

**Held fixed.** Laptop, no GPU; dataset `jfkback/crumb` at revision `fba1e85a7e7204ac161ce1781f7b6709d9782733`; tokenizer `Qwen/Qwen3.5-9B`; master seed 839; code uncommitted.

**Prediction.** 47 development and 100 evaluation queries (50 per half); exactly 100,000 base documents; mean R about 8.2; mean document about 650 tokens after capping.

**Decision rule.** If counts match: proceed to E1 and P4. If the build cannot honour C5d or B1: return to the design.

**Command.**

```bash
pixi run run configs/build_crumb.toml
```

**Preflight.** [x] smoke test  [ ] lint_submit (no job)  [x] run name unused  [ ] queue checked (no job)  [ ] pilot read by eye (no prompts)

### After the run

**Job.** Laptop, about 4 minutes including the 1.9 GB corpus download.

**Validation.** Counts checked by script: 101,120 documents, all ids distinct; 100,000 base documents with distinct ranks; 1,120 gold-only documents; every gold id of every sampled query present; a query's corpus at size N holds exactly N base documents plus its gold. Corpus fingerprint `e8a3b82f57dcde91`.

**Result.**

| Quantity | Development | Evaluation |
|---|---:|---:|
| Queries | 47 | 100 (A 50, B 50) |
| R mean / median / min / max | 6.45 / 5 / 1 / 15 | 8.31 / 7 / 1 / 20 |
| Share with R <= 2 | 0.32 | 0.20 |
| Grade-2-only mean R; queries with no grade-2 gold | 4.13; 4 | 5.92; 7 |

Evaluation sample: 52 books, 48 films; R buckets 20 / 37 / 43; all seven templates present (6 to 24 queries each).

Document tokens (Qwen3.5 tokenizer, first build): mean 660 and median 352 at a 4,096 cap; 37% exceed 512, 19% exceed 1,024, 7% exceed 2,048. Mean tokens after capping: 334 at 512, 470 at 1,024, 588 at 2,048. Gold documents are longer: mean 1,277 tokens, 43% exceed 1,024. Query text: mean 10.6 tokens, maximum 24.

**Reading.**

- The build matches the design. One fault found and fixed first: the released corpus repeats 78 document ids (identical text), which had put 33 extra rows in the base; the builder now keeps each id once.
- Mean capped document length at 1,024 tokens is 470, not the 650 used for planning, so scans should cost about a quarter less than section 9 assumes. To be confirmed by E1.
- Gold documents are about twice as long as the average document, and 43% of them lose text at a 1,024 cap. That makes the text-cap pilot (P2) more consequential than expected, for cost and for recall.
- Seven evaluation queries have no grade-2 gold, so the "grade-2 only" second line of B1 will cover 93 queries.

**Not done in this run.** The meaning of the relevance grades was not found in the files; overlap with the re-rated QUEST-LOFT questions was not checked; the SYNERGY+ half of P1 (a should-run collection) was not built.

**Decision.** Proceed to E1 and P4 once the cluster session is open.

**Recorded.** [ ] `results/README.md` line (no result file)  [x] numbers quoted here only  [x] new pitfall noted (duplicate ids, in this entry)  [ ] design question raised (none)
