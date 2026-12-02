# ThinkFast-QueryFaster

CS 839 project: for a query that asks for *all* matching documents, when is it
better to classify every document in parallel than to let an LLM agent search?

- **Dates:** midterm presentation (8 minutes) on Nov 10, 2026. Final
  presentation Dec 8, 2026: 12 minutes plus 3 minutes of questions. Final report
  due Dec 9, 2026.
- **Source of truth:** the plan (`Plan - Open-Source Jev Alternative vs. Agentic
  Search.md`) over the older proposal. Update rate is future work.

Keep this file and `README.md` updated with progress as work happens.

## Decisions

- Main dataset: 20 Newsgroups, because every document is labelled and so each
  answer set is complete. Second dataset: NFCorpus, 50 queries.
- Main model: Qwen2.5-7B-Instruct for both classifier and agent, so the
  comparison isolates architecture. Second model: Qwen2.5-1.5B.
- Kev-9B runs as a second scan arm alongside Qwen, not instead of it. Done on
  all datasets: it fixes most of the scan's recall and threshold problems, so the
  report treats low recall as a zero-shot Qwen limit. JEV-9B only if it adds
  something. Laya is skipped.
- Aim for a 4-page short paper (decided Nov 7). Main benchmark: SYNERGY (26
  systematic reviews, one corpus and one query each, never pooled). arXiv
  metadata for scale. 20 Newsgroups stays as the development set. RCV1 needs a
  signed NIST agreement, so it is not planned.
- Contribution before Dec 7: the exchange rate (one agent step buys N
  classification decisions) and adaptive k. Query rewriting is future work. The
  LOTUS-style cascade was replayed offline on Nov 9 (`src.cascade`, report
  `tab:cascade`): about 3x cheaper than a full scan at almost no F1 loss, but it
  only ties fixed k at equal cost, like the adaptive-k rules.
- Position adaptive k as cost-based access-path selection, and check the ranked
  list truncation literature first. Done: the test came back negative, so report
  it as a negative result with the oracle bound. The strongest finding is the
  scan in embedding order beating the agent at equal time, one query at a time.
  Batched agents only tie it, at the agent's low recall. On arXiv up to 1M the
  agent reads about 200 papers whatever N is, so the scan's lead in papers found
  grows with N (done Nov 7; report Table `tab:scale`).
- Ayesha's agent variants (rerun Nov 9 after the bug fixes, report `sec:freer`):
  persistence and choosing k help most, full text helps on SYNERGY. The strongest
  (choose k + persistent + full text, `agentkdryfull`) beats the zero-shot Qwen scan
  at t = 0.5 (0.40 vs 0.31 on 20NG, 0.45 vs 0.32 on SYNERGY) but reads most of the
  collection at about 20 docs/s, 250-350 s per query, several times a full scan.
  A tuned threshold wins on 20NG and ties on SYNERGY; Kev wins both. The agent
  keeps about a third of the relevant documents it sees, like the Qwen scan at
  t = 0.5. The list-wise scan ("no tools") is no faster than pointwise and loses
  precision. `agents_compare` and `synergy_compare` now report the held-out
  threshold at equal time.

- CRUMB agent-cost study (decided Nov 28; Ayesha's plan on the `aysha` branch,
  `docs/design/2026-11-20-research-plan.md`, cut down): where an agent's GPU time
  goes when it decides every article, against decision models. One 10,000-article
  collection (`python -m src.crumb_build`: the 1,120 articles matching 147 queries
  plus random ones, cut at 7,500 Qwen3.5 tokens, under Kev's trained 7,552).
  20 results and 10 settings queries; thinking on for 5. Qwen3.5-9B on vLLM 0.32
  (the plan said 0.33; 0.32 is the image that works), 256 sequences at once.
  Systems: Qwen3.5 scan, agent with the article inline, agent with bash, agent
  with bash and thinking, Kev, JEV. `src.crumb_compare` checks the time formula
  (coefficients from calibration runs, not fitted on the agent) against measured
  time; the plan's bar is a median error of 25% or less. Runs must end by about
  Dec 5 to leave time for the talk. The current report stays the body; this
  becomes one section. All runs done Nov 28 (jobs 12683703-04, 12685881-83;
  `results/crumb_compare.json`): the formula passes for every agent (7.5-11%).
  Prompt-cache hits are near zero: a reusable prefix shorter than one 528-token
  block (hybrid "align" mode) can't hit, and the thinking agent's second call
  (the JSON answer after `</think>`) re-reads its whole prompt because lockstep
  rounds over 10,000 conversations evict the cache. That repeat read is about
  274 of its 836 s per query, of which whole 528-token blocks (about half) can be
  saved. Rerun as TAG `crumbthink2` with `--think-group 512` (now the default):
  each group of 512 conversations makes its reasoning call and then its answer
  call. `crumb_compare` reports it as `agent_tool_think_crumbthink2`, plus each
  agent's `cached_share`.

## Running on CHTC

`ssh chtc` needs an interactive login. Claude reuses that connection, so it has to be open.

```bash
bash chtc/upload.sh                 # copies to ~/ThinkFast-QueryFaster on ap2001
ssh chtc
cd ThinkFast-QueryFaster
condor_submit BATCHES=32 TAG=name GPU='H200$' LENGTH=short chtc/scan_vs_agent.sub
```

Submit-time options: `DATASET MODEL SIZES BATCHES K TAG ARMS MAX_QUERIES
AGENT_STEPS AGENT_CONCURRENCY AGENT_REPLICAS AGENT_TOOLS AGENT_STOP AGENT_SNIPPET AGENT_KMAX LISTWISE_GROUP PREFIX_CACHE CUDA_GRAPH MAX_CHARS GPU AVOID LENGTH
MEMORY DISK`. `AVOID` is a regular expression on machine names to keep a job off. Qwen2.5-32B needs `DISK=200GB MEMORY=96GB`. The default `GPU` is
`A100|H200`, so pass `GPU='H200$'` for timings comparable with other runs.

## Things that have broken before

- **Comments:** `condor_submit` keeps a trailing `#` comment as part of the
  value. Comments go on their own lines.
- **`transfer_input_files`:** `src/` copies only the contents. Use `src`.
- **vLLM image:** its entrypoint is the API server, so
  `docker_override_entrypoint = true` is required.
- **`CUDA_VISIBLE_DEVICES`:** HTCondor sets a UUID and vLLM 0.6.3 needs an
  integer. `run_scan_vs_agent.sh` converts it.
- **Uploading:** HTCondor reads `src/` when a job starts, not when it is
  submitted. Uploading over a queued job changes what it runs.
- **`TAG`:** parallel jobs need different tags or their results overwrite.
- **GPUs:** `H200$` leaves out the H200 NVL. Blackwell GPUs are too new for vLLM
  0.6.3, and `scan_vs_agent.sub` keeps to compute capability 8.0-9.0.
- **SSH watchers:** a dropped connection also empties `condor_q` output. Check the
  ssh exit code, or a dead connection looks like finished jobs.
- **Sliding window:** vLLM refuses prefix caching for models that declare one, such
  as Phi-3.5. `classify.py` passes `disable_sliding_window=True`.
- **`getpwuid(): uid not found`:** the container has no user for HTCondor's uid,
  which kills torch inductor. `run_kev_scan.sh` sets `USER`, `LOGNAME` and the
  inductor and Triton cache dirs.
- **SYNERGY data:** build it locally with `python -m src.synergy_build` (needs
  network), then `chtc/upload.sh` copies `data/`. Datasets accept comma lists and
  `synergy` for all 26; a size above the pool size means the whole pool.
- **arXiv at 1M:** a full LLM scan is about 117 minutes per query, so jobs
  classify each query's top 20K by embedding (`ARMS=hybrid K=20000`) and replay
  equal-time plans from those scores (`python -m src.scale_compare`). `upload.sh`
  leaves `data/arxiv` out.
- **vLLM crash on list-wise SYNERGY:** with prefix caching on, vLLM 0.6.3 hit a CUDA
  illegal memory access on review 8 (Jeyaraman_2020) three times, and with
  `PREFIX_CACHE=off` on review 9. All four ran on host gpu5000 (aliases
  dbrundage-/zliu-chtcgpu5000). Run one review per job on other machines, it
  crashed the same way on six reviews (Leenaars_2019, Leenaars_2020, Menon_2022,
  Muthu_2021, Wassenaar_2017, Wolters_2018), so it is the prompts, not the host.
  Those prompts run past 8,192 tokens, and the cause was the CUDA graph bug
  below: the Nov 8 rerun (job 12440573) with `CUDA_GRAPH=full` ran all 26 reviews.
- **vLLM garbage past 8,192 tokens:** vLLM 0.6.3 decodes in CUDA graphs up to
  `max_seq_len_to_capture` (8,192) and falls back past that, and the fallback
  produced word salad. It hit every agent given a context window over 8K (persistent,
  full text, choose k) once a prompt plus reply passed 8,192 tokens; the 4K-window
  base agents never got there, and the scan generates one token from prefill, so it
  is unaffected. Proved on Nov 8 by rerunning SYNERGY full-text choose-k: recall
  0.12 with vLLM's default, 0.43 with `CUDA_GRAPH=full` or `eager`. `CUDA_GRAPH=full`
  is now the default. Prefix caching and sampled retries were ruled out first.
- **Agent replies that are not JSON:** until Nov 8 an unusable reply had no
  `next_search`, so it counted as a stop. Now it is asked for again
  (`PARSE_RETRIES`, sampled at `RETRY_TEMPERATURE`), and rows record `stop_reason`,
  `n_cut_replies`, `bad_replies` and the first failing prompt (`bad_prompt`). What is
  left is the model's own: a search string that runs to the 512-token reply cap.
  Such a cut reply is salvaged (`salvage_reply`): its complete keep list and the
  first 300 characters of its search are used, counted in `n_salvaged_replies`.
- **Agent and list-wise reruns:** after these fixes, jobs 12440591-601 reran every
  newer agent and 12440567, 12440573 the list-wise scan, with the same tags. Earlier outputs are in
  `results_old_nov8/` on the access point and in git history.
- **Token budget:** `max_num_batched_tokens` defaults to 2048, which limits
  prefill-only work. The runner sets batch size x 512. Don't size it from
  `max_model_len`: at batch size 256 that means profiling a 524K-token step.

- **Qwen3.5-9B (Kev's and JEV's backbone) as scan and agent:** needs
  `IMAGE=v0.32.0 CUDA_MIN=13.0` (vLLM 0.32, CUDA 13). Only the gpu5000/gpu5001 H200s
  have a 13.x driver; the others have 12.8, and no vLLM 0.32 image is built for
  12.8. The `v0.32.0-cu129` image cannot import `vllm.LLM` (its torchcodec wants
  `libnvrtc.so.13`). In that image sentence-transformers' pins clash, so the job
  installs it without dependencies. The code turns off Qwen3.5's thinking
  (`enable_thinking=False`), skips its vision encoder and reads yes/no
  log-probabilities after the mask; vLLM 0.6.3 runs are unchanged. Jobs
  12441712-15 (Nov 9, TAGs `q35`, `q35kdryfull`, 20NG and SYNERGY) mirror the
  Qwen2.5 plain and strongest agents. Timings across vLLM versions are not
  comparable, so compare the Qwen3.5 agent with the Qwen3.5 scan.

## Code notes

- All arms return `ArmResult`. `metrics.flatten()` makes a JSONL row.
- The resume key must match the row: only `ann` and `hybrid` store `k`.
- `--scores-out` saves per-document scores, so thresholds and hybrid at other
  values of k can be evaluated without another GPU run.
- Hybrid plans replay offline: `src.embed_ranks` saves the ranking (needs
  sentence-transformers), then `src.access_paths` and `src.crossover` use the
  saved scores. Compare rules with fixed k at equal mean cost, never by eye.
- Kev job: `condor_submit GPU='H200$' TAG=kev9b DATASET=... SIZES=... chtc/kev_scan.sub`
  (also `MODES MAX_QUERIES LENGTH`). `python -m src.kev_compare` compares offline.
- Scan jobs in the Python 3.12 environment: `condor_submit MODULE=jev_scan|rerank_scan
  MODEL=bge|minilm|- TAG=... DATASET=... SIZES=... chtc/jev_rerank_scan.sub`. It transfers
  `data/`. The 20NG, logic and NFCorpus JEV results came from the removed `jev.sub`
  (jobs 12437150-53), which ran the same environment and module. Pinned HF revision; stock transformers Qwen3.5, so no
  repo code runs. Compare with `python -m src.kev_compare --model jev`.
- `src/kev_scan.py` runs only in Kev's environment through `chtc/run_kev_scan.sh`, pinned
  to a commit whose code was read. Kev's code has not been run on this Mac.
- CRUMB job: `condor_submit TAG=... MODES=calib,scan,tool,inline,tool_think chtc/crumb_agent.sub`
  (also `MAX_QUERIES THINK_QUERIES MAX_DOCS MAX_NUM_SEQS LENGTH`). It needs CUDA 13, so
  only gpu5000/gpu5001 run it. It transfers `data/crumb` (to `./crumb`, hence
  `CRUMB_DIR`). Each job runs its own calibration, so the formula's coefficients
  match that job's GPU. Conversations of one query run in lockstep rounds, so the
  engine idles while commands run; that time is counted. The agent's bash commands
  run in the job's sandbox with a 10 s timeout. The `crumb` loader ignores
  `max_chars`, since articles are already cut and every system must read the same
  text; Kev and JEV jobs read it through `DATASET=crumb SIZES=10000`.
- `SearchAgent._steps` is a generator, so `find` and `run_many` share one loop.
  A batched row's `wall_s` is latency; cost is `batch_wall_s` over calls.
- The local test command is under "Test offline" in the README. There is no system
  `timeout` command on this Mac.

## Progress

The short paper is `paper/paper.tex` (ACM sigconf; figure from
`python -m src.paper_figs`). The final report is `report/report.tex` with `refs.bib` and `figs/`, compiled on
Overleaf (no LaTeX on this Mac or on CHTC). Keep its numbers in step with README.

`README.md` is a short plain-language overview (what we did, what we found,
status); keep it short. Detailed numbers go in the report, and the old lab notes
are archived in `docs/experiment-log.md` (not updated). `results/README.md` maps
each results file to its experiment, script and report table: add a row when a new
TAG lands. Teammates read the repo too, so keep stray test outputs out of `results/`. The midterm deck is
https://claude.ai/artifact/E1R5FHuvJHniGchsHttgeE (10 slides plus 2 backups, with
timed speaker notes, about 7 minutes; updated Nov 9 from the reruns: a
decision-model scan beats every agent, and the freed agents pass zero-shot Qwen
only by reading most of the collection at 4-6 minutes per query). Its figure comes from
`python -m src.paper_figs --slide`, which shows four agents (`SLIDE_AGENTS`).
`--look plain` (stock matplotlib) or `--look xkcd` draws the same figure in another
style, to `recall_time_<look>.{pdf,png}`.
