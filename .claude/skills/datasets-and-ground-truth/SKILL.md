---
name: datasets-and-ground-truth
description: How to choose, vet, build and handle document collections, queries and gold answer sets for find-all retrieval experiments in ThinkFast-QueryFaster - what "complete answer set" means and why recall depends on it, how to research and evaluate a candidate dataset, label quality, training-data contamination, sampling, truncation, fingerprinting, development vs evaluation splits, and secrets and storage when building data. Use this whenever the work involves picking or comparing datasets, sizing a corpus, writing or changing queries, a gold set or recall number that looks wrong, downloading or building data (Hugging Face, dataset APIs), the data/ folder, or checking whether a collection is suitable - even if the user only says "the data", "which benchmark", or "add another corpus". No dataset is prescribed; the experiment-design skill makes the choice.
---

# Datasets and ground truth

The project asks which approach finds *every* matching document, so quality is
recall against the full answer set. That makes one property of a dataset matter
above all others: **the answer set must be complete**. Ordinary retrieval
benchmarks judge only a pooled sample of documents per query; an unjudged
document counts as irrelevant, so a method that finds real matches outside the
pool is scored as wrong and recall means nothing. A collection is usable here
only if membership in the answer set is known for every document, by
construction or by exhaustive human judgment.

No dataset is prescribed by this skill. Collections used in earlier experiments
in this project are not candidates with any head start; those experiments are
considered wrong. Which data to use is decided in `experiment-design` and
challenged in `design-critique`. This skill supplies the criteria and the
handling rules.

## Researching candidates

Search before proposing. Look for collections built for high-recall or
exhaustive tasks (systematic-review screening, e-discovery and total-recall
evaluations, fully labelled classification corpora, structured metadata that
defines membership exactly), and read the primary source for each: the paper
that introduced it and its data card. Use WebSearch and the `web-fetch` agent,
and cite what was read. Record for each candidate:

- what a document is, how many there are, typical length;
- what a query is and where its text comes from;
- how labels were produced, by whom, and any reported error or disagreement;
- whether labels cover every document or only a pre-filtered pool;
- the distribution of answer-set sizes;
- licence, access conditions, download size, how long it takes to build;
- how widely it is used, and so how likely it is to be in model training data.

## Criteria

A candidate has to pass these before any GPU time is spent on it:

1. **Complete answers.** Every document is labelled for every query. If labels
   are pooled or sampled, the collection can at most serve as a side check. If
   the "corpus" is itself the output of a keyword search, say so: completeness
   then holds only within that pool, and a retrieval step has already happened.
2. **Decidable from the text shown.** Membership must be determinable from what
   a model reads. Labels that depend on text beyond the cut, on metadata, or on
   outside knowledge make the task impossible rather than hard, for both arms.
3. **Labels mean what the query says.** A label such as a topic category or an
   inclusion decision is being used as "matches this query text". Check that
   the two really coincide by reading examples on both sides of the boundary.
4. **No leakage.** No field shown to the model states the label or a proxy for
   it. Check by searching the model-visible text for label strings.
5. **Limited training-data exposure.** Old, famous public datasets are probably
   memorized by the models under test, labels included, which inflates a scan
   and can inflate an agent differently. Prefer data the models are unlikely to
   have seen, or plan a check for the effect.
6. **In the regime of the claim.** Corpus sizes and answer-set sizes should
   span where the question is open. On a small corpus an exhaustive scan is
   trivially cheap; with tiny answer sets a few searches suffice. Neither tests
   the idea.
7. **Fit to the motivation.** Domain, document length and query style should
   resemble the use the project describes.
8. **Usable.** Licence permits the use; it can be obtained and built in the
   time available; the source can be pinned to a fixed revision.

Prefer several collections that differ in domain and query style over several
samples of one, and keep at least one for evaluation only.

## Queries

- Prefer queries that come with the data (real information needs) over queries
  written by the team. If the team writes them, record who, when, and that it
  was done before any results were seen.
- Fix them before running. Rewording a query after seeing results is tuning on
  the test set; if a query must change, change it for every arm and rerun.
- Record the query types (single topic, multi-condition, long criteria) and
  make each type large enough to report on its own.
- Consider measuring sensitivity to paraphrase: both arms can swing on wording.

## Handling rules that keep results comparable

- **One loader interface.** Whatever the source, expose the same shape to every
  arm: documents with a stable id and the exact text a model will see, queries
  with an id, text and the set of matching document ids. Every arm must read
  through it, so no arm sees different text by accident.
- **Fingerprint.** Hash the document ids, query ids and gold sets of the corpus
  actually used, and store that hash with every result. Two results are
  comparable on quality only if the fingerprints match.
- **Deterministic sampling.** If a subset is drawn, draw it with a recorded
  seed, restrict gold sets to the surviving documents, and decide what happens
  to queries left with no matches. One seed is one sample: use several if the
  conclusion should not depend on the draw.
- **Truncation is part of the task.** If documents are cut to a length, that
  length is a design decision with a cost side and a quality side, and it must
  be the same for the labels' meaning and for every arm unless the difference
  is itself what is being tested. Measure what share of positives lose their
  evidence to the cut.
- **Development and evaluation.** Decide which data may be used to tune
  prompts, thresholds and agent settings and which is touched once, before any
  tuning starts.
- **Pin sources.** A fixed revision, commit or DOI for every download, recorded
  with the results.

## Checking a gold set that looks wrong

1. For each query print the answer-set size, its share of the corpus, and a few
   matching and non-matching documents exactly as the model sees them. Most
   "the model is wrong" cases turn out to be a label that the visible text does
   not support.
2. Compare the fingerprint with the run being compared against.
3. Check for records with missing or stub text.
4. Have a person judge a small random sample of disagreements between model and
   label; the share where the label is wrong bounds what any method can score.

## Practicalities

- Built data lives in `data/` and is not committed; record how to rebuild it.
- API keys and tokens for data sources go in `.env`, which is never committed,
  never printed, and never copied to the cluster. Builders that need a key run
  on the laptop; the built files are uploaded.
- CHTC home quota is small and containers are read-only: jobs download to job
  scratch, and large persistent inputs belong in `/staging` (see
  `chtc-gpu-jobs`).
- Do not build synthetic or toy corpora. Small checks use a small slice of
  the real development data.
