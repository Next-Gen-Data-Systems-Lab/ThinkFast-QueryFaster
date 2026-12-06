# CHTC and GPU-job pitfalls

General failure modes for HTCondor GPU jobs running LLM workloads in containers,
with cause and fix. Search here before debugging from scratch, and add entries
as new failures are understood (date, what was seen, cause, fix).

Verify anything version-specific against current CHTC and engine documentation.

## Contents

- Submit files
- Containers and environment
- GPU matching
- Inference engines
- Agent and parsing code
- Data
- Watching jobs
- Project log

## Submit files

**Trailing `#` comment becomes part of the value.** `condor_submit` does not
strip a comment at the end of a line: `NAME = run1   # first try` sets the
value to the whole string. Comments go on their own lines.

**`transfer_input_files = dir/` copies the contents, not the folder.** With a
trailing slash the directory's files land in the job's top level and the
package is missing (`ModuleNotFoundError`). Write the directory name without
the slash.

**The container's entrypoint swallows the job script.** Images built to launch
a server on start pass the executable to that server as an argument. Such
images need `docker_override_entrypoint = true`.

**Two jobs, one output name.** Outputs transferred back under the same path
overwrite each other, and code that resumes an existing file will mix two
configurations. Every run gets a unique name.

**Uploading over a queued job.** HTCondor reads input files when the job
starts. An upload while a job is idle changes what it runs, and nothing records
that. Check `condor_q` before uploading; record the code commit in the output.

**Outputs lost on eviction.** Without
`when_to_transfer_output = ON_EXIT_OR_EVICT` a preempted job's partial results
are discarded.

**Arguments with spaces or empty values.** Submit-line values are split on
spaces before reaching the script; an empty value shifts every later argument.
Use a placeholder such as `none` for "no value".

## Containers and environment

**Read-only filesystem and small home quota.** Everything a job writes must go
under `$_CONDOR_SCRATCH_DIR`: `HOME`, Hugging Face and other model caches,
dataset caches, compile caches, virtual environments.

**No passwd entry for the job's user.** Libraries that look up the user name
(for compile caches, for example) fail with `getpwuid(): uid not found`. Set
`USER` and `LOGNAME`, and point compile caches at scratch.

**`CUDA_VISIBLE_DEVICES` is a UUID.** HTCondor sets it to `GPU-xxxxxxxx`; some
software expects an integer index and crashes or picks the wrong device. Map
the UUID to its index with `nvidia-smi --query-gpu=index,uuid`.

**pip changes what the image shipped.** Installing extra packages can upgrade
or downgrade the image's torch or transformers. Freeze the image's packages to
a constraints file first and install against it; print versions afterwards.

**Image and driver mismatch.** An image built for a newer CUDA than the host
driver fails at import or at first GPU call. Put the minimum driver version in
the job's requirements, and check how many machines satisfy it.

**Optional accelerators silently missing.** If an optional compiled dependency
fails to install, some libraries fall back to a slow path with only a warning.
Make the job fail, or print loudly, when a dependency that affects timing is
absent.

## GPU matching

**Regex matches more devices than intended.** An unanchored device-name pattern
also matches variants of the card. Anchor it.

**Mixed devices under one job name.** A pattern matching two device models lets
the job land on either; its timings are then comparable with neither.

**Job idle for hours.** The requirements match almost nothing (a rare device, a
new driver, a lot of memory). `condor_q -better-analyze <id>` shows which
clause excludes the machines.

**Partial GPUs.** MIG slices are a fraction of a card; exclude them for timing
runs.

**Devices too new or too old for the software.** Bound GPU capability to what
the image supports.

## Inference engines

**Faults appear as bad text, not errors.** Long-context fallback paths,
template mismatches and truncation produce plausible-looking garbage and lower
scores. Read generated text from every new configuration, especially the
longest contexts.

**The per-step token budget caps the real batch.** For prefill-only work the
engine's tokens-per-step limit, not its sequence limit, may set the batch. A
default sized for chat makes a batch-size sweep measure nothing.

**A second engine in one process runs out of memory.** Tearing an engine down
may not free the GPU. Use one process per engine configuration.

**Two servers on one GPU must start one at a time.** vLLM sizes its cache from
the change in device-wide free memory during its own startup, so a second
server loading at the same moment is charged to the first. Start one, wait
for `/health`, then start the next; cap the small model's `--max-model-len`
so one full-length request fits in its share.

**Reserved memory is not used memory.** Engines preallocate a fraction of the
card; peak allocation reports the reservation.

**Reasoning or multimodal modes left on.** Some models think before answering
or load extra encoders unless told not to; both change cost and outputs.

**Probabilities read at the wrong point.** With restricted tokens, check
whether returned log-probabilities are before or after masking, and whether an
API rounds them.

## Agent and parsing code

**A malformed reply treated as "stop".** If an unparsable reply has no next
action, a naive loop ends the run and recall drops with no error. Retry, count
and record every unparsable reply, and record why each run stopped.

**Replies cut at the token limit.** Detect truncation explicitly; decide what
happens to a cut reply and count how often it does.

**Prompts silently truncated to fit the context.** Count them; a truncated
prompt drops the last documents shown.

**Caps that bind.** If most runs end at a step limit, results describe the
limit.

## Data

**Inputs that need a key.** Builders that call an API with a personal key run
on the laptop; upload the built files, never the key.

**Transferring a folder that does not exist** on the access point fails the
submit. Create it first.

**Large inputs shipped with every job.** Prefer building from a pinned source
inside the job, or `/staging`, over transferring gigabytes each time.

**Output files over GitHub's 100 MB limit.** Keep them out of git; commit a
compact copy and record where the full file lives.

## Watching jobs

**Dead SSH looks like an empty queue.** Check the ssh exit code on every poll.

**Partial files look complete.** Check row counts against what the run should
produce.

## Project log

Add failures met in this project below.

| Date | Seen | Cause | Fix |
|---|---|---|---|
| 2026-11-15 | Job 20909: both servers stop with `Failed to find C compiler` | Triton compiles a driver module at startup; the pixi image has no compiler | conda `gcc`, `gxx` in the gpu environment |
| 2026-11-15 | Job 20909: `FlashInfer kernels are disabled` | precompiled kernel wheels not installed | pinned `flashinfer-cubin`, `flashinfer-jit-cache` |
| 2026-11-15 | Job 20918: embedding server reports `Available KV cache memory: -17.73 GiB` | both servers started together; the embedder's memory profile counted the other server's weights | start in sequence, wait for `/health` between; embedder share 0.15 with `--max-model-len 8192` |
| 2026-11-15 | Job 20923: agent run dies with `IndexError` in `bm25s.get_scores` | the model searched for stopwords only; the token list was empty | empty token list scores zero for every document |
| 2026-11-20 | Job 21090: Kev server dies at import with `key contains names that are not kernel arguments: BT` | `flash-linear-attention` 0.5.2 has an autotune key that `triton` 3.9.0 newly rejects | `triton >=3.7.1,<3.9` in the kev environment |
| 2026-11-20 | Job 21090: the thinking-on agent run shows cached prompt tokens it never produced | it ran after the thinking-off run on the same server and reused that run's prefix cache | a `cache_salt` per run in every chat request |
| 2026-11-24 | Jobs 23519-23528 idle for 21 hours with free H200s visible | the CUDA 13 environment needs driver 13 or newer, which only gpu5000, gpu5001 and dbrundage-chtcgpu5000 have; all three had stopped accepting jobs (`Requirements = false`, running jobs `Retiring`) | nothing to fix: wait. `condor_status -af Name Requirements` on the static slots shows it; `RetirementTimeRemaining` gives only the latest the running jobs can end |
| 2026-11-24 | A monitoring command printed `ssh failed` on a live connection | the remote command ended with `grep -c`, which exits 1 on zero matches | end the remote command with `; true` |
| 2026-11-27 | Job 24025: both servers die in start-up with `TypeError: 'NoneType' object is not subscriptable` in `thinkfast/passes.py` `sample_tokens` | vLLM's kernel warm-up (`vllm/v1/worker/gpu/warmup.py`) calls the worker's `execute_model` and `sample_tokens` with batches the scheduler never made; the hook assumed a scheduled pass was open | hooks pass through any pass the scheduler did not make. Before patching an engine method, grep every caller of it, not only the serving loop |
| 2026-11-27 | Job 24039: after a `condor_qedit` its `Requirements` read `undefined` | the new value was built from `condor_q -af Requirements`, which prints the evaluated value, not the expression | read expressions with `condor_q -l <id>`; after any `condor_qedit`, read the attribute back with `-l` |
| 2026-12-03 | Job 26599 (`flight1`, 128 requests in flight): `httpx.ReadError` waiting for response headers after 42,534 requests; the vLLM server logged no error and no failed request | vLLM closes idle keep-alive connections after `VLLM_HTTP_TIMEOUT_KEEP_ALIVE` (5 s); httpx pools them for its default `keepalive_expiry`, also 5 s, so a request can go out on a socket the server has just closed. More connections idle near 5 s at higher concurrency. `retries=` in the transport retries only connection errors | `keepalive_expiry=2.0` in `engine.connect()`, below the server's timeout |
| 2026-12-04 | Job 26616 (`wrr_ctl`) ran on a research group's owner machine (`dbrundage-chtcgpu5000`) though the user forbids them | Owner machines can take ordinary GPU Lab jobs; nothing in the submit file named the allowed machines | `requirements` now admits only `gpu5000.chtc.wisc.edu` and `gpu5001.chtc.wisc.edu`; check `LastRemoteHost` of every finished job |
