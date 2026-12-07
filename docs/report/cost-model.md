# Cost model (report section)

This section uses the notation and numbers of the README's cost model. It adds three things for the report:

- the fitted constants compared with the H200's hardware limits;
- the break-even collection size at each concurrency;
- the cost and recall of letting the agent search and JEV-9B judge.

Every number comes from `docs/analysis/2026-11-28-breakdown-tables.md` or `docs/analysis/2026-12-02-lost-matches.md`.

## The model

We charge each query the GPU time of the forward passes it took part in. A pass serves several requests at once, so its time is split between them: each takes an equal share of the pass's fixed cost, plus the cost it adds itself. This follows the rule StepSplit [StepSplit] uses to split a pass's energy, applied here to time. Cached input needs no pass and costs nothing; 93% of the reasoning agent's input tokens are served from the cache.

$$C_{\text{scan}} = N \cdot L \cdot g_{\text{scan}}$$

$$C_{\text{agent}} = T_{\text{in}} \cdot g_{\text{in}} + T_{\text{out}} \cdot \left( \frac{f}{n} + a + c \cdot K \right)$$

| Symbol | Meaning | Value (reasoning, 12 at a time) |
|---|---|---|
| $N$ | articles in the collection | 10,000 |
| $L$ | tokens in one scan prompt, mean | 839 |
| $g_{\text{scan}}$ | GPU time per scan input token | 30.5 µs |
| $T_{\text{in}}$ | input tokens the agent computes per query (cached excluded) | 92,988 |
| $g_{\text{in}}$ | GPU time per computed agent input token | 0.035 ms |
| $T_{\text{out}}$ | output tokens the agent writes per query | 20,957 |
| $f$ | fixed time of a pass | 5.0 ms (fitted) |
| $n$ | requests in a pass, mean | 11.1 |
| $a$ | time per request in a pass, apart from its context | 0.07 ms (fitted) |
| $c$ | time to read one token of cached context | 10 ns (fitted) |
| $K$ | context length when a token is written, mean | 43,500 |

The scan costs $10{,}000 \times 839 \times 30.5\ \mu s = 255$ GPU-s per query. Because $g_{\text{scan}}$ is the scan's own mean, this restates the measurement and doesn't test it. The agent costs $3.2$ GPU-s reading plus $20{,}957 \times 0.95$ ms $= 19.9$ GPU-s writing, 23.1 in total against 23.2 measured.

$f$, $a$ and $c$ are fitted by least squares to the duration of the agent's 4.1 million passes that only write. Constants fitted on one repeat predict another repeat's passes within 1.7 to 4.1% and its total within 2.1%. They also predict the cost of an output token at concurrencies the fit did not see: 0.60 ms against 0.603 measured at 32 at a time, and 5.44 against 5.80 alone (6% low).

## The constants against the hardware's limits

Each fitted constant has a lower limit set by the H200's specifications (4.8 TB/s memory bandwidth, 989 TFLOPS dense BF16) and the model's shapes. These limits, computed in `thinkfast/roofline.py`, show how close the engine comes to the hardware.

| Cost | Limit from the hardware | Fitted or measured | Share of the limit reached |
|---|---|---|---|
| Fixed cost of a pass ($f$): read 15.9 GB of weights | 3.31 ms | 4.76 to 5.33 ms over 12 runs | 66% |
| Context ($c$): read one token's cached keys and values | 6.83 ns | 9.0 to 10.3 ns over 12 runs | 68% |
| Scan input ($g_{\text{scan}}$), JEV-9B: arithmetic for one token | 14.0 µs | 30.5 µs | 46% |
| Scan input, Qwen3.5-9B | 14.0 µs | 24.1 µs | 58% |

Both of the agent's writing costs reach about two thirds of the memory bandwidth. What fills the remaining 1.7 ms of $f$ was not broken down; that needs a kernel profile. JEV-9B reaches less of the arithmetic limit than its base model. We attribute this to its adapter being served unmerged, but did not test it. At the base model's rate the scan would cost 203 GPU-s instead of 255.

## Why output dominates

$(f/n + a + cK) / g_{\text{in}} = 0.95 / 0.034 \approx 28$: an output token costs as much as 28 computed input tokens.

- Writing is limited by memory: each output token needs a pass, and each pass reads all the weights however little it produces.
- Reading is limited by arithmetic: thousands of input tokens share one read of the weights.

So output is 1.2% of the agent's tokens but 86% of its GPU time.

## Concurrency and the break-even size

Only $f/n$ depends on how many requests share a pass. Alone ($n = 1$), every output token pays the whole fixed cost, and the agent costs 135 GPU-s per query instead of 22.9. The scan fills its passes by itself, so it changes much less.

The scan's cost grows with $N$; the agent's, by assumption, does not. The two cost the same at

$$N^* = \frac{C_{\text{agent}}}{L \cdot g_{\text{scan}}}$$

| Requests at a time | Agent (BM25, reasoning), GPU-s per query | Scan (JEV-9B), ms per article | $N^*$, articles |
|---|---|---|---|
| 1 | 135.0 | 39.3 | 3,400 |
| 12 | 22.9 | 26.7 | 860 |
| 32 | 16.9 | 25.5 | 660 |

The agent is cheaper on our 10,000 articles at every concurrency. On a collection of a few hundred articles the scan would be cheaper. We measured only one collection size, so these break-even sizes are extrapolated.

## Letting the agent search and JEV-9B judge

The agent's searches return 71 to 132 articles per query. Applying the scan's answers to just those articles, and taking either the agent's or the scan's answers, recalls 68.5 to 72.1%, against 72.1% for the full scan. With reasoning this takes 11 to 12 answers per query.

By the model, judging the returned articles with JEV-9B costs $132 \times 25.5$ ms, between 1.8 and 3.4 GPU-s per query. That is about 10% on top of the agent's 21 to 26. The combined plan would recall about as much as the full scan for about a tenth of its GPU time. This is worked out from the scan's recorded answers and was not run as one system.

## Limits of the model

- **One GPU and one model.** The constants are fitted on an H200 with Qwen3.5-9B. On another GPU, $f$ and $c$ change with memory bandwidth and must be refitted.
- **One split rule.** In passes that both read and write, what the pass takes beyond its writers' cost goes to the readers. Sharing it equally instead would move about 1.4% of GPU time from reading to writing. No other rule was tried.
- **The embedding model was not instrumented.** Building the vector index took 189 to 190 s of wall time on an otherwise idle GPU, about 1.9 s per query over 100 queries. It is not charged.
- **The agent's cost is assumed not to grow with $N$.**
