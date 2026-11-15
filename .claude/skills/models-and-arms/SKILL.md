---
name: models-and-arms
description: How to choose, vet, load and compare models and experimental arms for ThinkFast-QueryFaster - decision models that return a yes/no per document without decoding, general LLMs used as single-token classifiers, search agents (loop design, retrieval tools, results per search, stop rules, memory, reply handling), retrievers and embeddings, and baseline arms such as retrieve-then-classify. Use this whenever the task involves picking or swapping a model, reading a model card, deciding how a scan reads out a decision, designing or changing the agent, adding a new arm, pinning model revisions, running third-party model code safely, or questions like "which model should the agent use", "is this agent a fair baseline", "why are the scores so small", "what did the agent actually see". No model or agent design is prescribed; the experiment-design skill makes the choice.
---

# Models and arms

The project's claim is about *execution architecture*: one prefill pass per
document against a multi-step agent loop. Models and arms are chosen so that a
difference in results can be attributed to that, and so that neither side is a
strawman.

No model, agent design or setting is prescribed by this skill. Those used in
earlier experiments in this project carry no weight; those experiments are
considered wrong. The choice is made in `experiment-design` and challenged in
`design-critique`. This skill supplies the design space, the questions to ask
and the handling rules.

## Two kinds of comparison

They support different sentences, so a design should say which it is making:

- **Same model, different strategy.** One general model runs both as a
  per-document classifier and as the agent. Only the architecture differs. This
  is the controlled comparison.
- **Purpose-built decision model against an agent.** Shows what a model trained
  for decisions buys. Model quality and architecture are confounded, so say so,
  and where possible match the backbone (an agent running on the same base
  model the decision model was built from).

## The scan side

A scan evaluates the query against every document independently. Ways to get a
decision out of a model, each with different cost and calibration:

- **Decision model.** A model with a trained decision head or adapter that
  returns a structured decision from prefill alone, with no decoding. Some read
  the document first and the questions after, so one pass over a document can
  answer many queries: a real advantage for workloads with many queries, and
  one a chat model cannot copy.
- **General LLM, single token.** The prompt ends where the answer begins;
  generate one token restricted to the yes/no token ids and read their
  probabilities. Nothing is trained. The result is a score but not a calibrated
  one: a fixed threshold can badly understate the arm, and the best cutoff may
  differ by orders of magnitude across query types.
- **General LLM, generated answer.** Simple, but pays decode cost and needs
  parsing.
- **Many documents per prompt.** Fewer, longer prompts and a decoded list.
  Trades prefill for decode and introduces position effects.

For whichever is chosen, decide and record: the prompt, whether the query comes
before or after the document, the threshold and how it is set (in advance, or
on held-out data only), and how scores are stored (raw, unrounded, per
document, so thresholds can be re-evaluated without rerunning).

## The agent side

An agent answers through steps: reason, call a retrieval tool, read results,
keep what matches, decide whether to search again. Every part is a design
decision, and several of them cap what the agent can achieve regardless of the
model:

- **Loop.** Native tool calling, an established framework, or a custom loop. A
  recognizable design is easier to defend as a fair baseline.
- **Retrieval.** The retriever bounds what the agent can ever see. Embedding
  model, keyword search, hybrid, reranking; index type; whether results repeat
  across searches or page deeper.
- **Results per search and text per result.** How many documents and how much
  of each. Compare with what the scan reads of the same document.
- **Memory.** Full transcript, a running summary, or only the latest results.
  Drives context growth, and so prefill cost per step.
- **Stopping.** The agent's judgment, an external rule, or both. An agent
  cannot know what it has not found, which is the heart of the question, so the
  stop rule deserves the most care.
- **Caps.** Step limits, reply-length limits and context windows. A cap that
  binds in most runs means the results describe the cap.
- **Reply handling.** What happens to a malformed or truncated reply. It must
  never silently end a run or drop kept documents; count every such event.
- **Generation settings.** Temperature, reasoning or "thinking" mode, maximum
  tokens. Reasoning tokens are cost.
- **Concurrency.** One query at a time measures latency; many in flight
  measures cost per step.

Instrument the agent so its recall can be decomposed (see
`experiment-workflow`): which relevant documents each search returned, which it
kept, why it stopped, how many replies were malformed or cut, how many prompts
were truncated.

## Other arms worth considering

- **Retrieval only:** keyword or embedding top-k with no LLM.
- **Retrieve-then-classify:** classify only the top-k candidates. With saved
  per-document scores this can be replayed offline at any depth.
- **Cascade:** a cheap proxy ranks everything and the expensive model judges
  only the uncertain band.
- **Cross-encoder rerankers** as cheap scorers.
- **Domain-standard methods** for the chosen data.

If a simple arm comes close to the scan or the agent, that changes what the
study can claim, so include them early.

## Vetting a model

Read the model card and, for anything central, the paper or repository. Verify
on the web rather than from memory; releases are frequent and recollection goes
stale. Record:

- what it is (base model, adapters, heads), size, precision, licence;
- training data, and whether it overlaps the evaluation data;
- intended use and recommended prompting or serving path;
- context length and any modes that must be switched (reasoning, multimodal);
- which engine and version can serve it, and on which GPUs and drivers;
- whether independent evaluations exist, especially for community models;
- how actively it is maintained.

## Third-party model code

Models from individual authors' repositories may ship code that runs inside a
job with network access and the user's allocation.

- Pin an exact commit or model revision, and record the pin with every result.
- Read the code at that pin before running it; change the pin only after
  reading the new code.
- Prefer loading through a standard library path over executing repository
  code, where the model allows it.

## A common result format

Whatever arms the design includes, have each return the same record: the set of
documents it says match, per-document scores if it has them, timings by stage,
counts (documents read, model calls, prompt and generated tokens), and the
run's identity (model and pin, engine and version, GPU, host, corpus
fingerprint, settings). One format for every arm is what lets one analysis
cover all of them. `experiment-workflow` lists the fields its validator reads.

## Adding a model or an arm

1. Confirm the approved design calls for it and says what it is compared with.
   If not, go back to `experiment-design`.
2. Work out its environment: container image, engine version, driver
   requirements. A different software stack means its timings are comparable
   only within that stack.
3. Pin the revision; read third-party code.
4. Write results in the common format.
5. Unit-test its pure functions; do not add a mock or stand-in for it.
6. Warm up before timing, and if inputs are padded and batched, check that a
   document's score does not depend on what it was batched with.
7. Run it first on the design's smallest development configuration and read its
   raw outputs before anything larger.
