---
name: chtc-gpu-jobs
description: Submit, monitor, debug and collect GPU jobs on UW-Madison's CHTC (HTCondor, GPU Lab) for the ThinkFast-QueryFaster project. Use this whenever the task touches CHTC or HTCondor in any way - writing a submit file or job script, condor_submit, condor_q, ssh chtc, uploading code or data to the access point, finding out which GPUs exist and picking one, containers and images, a held/idle/evicted/failed job, reading job logs, or fetching results back - and also whenever the user says "run this on the cluster", "launch the experiment", "kick off a run", or asks why a job did not start or produced nothing, even if they never say "CHTC".
---

# CHTC GPU jobs

GPU numbers in this project come from HTCondor jobs on CHTC's GPU Lab. A job
costs hours of queue and run time, so most of this skill is about not wasting
one: catch mistakes before submitting, and never mistake a dead connection or a
half-written file for a finished run.

What to run - model, data, engine, GPU model - is decided by an approved design
(`experiment-design`), and each run is planned through `experiment-workflow`.
This skill is only about getting that run onto the cluster and back. Job files
from earlier experiments in this project are not a starting point; write the
job from the templates here and the design.

CHTC's own documentation is the authority and changes over time: check
https://chtc.cs.wisc.edu/uw-research-computing/ (GPU jobs, containers, file
transfer, staging) when something here is uncertain or does not match what the
cluster does.

## Access

- The access point is reached as `ssh chtc`. Login needs the NetID password
  plus Duo, so it is interactive: Claude cannot open the connection, only reuse
  one the user has opened. Check first with `ssh -O check chtc` (or
  `ssh -o BatchMode=yes chtc true`). If it fails, ask the user to run
  `ssh chtc` in a terminal and leave it open. Do not retry in a loop.
- If `~/.ssh/config` has no `Host chtc` entry, show the user a block like this
  to add (do not edit their ssh config unasked; they should confirm which
  access point their account is on):

  ```
  Host chtc
    HostName <access point, e.g. ap2001.chtc.wisc.edu>
    User <NetID>
    ControlMaster auto
    ControlPath ~/.ssh/cm-%r@%h:%p
    ControlPersist 8h
  ```

  `ControlMaster` is what lets later `ssh` and `rsync` calls ride on the one
  authenticated session.

## Anatomy of a job

- a **submit file** (`.sub`): container image, resources, GPU requirements,
  which files go in and come out;
- a **job script** it runs inside the container: sets up scratch directories
  and the environment, runs the unit tests, then the experiment;
- the **code and inputs** transferred with it.

Start from `assets/gpu_job.sub` and `assets/run_job.sh`. They encode the
mistakes listed in `references/pitfalls.md` as comments at the place each one
bites. Fill the placeholders from the design; keep one submit file per kind of
job and pass per-run values as `NAME=value` on the `condor_submit` line.

## Choosing hardware

Which GPU to use is a design decision, and it needs facts about the cluster:

```bash
ssh chtc "condor_status -compact -constraint 'TotalGpus > 0' \
    -af Machine GPUs_DeviceName GPUs_GlobalMemoryMb CUDADriverVersion TotalGpus"
```

Weigh: memory for the model plus KV cache; how many machines have that device
(a rare device means long queues); driver version against what the container
image needs; and that everything being compared must run on **one device
model**. Match the device name with an anchored regular expression so near
names (variants of the same card) are not picked up by accident. Excluding
partial (MIG) GPUs keeps timings clean.

GPU Lab job lengths: `short` = 12 h, `medium` = 24 h, `long` = 7 days. Shorter
classes start sooner; a job that outlives its class is killed. Confirm current
limits in CHTC's GPU documentation.

## The loop

1. **Plan the run** with `experiment-workflow`: approved design, one question,
   one change, a unique run name.
2. **Run the unit tests locally** (`pixi run test`). Nothing is mocked; code
   that needs the engine is first run as the smallest real configuration.
3. **Lint the submit file**:
   `python .claude/skills/chtc-gpu-jobs/scripts/lint_submit.py <file>.sub --gpu '<regex>' --output results/<file>.jsonl`.
4. **Check the queue before uploading.** HTCondor reads transferred input files
   when a job *starts*, not when it is submitted, so uploading over a queued
   job changes what that job runs. `ssh chtc condor_q` first; if something is
   idle, wait, or tell the user what the upload would change.
5. **Upload** the code, job files and built data with `rsync`, naming what is
   copied. Never copy `.env` or anything holding a key.

   ```bash
   rsync -aR --exclude='__pycache__' --exclude='*.pyc' <code dir> <job files> chtc:<project dir>/
   ```

6. **Submit** from the project folder on the access point. Submitting spends
   the user's GPU allocation, so show the exact command and get a yes before
   the first submit of a session and before any batch of jobs. Record the
   cluster id it prints.
7. **Monitor**, then **collect** and **validate** before believing any number.

## Monitoring

A dropped SSH connection prints nothing, which looks exactly like an empty
queue. Always check the exit code, or a dead connection reads as "all jobs
finished":

```bash
out=$(ssh -o BatchMode=yes -o ConnectTimeout=15 chtc 'condor_q -nobatch'); rc=$?
[ $rc -ne 0 ] && echo "ssh failed (rc=$rc): connection down, queue state UNKNOWN" || echo "$out"
```

| Question | Command on the access point |
|---|---|
| What is queued, running, held? | `condor_q -nobatch` |
| Why is it held? | `condor_q -hold <id>` |
| Why is it still idle? | `condor_q -better-analyze <id>` (requirements that match almost no machine are the usual cause) |
| What is it printing now? | `condor_tail <id>`, `condor_tail -stderr <id>` |
| What happened to a finished job? | `condor_history <id> -limit 1 -af ExitCode RemoteHost JobStartDate CompletionDate` |
| Remove a job | `condor_rm <id>` - only the user's own, and only when asked |

Have the job script print the host, the GPU and driver, and library versions
first; that header settles most "why is this run different" questions.

Poll at the pace the state changes. A queued GPU job can sit for an hour; do
not poll every minute.

## Collecting results

With `when_to_transfer_output = ON_EXIT_OR_EVICT`, outputs come back on exit
*or eviction*, so a file can exist and be incomplete. Fetch only the new run's
files, never the whole remote folder over the local one:

```bash
rsync -av 'chtc:<project dir>/results/<run name>*' results/
rsync -av 'chtc:<project dir>/logs/<cluster>_*' <scratch>/logs/
```

Then validate (`experiment-workflow`) before reporting anything.

## When a job fails

Read the `.err` log and the tail of `.out` first, then check
`references/pitfalls.md`. When a new failure is understood, add it there with
its cause and fix.

- An evicted job is not a failed job. If the code resumes from rows already
  written, resubmit with the *same* run name to continue; otherwise start
  clean. Either way, design the code so a partial file is detectable.
- A job that "finished" in two minutes probably died in setup (image, pip,
  entrypoint). Check `ExitCode` in `condor_history`.
- If a crash repeats on one host, try keeping the job off it once, but do not
  conclude it is the host until the job has run clean elsewhere.

## Limits worth respecting

- The access point is shared: no model runs, builds or heavy Python there. Use
  it to submit and to move files.
- Home quota is small and containers are read-only. Model weights, caches and
  datasets go to job scratch (`$_CONDOR_SCRATCH_DIR`). Large persistent inputs
  belong in `/staging` (ask CHTC for a quota).
- Execute nodes can usually download from Hugging Face, but anything that needs
  a personal API key is built on the laptop and uploaded, so the key never
  leaves it.
- Jobs run under the user's account and allocation: run only code that has
  been read, and pin third-party code to a commit.
