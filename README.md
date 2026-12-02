# Scan or search?

**Question:** Some requests need *every* matching document: all studies for
a medical review, all emails about a deal, all the courses that cover xyz topics from a corpus of UW Madison syllabus. An LLM can answer them two ways:

- **Scan:** ask "does this document match?" of every document. It is slow on a
  big collection, but it never skips anything.
- **Search:** let an LLM agent type searches, read the results, keep the good
  ones and decide when it is done. It is fast, but it can miss things.

Which one finds more of the answers for the same cost?

## What we did

We ran both on collections where every right answer is known:

| Collection | What it is | Size |
|---|---|---|
| 20 Newsgroups | forum posts with topic labels; our development set | 10K posts, 20 queries |
| SYNERGY | 26 real medical systematic reviews; the query is the review's eligibility criteria | 257 to 48K papers each |
| arXiv | paper abstracts with category labels, to test scale | 10K to 1M papers, 20 queries |

The scan and the agent use the same model (Qwen2.5-7B) on the same GPU (one
H200), so only the strategy differs. We also scanned with two open models
trained for yes/no decisions (Kev-9B and JEV-9B), and made the agent as strong
as we could: a bigger model (32B), keyword search, a rule against stopping
early, full documents instead of snippets, and control over how many results
each search returns.

To compare fairly, we gave the scan exactly the agent's time on each query and
let it read documents in order of embedding similarity, then counted how many
right answers each found (recall).

## What we found

1. **A scan with a decision model beats every agent.** In the agent's own
   time, Kev finds far more of the answers on all three collections.
2. **Agents quit early.** Even with thousands of answers, the plain agent
   reads about 200 documents and stops by choice, never at its step limit.
3. **A freer agent turns into a slow scan.** Telling it to keep going, letting
   it choose how many results to read and showing it full text raises its
   recall 3 to 5x. It then beats a plain Qwen scan, but only by reading most of
   the collection at an eighth of the scan's speed: 4 to 6 minutes per query,
   several times as long as scanning everything. Qwen with a tuned threshold
   wins or ties, and Kev wins by a wide margin.
4. **The agent is only as good as its judgment.** Of the relevant documents it
   sees, it keeps about 1 in 3, the same share as the Qwen scan. More
   searching cannot fix that.
5. **One agent step costs as much as 48 to 230 scan decisions.** Running many
   agents together brings that down to break-even, but at about 100 s per query.
6. **Smaller results:** decision models win on short queries but not on long
   medical criteria; cheap scorers (BM25, embeddings, rerankers) trail every LLM
   scan; choosing scan depth per query does not beat a fixed depth; putting 20
   documents in one prompt is no faster and much less precise.
7. **The semantic-operator speed-up works, but a simple rule does as well.**
   LOTUS-style filtering (embeddings rank everything, and the LLM checks only
   the uncertain middle) makes the scan about 3x cheaper for almost no loss.
   But checking a fixed number of top documents per query, at the same cost,
   is just as good.

Recall, with the scan given the agent's time on each query:

| | Plain 7B agent | Strongest agent | Qwen scan | Qwen, tuned threshold | Kev scan |
|---|---:|---:|---:|---:|---:|
| 20 Newsgroups, 10K | 0.09 | 0.40 (346 s) | 0.31 | 0.63 | 0.78 |
| SYNERGY, 26 reviews | 0.16 | 0.45 (253 s) | 0.32 | 0.44 (a tie) | 0.69 |
| arXiv, 100K | 0.05 | 0.24 (132 s, persistent only) | 0.15 | 0.57 | about 0.78 |

The scan columns use the strongest agent's time on each query (the persistent
agent's on arXiv), which is enough to scan almost the whole collection. On arXiv
Qwen classified only each query's top 20K, and Kev's one-query-at-a-time speed
is estimated from 20 Newsgroups. The tuned threshold is chosen on the other
queries.

In one line: when you need every answer, check every document with a model
built for yes/no decisions, because an agent cannot tell what it missed.

## Where things are

- **Report:** `report/report.tex`, compiled on Overleaf. It has every number,
  with 95% intervals.
- **Midterm deck:** https://claude.ai/artifact/E1R5FHuvJHniGchsHttgeE
- **Results:** `results/`. `results/README.md` says which file backs which
  table and which script reads it.
- **Detailed notes:** `docs/experiment-log.md` has every experiment's numbers,
  settings and job numbers, as of Nov 8.
- **Short paper:** `paper/` (paused).

## Status

- **Reruns done (Nov 9):** the newer agents (persistent, full text, choosing k,
  and their combinations) and the list-wise scan were rerun after fixing two
  bugs: a reply that was not valid JSON counted as a request to stop, and our
  serving engine (vLLM 0.6.3) wrote garbage once a conversation passed 8,192
  tokens. The findings, table, report and deck use the reruns. The plain 7B, 32B
  and keyword agents never reached 8,192 tokens and stand as they were.
- **Done (Nov 28): where does an agent's time go?** On CRUMB (film and
  book queries with AND, OR and NOT over 10,000 Wikipedia articles), an agent
  decides every article, either reading it through shell commands or with it in
  the prompt, and with or without thinking. We count its tokens and seconds, fit a
  cost formula, and compare it with Qwen3.5, Kev and JEV as decision models.
  Every agent finds about half the matches (recall 0.49 to 0.56) against Kev's
  0.80. The agents take 250 to 840 s per query against 30 s for Kev with
  articles packed together. Most of the agent's time (70 to 90%) goes to
  reading prompts, and a formula built from engine measurements alone predicts
  it within 8 to 11%. Even the best-case agent costs 1.2x the Qwen scan per
  article. The thinking agent's time includes a repeated read that a better
  harness would avoid (about a third of its time).
- **Not retried:** Kev scanning all of arXiv at 1M hit the 24-hour limit after
  running out of memory. The report's scale table uses the top-20K replay instead.
- **To do:** the CRUMB section and the final talk (Dec 8, 12 minutes plus
  questions); compile the report on Overleaf.
- **Not planned before Dec 9:** query rewriting, hosted Jev, corpora that change
  over time.

## Code

```
src/
  data.py, metrics.py   collections, queries, scoring
  runner.py             runs the scan, agent and other arms on a GPU
  arms/                 classify.py (scan), agent.py, listwise.py, ann.py, keyword.py
  kev_scan.py, jev_scan.py, rerank_scan.py   scans with other models
  *_compare.py, access_paths.py, crossover.py, baselines.py
                        analysis: replay saved scores, no GPU needed
  paper_figs.py         the recall-against-time figure (report and deck)
chtc/                   job files for the CHTC cluster (each .sub has a run_*.sh)
report/  paper/  docs/  results/
```

Every arm returns an `ArmResult` (the documents it picked, scores, timings,
counts), and `metrics.flatten()` turns it into one JSONL row.

### Test offline (no GPU, about ten seconds)

```bash
pip install numpy scikit-learn pandas matplotlib
python -m src.runner --dataset synthetic --arms classify,ann,hybrid,listwise \
    --model mock --embed-backend tfidf --corpus-sizes 500,1000 --batch-sizes 32 \
    --out /tmp/smoke.jsonl
```

Run this before every cluster job; it catches typos before a model loads.

### Run on CHTC

```bash
bash chtc/upload.sh        # copy the project to the access point
ssh chtc
cd ThinkFast-QueryFaster
condor_submit DATASET=20newsgroups ARMS=agent BATCHES=32 TAG=myrun GPU='H200$' LENGTH=short chtc/scan_vs_agent.sub
```

- Give each job its own `TAG`, or results overwrite each other.
- A queued job reads `src/` when it starts, so don't upload over a queued job.
- `GPU='H200$'` keeps timings comparable with the other runs.
- All submit options, and the problems we have hit, are in `CLAUDE.md`.

### Data

20 Newsgroups and NFCorpus download on first use. SYNERGY is built locally with
`python -m src.synergy_build` (needs network and a free `OPENALEX_API_KEY` in
`.env`); arXiv builds itself on first use into `data/arxiv/`. CRUMB is built
locally with `pip install tokenizers` and `python -m src.crumb_build` (about 2
minutes, downloads 1.9 GB) into `data/crumb/`. 20 Newsgroups is
loaded without headers, which would give the topic away.
