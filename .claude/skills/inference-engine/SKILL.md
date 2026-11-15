---
name: inference-engine
description: LLM inference-engine knowledge for ThinkFast-QueryFaster - prefill vs decode, continuous batching, tokens-per-step budgets, KV cache and GPU memory, prefix caching, graph compilation, single-token logprob classification, in-process vs server use, how to measure latency, throughput and memory honestly, and the analytical cost and memory model (agent step cost, scan throughput, an exchange rate between them, crossover with corpus size). Use this whenever the task involves choosing or configuring an engine such as vLLM or SGLang, throughput or latency numbers, docs/s or tokens/s, GPU memory, "why is this slow", batch-size or concurrency sweeps, context-length limits, engine bugs or garbled output, profiling, or the theoretical cost/memory analysis and crossover conditions - even when the user only says "the serving side", "the cost model" or "how many decisions is one agent step worth". No engine or version is prescribed; the experiment-design skill makes the choice.
---

# Inference engine and cost model

The project's argument rests on one property of transformer inference: **prefill
is parallel and decode is sequential**. A scan is all prefill (read a prompt,
emit a decision). An agent step is a prefill of its accumulated context plus
tens to hundreds of decoded tokens, and steps cannot overlap because each
depends on the last. Everything below is about measuring that honestly and
modelling it.

Which engine, which version and which settings to use are design decisions
(`experiment-design`). Nothing is carried over from earlier experiments in this
project, which are considered wrong: no settings, no measured rates, no
sanity anchors.

**Verify before relying.** Engines change quickly; argument names, defaults and
behaviour are version-specific, and what is remembered may be out of date. For
any engine argument or internal behaviour that a design or a measurement
depends on, read the documentation or source for the exact version in use
(WebSearch, the `web-fetch` agent, the project's repository and release notes)
and cite it. Treat the descriptions below as concepts to look up, not as a
specification of any release.

## Concepts that drive the comparison

- **Prefill** processes all prompt tokens in parallel in one forward pass; its
  cost grows with prompt length and it batches well across sequences.
- **Decode** produces one token per forward pass per sequence; a sequence's
  tokens cannot be parallelized, though different sequences decode together.
- **Continuous batching** lets the engine mix sequences at different stages in
  one step. Two limits usually govern the real batch: how many sequences may be
  in flight, and how many tokens may be processed per step. For prefill-only
  work the *token* budget is often the binding one, and a default sized for
  chat traffic can quietly cap throughput so that a batch-size sweep measures
  nothing.
- **KV cache** stores per-token keys and values for every layer for each
  sequence in flight. It is what makes decode cheap per step and what consumes
  memory as contexts grow.
- **Prefix caching** reuses the KV cache for a shared prompt prefix. How much it
  helps depends on prompt layout: prompts that share only a short prefix gain
  little; putting shared content first gains a lot. That makes "query before
  document or after" a cost decision as well as a quality one.
- **Graph capture or compilation** speeds decoding but may have a fallback path
  for long sequences or unusual shapes. Fallback paths are less exercised, and
  a fault in one shows up as bad text, not as an error.
- **Context length** sets memory per sequence and is where truncation happens.

## Using an engine for a scan

A per-document decision can be had without decoding more than one token:
restrict generation to the label tokens, request their log-probabilities, and
read P(yes) against P(no). Things to check for the engine and version chosen:
how token restriction interacts with returned log-probabilities, whether
probabilities are reported before or after masking, whether the chat template
adds a reasoning preamble that must be turned off, and whether raw unrounded
probabilities are available (an HTTP API may round them).

In-process use of an engine keeps network and serialization out of the
measurement and gives raw outputs; a server is closer to deployment. Either is
defensible; use the same one for both arms.

## Measuring

- **One stack for everything compared.** Same engine, version, precision and
  GPU model for the arms being compared. Timings across engines, versions or
  devices are different experiments.
- **Warm up.** The first batches include compilation and allocator growth.
  Exclude a fixed warm-up, the same way for every arm.
- **Fix the timing boundary.** State what is inside the measurement (tokenize,
  generate, parse, tool calls) and what is outside (model load, index build),
  identically for both arms, and record the excluded costs too.
- **Separate latency from cost.** One query at a time gives latency. With many
  queries in flight the GPU is shared, and the cost of a step is the batch's
  time divided among its members.
- **Repeat.** Measure run-to-run and host-to-host variation before reading
  meaning into a difference.
- **Record everything a rerun needs:** prompt tokens, generated tokens, calls,
  time by stage, engine settings, versions, GPU, host.
- **One engine per process** if the engine does not reliably release GPU memory
  when torn down; a second engine in the same process can fail or mismeasure.

## GPU memory

- An engine typically reserves a fixed fraction of the card up front for
  weights and a preallocated KV-cache pool. Peak allocated memory then reports
  the reservation, **not** what the workload needs. Do not report it as a
  method's memory footprint.
- What a workload needs is weights + activations + KV cache for the sequences
  in flight. KV cache per token is roughly `2 x layers x kv_heads x head_dim x
  bytes per value` (read the numbers from the model's configuration;
  grouped-query attention makes `kv_heads` smaller than attention heads).
  Multiply by tokens in flight: batch x prompt length for a scan, concurrency x
  context length for agents.
- The structural contrast to examine: a scan's KV cache is short-lived and
  bounded by batch x prompt length, while an agent holds a context that can
  grow with every step for the life of the query.
- To measure rather than derive: lower the reserved fraction until throughput
  drops or the run fails, or read the engine's own cache-usage metrics. Check
  how the version in use exposes them.

## The cost model

A starting form, to be refined in the design and then fitted to measurement:

```
T_agent(q) = sum over steps s of [ prefill(context_s) + gen_tokens_s x t_decode + t_tool_s ]
T_scan(N)  = N x tokens_per_doc / prefill_rate        (plus per-batch overhead)

r   = documents decided per GPU-second by the scan
tau = GPU-seconds per agent model call;  c = calls per query
E   = tau x r      "exchange rate": scan decisions that cost as much as one agent call
```

With E, both arms sit on one axis (decisions, or GPU-seconds). Questions the
analysis should then answer:

- **Break-even.** If the scan, reading documents in some order, needs to decide
  k* documents to match the agent's recall, the agent is cheaper exactly when
  c x E < k*. What determines k*, and how does it move with corpus size and
  answer-set size?
- **Crossover in N.** Scan cost is linear in N. Agent cost depends on steps and
  context, which may or may not grow with N. Recall may move with N for either.
  State a crossover at fixed recall or as recall at equal cost; a crossover on
  cost alone is misleading.
- **What moves it.** Tokens per document; queries that can share one document
  pass; prefix caching; agent concurrency; generated (and reasoning) tokens per
  step; context growth per step; number of GPUs (a scan scales out trivially, a
  single agent query does not); index build and maintenance for the agent's
  retrieval; model load, for one-off queries.
- **Realistic and idealized assumptions.** The idea calls for both: what each
  approach costs as implemented, and what it would cost under ideal batching
  and caching.

Reconcile the model with data, not the reverse: fit the rates from recorded
token counts and timings, predict a held-out configuration, and report the
error. Where model and measurement disagree, the disagreement is the finding to
explain, not noise to smooth over.

## Faults that do not raise errors

An engine fault rarely raises an exception; it shows up as lower quality. Before
theorizing about a model when a number moves:

- read generated text from the run, especially for long contexts;
- check for truncated prompts and replies cut at the token limit;
- confirm the reasoning mode, chat template and stop tokens are what was
  intended;
- confirm the device the job ran on and the versions it loaded;
- check whether a compiled or cached path was bypassed.

When a fault is found, record it with the engine version in
`chtc-gpu-jobs/references/pitfalls.md` so it is found faster next time.

## Reading for background

The midterm report's Background cites serving systems and work on separating
prefill from decode. Treat those citations as entry points for a literature
search on scheduling, batching and caching, and read the current state of each
system rather than relying on a description from memory.
