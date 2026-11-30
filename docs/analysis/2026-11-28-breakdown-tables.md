## GPU time per query, by what the agent is doing

| Setup | Thinking | GPU-s per query, as run | GPU-s per query, at full load | instructions | earlier conversation | own last reply | tool output | reasoning | action | discarded reply | after the last token | Requests per pass at full load | GPU idle at full load |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Shell | off | 9.0 (6.3-10.9) | 7.4 (5.7-8.9) | 0.1% | 4.1% | 2.9% | 9.4% | 0.0% | 35.1% | 48.0% | 0.4% | 8.1 | 0.4% |
| Shell | on | 27.3 (25.8-29.8) | 25.6 (24.7-26.7) | 0.0% | 1.9% | 0.6% | 12.1% | 66.5% | 14.5% | 4.2% | 0.2% | 11.1 | 0.1% |
| BM25 | off | 9.2 (4.0-15.9) | 4.2 (2.4-6.8) | 0.5% | 5.0% | 2.8% | 11.4% | 0.0% | 33.2% | 46.6% | 0.4% | 9.3 | 0.5% |
| BM25 | on | 26.3 (25.3-27.0) | 22.9 (21.0-24.3) | 0.1% | 2.5% | 0.5% | 11.1% | 71.1% | 12.2% | 2.3% | 0.2% | 11.1 | 0.2% |
| Vector | off | 6.8 (3.9-12.5) | 3.4 (1.8-6.1) | 0.5% | 6.1% | 3.1% | 10.7% | 0.0% | 34.9% | 44.2% | 0.5% | 10.2 | 0.6% |
| Vector | on | 26.2 (23.5-28.8) | 23.1 (22.6-24.0) | 0.1% | 2.4% | 0.6% | 10.4% | 70.9% | 12.6% | 2.8% | 0.2% | 11.3 | 0.2% |
| Both | off | 6.8 (2.0-15.5) | 3.4 (1.6-6.7) | 0.6% | 7.1% | 3.0% | 15.1% | 0.0% | 39.5% | 34.1% | 0.5% | 9.8 | 0.5% |
| Both | on | 24.2 (23.6-25.0) | 21.1 (20.4-22.0) | 0.1% | 2.6% | 0.6% | 10.7% | 71.0% | 12.8% | 2.1% | 0.2% | 11.1 | 0.2% |

## Discarded replies, each repeat

| Setup | Thinking | rec_r1 | rec_r2 | rec_r3 |
|---|---|---|---|---|
| Shell | off | 58.6% | 51.1% | 34.2% |
| Shell | on | 6.0% | 4.1% | 2.5% |
| BM25 | off | 30.0% | 68.3% | 41.7% |
| BM25 | on | 3.1% | 2.5% | 1.3% |
| Vector | off | 30.0% | 76.4% | 26.1% |
| Vector | on | 3.6% | 2.6% | 2.2% |
| Both | off | 11.1% | 72.6% | 18.6% |
| Both | on | 2.6% | 1.8% | 2.0% |

Thinking off: 304 of 26,087 replies discarded
Thinking on: 110 of 57,313 replies discarded

## Elapsed time per query, by what the agent is doing

| Setup | Thinking | Seconds per query | tools | server, before the first pass | reading its input | reasoning | action | discarded reply | held up by others' reading | rest |
|---|---|---|---|---|---|---|---|---|---|---|
| Shell | off | 81 (72-96) | 27.2% | 2.2% | 2.5% | 0.0% | 28.6% | 32.8% | 6.6% | 0.2% |
| Shell | on | 297 (287-309) | 5.2% | 1.6% | 1.7% | 62.4% | 14.7% | 4.0% | 10.4% | 0.1% |
| BM25 | off | 38 (27-48) | 22.7% | 2.1% | 3.5% | 0.0% | 34.6% | 28.8% | 7.9% | 0.3% |
| BM25 | on | 268 (247-281) | 6.5% | 1.5% | 1.7% | 67.2% | 12.0% | 2.3% | 8.6% | 0.1% |
| Vector | off | 30 (21-42) | 15.4% | 2.4% | 3.8% | 0.0% | 36.8% | 32.9% | 8.3% | 0.3% |
| Vector | on | 274 (266-285) | 5.1% | 1.5% | 1.6% | 68.5% | 12.4% | 2.5% | 8.3% | 0.1% |
| Both | off | 34 (19-50) | 23.4% | 2.7% | 4.0% | 0.0% | 35.6% | 24.7% | 9.2% | 0.3% |
| Both | on | 246 (236-262) | 6.7% | 1.4% | 1.7% | 67.7% | 12.4% | 2.1% | 7.9% | 0.1% |

## Three accounts of a search, over all setups

| Thinking, by tokens | cached | read | written |
|---|---|---|---|
| off | 88.0% | 10.5% | 1.5% |
| on | 93.4% | 5.4% | 1.2% |

| Thinking, by GPU time at full load | reading | reasoning | action | discarded reply | after the last token |
|---|---|---|---|---|---|
| off | 20.6% | 0.0% | 35.7% | 43.2% | 0.4% |
| on | 14.0% | 69.9% | 13.0% | 2.9% | 0.2% |

| Thinking, by elapsed time | tools | server, before the first pass | reading its input | reasoning | action | discarded reply | held up by others' reading | rest |
|---|---|---|---|---|---|---|---|---|
| off | 22.2% | 2.4% | 3.5% | 0.0% | 33.9% | 29.8% | 8.0% | 0.3% |
| on | 5.9% | 1.5% | 1.7% | 66.4% | 12.9% | 2.7% | 8.8% | 0.1% |

## What a token costs

| Activity | Tokens per query, thinking off | GPU ms per token at full load, thinking off | Elapsed ms per token, thinking off | Tokens per query, thinking on | GPU ms per token at full load, thinking on | Elapsed ms per token, thinking on |
|---|---|---|---|---|---|---|
| prompt, before the first pass | 272,680 |  | 0.0037 | 1,715,360 |  | 0.0024 |
| cached input, no pass | 247,296 | 0 |  | 1,622,373 | 0 |  |
| instructions | 463 | 0.031 | 0.112 | 587 | 0.026 | 0.109 |
| earlier conversation | 6,081 | 0.033 | 0.075 | 13,992 | 0.038 | 0.071 |
| own last reply | 3,734 | 0.036 | 0.059 | 3,385 | 0.041 | 0.079 |
| tool output | 15,107 | 0.029 | 0.044 | 75,024 | 0.034 | 0.044 |
| reasoning | 0 | 0.000 | 0.000 | 16,949 | 0.954 | 10.606 |
| action | 1,724 | 0.805 | 8.086 | 3,290 | 0.922 | 10.657 |
| discarded reply | 2,075 | 1.171 | 7.414 | 670 | 1.002 | 11.112 |
| after the last token | 21 | 0.760 | 0.000 | 48 | 0.881 | 0.000 |

## GPU time by tool, at full load

| Setup | Thinking | read what came back: bash | read what came back: search | read what came back: match | read what came back: sub-agent | read what came back: discarded reply | write: bash | write: search | write: match | write: sub-agent | write: finish | all work inside sub-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Shell | off | 9.4% | 0.0% | 0.0% | 0.0% | 0.0% | 31.5% | 0.0% | 3.4% | 0.0% | 0.2% | 1.4% |
| Shell | on | 12.1% | 0.0% | 0.0% | 0.0% | 0.0% | 13.2% | 0.0% | 1.1% | 0.0% | 0.1% | 5.3% |
| BM25 | off | 7.1% | 4.1% | 0.1% | 0.1% | 0.0% | 14.9% | 4.9% | 8.2% | 1.9% | 3.3% | 52.1% |
| BM25 | on | 10.1% | 1.0% | 0.0% | 0.0% | 0.0% | 9.0% | 1.1% | 1.1% | 0.3% | 0.7% | 28.0% |
| Vector | off | 4.7% | 5.7% | 0.1% | 0.0% | 0.0% | 17.6% | 6.0% | 9.7% | 0.7% | 1.0% | 39.5% |
| Vector | on | 9.5% | 0.9% | 0.0% | 0.0% | 0.0% | 10.0% | 0.9% | 1.1% | 0.1% | 0.4% | 13.9% |
| Both | off | 9.3% | 5.6% | 0.2% | 0.1% | 0.0% | 19.1% | 6.1% | 11.1% | 0.8% | 2.4% | 44.0% |
| Both | on | 9.4% | 1.2% | 0.0% | 0.0% | 0.0% | 9.4% | 1.4% | 1.1% | 0.3% | 0.7% | 26.1% |

## Agent against scan

| Run | GPU-s per query, as run | GPU-s per query, at full load | GPU ms per article | Tokens computed per query | Requests per pass | GPU idle at full load | Recall | Articles answered per query |
|---|---|---|---|---|---|---|---|---|
| rec_jev | 255.4 | 255.4 | 25.54 | 8,386,583 | 9.2 | 0.0% | 0.721 | 37.5 |
| rec_qwen | 202.9 | 202.9 | 20.29 | 8,416,359 | 9.2 | 0.0% | 0.679 | 16.7 |
| Shell off | 9.0 | 7.4 |  | 42,325 | 8.1 | 0.4% | 0.410 (0.363-0.441) | 10.8 |
| Shell on | 27.3 | 25.6 |  | 120,569 | 11.1 | 0.1% | 0.525 (0.487-0.575) | 8.6 |
| BM25 off | 9.2 | 4.2 |  | 27,803 | 9.3 | 0.5% | 0.492 (0.472-0.504) | 17.2 |
| BM25 on | 26.3 | 22.9 |  | 116,900 | 11.1 | 0.2% | 0.571 (0.560-0.578) | 8.3 |
| Vector off | 6.8 | 3.4 |  | 21,887 | 10.2 | 0.6% | 0.530 (0.525-0.538) | 17.3 |
| Vector on | 26.2 | 23.1 |  | 110,121 | 11.3 | 0.2% | 0.608 (0.566-0.639) | 9.1 |
| Both off | 6.8 | 3.4 |  | 24,803 | 9.8 | 0.5% | 0.513 (0.508-0.521) | 17.2 |
| Both on | 24.2 | 21.1 |  | 108,188 | 11.1 | 0.2% | 0.565 (0.553-0.571) | 8.2 |

## Scans at the cut-off that keeps 95% of the practice queries' matches

| Run | Cut-off | Recall | Articles answered per query |
|---|---|---|---|
| rec_jev | 0.1039 | 0.931 | 290 |
| rec_qwen | 0.0260 | 0.953 | 195 |

## The same number of requests at a time

| Run | Requests at a time | GPU-s per query | Requests per pass | Tokens per pass | GPU ms per pass | Elapsed s per query |
|---|---|---|---|---|---|---|
| match_c1_jev | 1 | 392.8 | 1.0 | 834 | 39.1 | 442 |
| match_c12_jev | 12 | 266.9 | 4.0 | 3,332 | 106.2 | 268 |
| rec_jev | 32 | 255.4 | 9.2 | 7,377 | 224.7 | 256 |
| rec_qwen | 32 | 202.9 | 9.2 | 7,386 | 178.0 | 203 |
| BM25 on, 1 run(s) | 1 | 135.0 (135.0-135.0) | 1.0 |  |  | 155 |
| BM25 on, 3 run(s) | 12 | 22.9 (21.0-24.3) | 11.1 |  |  | 268 |
| BM25 on, 1 run(s) | 32 | 16.9 (16.9-16.9) | 31.0 |  |  | 448 |

## The thinking agent's writing, by the requests at a time

| Setup | Requests at a time | Tokens written per query | GPU ms per written token at full load | Context per written token | GPU-s per query on reading | GPU-s per query, as run | GPU-s per query at full load, 95% interval of the mean over searches | A pass with one writing request: ms with no context | ns per context token |
|---|---|---|---|---|---|---|---|---|---|
| BM25 | 1 | 22,653 | 5.803 | 36,684 | 3.6 | 135.0 | 110.1-164.7 | 5.51 | 7.88 |
| BM25 | 12 | 21,690 | 0.905 | 38,433 | 3.2 | 26.3 | 20.4-25.5 | 5.48 | 7.46 |
| BM25 | 32 | 22,721 | 0.603 | 37,216 | 3.2 | 22.2 | 13.5-21.0 | 5.49 | 8.11 |

## A scan's passes, by the tokens in them

| Run | Tokens in the pass | Passes | Share of passes | Share of GPU time | GPU ms per pass, median | Launch ms, median, one request at a time | GPU microseconds per token |
|---|---|---|---|---|---|---|---|
| match_c1_jev | 1-256 | 15,675 | 31.2% | 14.1% | 17.6 | 16.3 | 103.8 |
| match_c1_jev | 257-512 | 13,044 | 26.0% | 14.0% | 20.5 | 16.6 | 56.7 |
| match_c1_jev | 513-1,024 | 9,901 | 19.7% | 25.4% | 50.4 | 49.3 | 69.4 |
| match_c1_jev | 1,025-2,048 | 6,880 | 13.7% | 19.0% | 52.2 | 50.2 | 38.2 |
| match_c1_jev | 2,049-4,096 | 3,325 | 6.6% | 14.9% | 84.4 | 51.2 | 31.7 |
| match_c1_jev | 4,097-8,192 | 1,385 | 2.8% | 12.7% | 170.3 | 52.6 | 30.4 |
| match_c12_jev | 1-256 | 259 | 2.1% | 0.3% | 17.0 |  | 96.1 |
| match_c12_jev | 257-512 | 478 | 3.8% | 0.8% | 21.6 |  | 55.3 |
| match_c12_jev | 513-1,024 | 1,140 | 9.1% | 4.1% | 47.7 |  | 61.8 |
| match_c12_jev | 1,025-2,048 | 2,706 | 21.5% | 11.1% | 53.8 |  | 35.4 |
| match_c12_jev | 2,049-4,096 | 4,050 | 32.2% | 28.1% | 90.7 |  | 31.3 |
| match_c12_jev | 4,097-8,192 | 3,933 | 31.3% | 55.6% | 183.9 |  | 30.2 |
| rec_jev | 1-256 | 17 | 0.0% | 0.0% | 16.1 |  | 127.9 |
| rec_jev | 257-512 | 109 | 0.1% | 0.0% | 23.5 |  | 52.7 |
| rec_jev | 513-1,024 | 54 | 0.0% | 0.0% | 45.4 |  | 58.4 |
| rec_jev | 1,025-2,048 | 520 | 0.5% | 0.1% | 60.1 |  | 34.9 |
| rec_jev | 2,049-4,096 | 4,979 | 4.4% | 2.0% | 106.1 |  | 31.7 |
| rec_jev | 4,097-8,192 | 108,004 | 95.0% | 97.8% | 241.2 |  | 30.4 |
| rec_qwen | 1-256 | 19 | 0.0% | 0.0% | 9.1 |  | 65.6 |
| rec_qwen | 257-512 | 110 | 0.1% | 0.0% | 17.4 |  | 40.9 |
| rec_qwen | 513-1,024 | 59 | 0.1% | 0.0% | 24.1 |  | 31.0 |
| rec_qwen | 1,025-2,048 | 507 | 0.4% | 0.1% | 45.4 |  | 26.5 |
| rec_qwen | 2,049-4,096 | 4,926 | 4.3% | 2.0% | 82.8 |  | 24.9 |
| rec_qwen | 4,097-8,192 | 108,325 | 95.1% | 97.9% | 191.3 |  | 24.1 |

match_c1_jev, passes of 2,049 tokens or more: 6.4 ms and 29.3 microseconds per token
match_c12_jev, passes of 2,049 tokens or more: 5.9 ms and 29.3 microseconds per token
rec_jev, passes of 2,049 tokens or more: 6.3 ms and 29.6 microseconds per token
rec_qwen, passes of 2,049 tokens or more: 3.5 ms and 23.6 microseconds per token

## One article at a time

| Thinking | GPU ms per article, as run | GPU ms per article, at full load | instructions | earlier conversation | own last reply | tool output | reasoning | action | discarded reply | after the last token | Requests per pass at full load | Tokens computed per article | Tokens written per article |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| off | 37.7 | 37.5 | 15.3% | 11.0% | 2.6% | 39.4% | 0.0% | 30.4% | 0.0% | 1.3% | 28.5 | 1,005 | 48 |
| on | 244.8 | 233.4 | 4.7% | 2.1% | 0.5% | 8.6% | 75.5% | 6.6% | 1.7% | 0.3% | 18.7 | 1,662 | 566 |

## Inside a pass

| Passes | GPU-s | prepare | forward | wait | logits | mask | sample |
|---|---|---|---|---|---|---|---|
| agent, passes only writing | 35209 | 0.9% | 90.6% | 0.0% | 6.0% | 0.1% | 2.4% |
| agent, passes with reading | 5573 | 4.4% | 94.3% | 0.1% | 0.8% | 0.0% | 0.4% |
| rec_jev | 25543 | 0.8% | 98.7% | 0.0% | 0.2% | 0.0% | 0.2% |
| rec_qwen | 20285 | 0.2% | 99.3% | 0.0% | 0.3% | 0.0% | 0.2% |

## The engine loop, microseconds per pass

| Passes | Number | schedule | launch | mask | sample | update |
|---|---|---|---|---|---|---|
| agent, passes only writing | 4,148,554 | 272 | 1,100 | 171 | 1,029 | 186 |
| agent, passes with reading | 84,304 | 597 | 47,371 | 445 | 1,103 | 293 |
| rec_jev | 113,683 | 885 | 214,738 | 1 | 6,466 | 407 |
| rec_qwen | 113,946 | 912 | 145,241 | 1 | 7,342 | 425 |

Building a reply-format mask: 84.0 microseconds per held token

## Passes that only write, by the requests in them

| Requests | Passes | GPU ms per pass | GPU ms per token | Context per request | Line through these passes: ms with no context | ns per token of the pass's context |
|---|---|---|---|---|---|---|
| 1 | 886,809 | 5.98 | 5.98 | 80,133 | 5.38 | 7.44 |
| 2 | 454,832 | 6.31 | 3.16 | 60,268 | 5.41 | 7.49 |
| 3 | 184,847 | 6.44 | 2.15 | 42,534 | 5.38 | 8.25 |
| 4 | 101,111 | 6.69 | 1.67 | 39,371 | 5.47 | 7.71 |
| 5 | 64,821 | 7.27 | 1.45 | 40,380 | 5.61 | 8.24 |
| 6 | 97,610 | 7.68 | 1.28 | 38,537 | 5.70 | 8.59 |
| 7 | 101,911 | 7.90 | 1.13 | 33,762 | 5.68 | 9.40 |
| 8 | 112,115 | 8.21 | 1.03 | 32,231 | 5.79 | 9.37 |
| 9 | 178,228 | 8.67 | 0.96 | 33,719 | 5.77 | 9.57 |
| 10 | 381,486 | 9.62 | 0.96 | 39,390 | 5.64 | 10.10 |
| 11 | 744,215 | 10.41 | 0.95 | 42,381 | 5.56 | 10.40 |
| 12 | 840,569 | 11.02 | 0.92 | 43,319 | 5.50 | 10.60 |

## What a written token's GPU time is made of, at full load

| Thinking | GPU ms per written token | share of the pass floor | per request | its own context | Context per written token |
|---|---|---|---|---|---|
| off | 1.004 | 0.558 (55.6%) | 0.078 (7.7%) | 0.368 (36.6%) | 38,304 |
| on | 0.950 | 0.456 (48.0%) | 0.073 (7.7%) | 0.421 (44.3%) | 43,521 |

## Replies

| Thinking | Requests per query | Tokens written per reply | Kept replies' tokens, median | Kept replies' tokens, 99% | Kept replies' tokens, 99.9% | Kept replies' tokens, longest |
|---|---|---|---|---|---|---|
| off | 21.7 | 176 | 39 | 596 | 2,004 | 6,651 |
| on | 47.8 | 439 | 323 | 1,884 | 6,141 | 8,108 |

## What the agent's index searches return

| Setup | Thinking | Recall of everything returned | Articles returned |
|---|---|---|---|
| BM25 | off | 0.791 | 134 |
| BM25 | on | 0.727 | 124 |
| Vector | off | 0.822 | 94 |
| Vector | on | 0.725 | 71 |
| Both | off | 0.829 | 124 |
| Both | on | 0.807 | 132 |

Listed matches per query: 8.31

## Hardware bounds and counts

Reading the weights once: 3.31 ms
Reading one context token's keys and values: 6.83 ns
Computing one read token: 13.99 microseconds
Reading the output-score weights once: 0.42 ms
Tokens whose arithmetic takes as long as reading the weights: 236
Agent runs: 4,232,858 passes with requests, 83,400 requests, 29,822,341 rows
rec_jev: 113,683 passes with requests, 1,000,000 requests
rec_qwen: 113,946 passes with requests, 1,000,000 requests

## Checks of the split

| Run | Setup | Fixed ms per pass | ms per writing request | ns per context token | Typical error on its own writing passes | Error with another repeat's constants | Reading share as run, fixed time on all / writers / readers |
|---|---|---|---|---|---|---|---|
| rec_r1 | Shell | 4.93 | 0.086 | 10.29 | 2.9% | rec_r2: 3.2%, total -1.4% | off 12.1% / 11.9% / 13.3%; on 13.7% / 13.7% / 14.4% |
| rec_r1 | BM25 | 5.18 | 0.064 | 9.81 | 2.3% | rec_r2: 2.4%, total -0.7% | off 14.9% / 14.6% / 17.0%; on 13.1% / 13.0% / 14.0% |
| rec_r1 | Vector | 5.13 | 0.061 | 9.62 | 1.4% | rec_r2: 4.1%, total -1.7% | off 14.8% / 14.5% / 16.9%; on 11.3% / 11.2% / 12.2% |
| rec_r1 | Both | 5.09 | 0.068 | 9.45 | 1.7% | rec_r2: 2.5%, total -1.1% | off 26.8% / 26.3% / 30.3%; on 11.6% / 11.5% / 12.5% |
| rec_r2 | Shell | 4.94 | 0.079 | 10.09 | 2.5% | rec_r3: 2.9%, total +1.1% | off 11.2% / 11.0% / 12.3%; on 14.8% / 14.8% / 15.5% |
| rec_r2 | BM25 | 5.20 | 0.085 | 9.01 | 1.6% | rec_r3: 2.2%, total +1.0% | off 5.5% / 5.4% / 6.0%; on 10.8% / 10.7% / 11.7% |
| rec_r2 | Vector | 4.76 | 0.091 | 9.68 | 2.1% | rec_r3: 4.1%, total +2.1% | off 5.4% / 5.3% / 5.9%; on 13.7% / 13.6% / 14.6% |
| rec_r2 | Both | 4.95 | 0.084 | 9.15 | 1.6% | rec_r3: 2.3%, total +1.5% | off 5.6% / 5.5% / 6.1%; on 13.1% / 13.0% / 14.1% |
| rec_r3 | Shell | 5.17 | 0.063 | 10.11 | 2.6% | rec_r1: 2.9%, total +0.2% | off 18.7% / 18.4% / 20.7%; on 12.7% / 12.7% / 13.4% |
| rec_r3 | BM25 | 5.33 | 0.066 | 9.24 | 1.6% | rec_r1: 2.9%, total -0.1% | off 9.3% / 9.1% / 10.4%; on 13.2% / 13.1% / 14.2% |
| rec_r3 | Vector | 5.10 | 0.063 | 9.77 | 1.8% | rec_r1: 1.7%, total -0.2% | off 11.6% / 11.4% / 13.3%; on 11.0% / 10.9% / 11.9% |
| rec_r3 | Both | 5.09 | 0.076 | 9.22 | 1.9% | rec_r1: 1.9%, total -0.1% | off 20.7% / 20.3% / 23.0%; on 11.7% / 11.6% / 12.7% |

