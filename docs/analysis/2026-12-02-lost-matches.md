`python -m thinkfast.lost --agents rec_r1 rec_r2 rec_r3 --scans rec_jev rec_qwen --figure docs/figures/recall-lost.svg`

## How far each listed match got

| Setup | Thinking | recorded after body shown | recorded before any body shown | body shown, not recorded | only id or title shown | returned, never shown | never returned or shown | of which the id appeared only in outputs listing over 50 ids | recorded, each repeat |
|---|---|---|---|---|---|---|---|---|---|
| Shell | on | 46.4% | 6.2% | 21.6% | 7.6% | 0.0% | 18.3% | 2.6% | 48.7 / 51.4 / 57.5 |
| Shell | off | 23.1% | 17.9% | 10.4% | 9.0% | 0.0% | 39.6% | 4.0% | 36.3 / 42.6 / 44.1 |
| BM25 | on | 36.4% | 20.7% | 15.4% | 9.0% | 3.0% | 15.5% | 0.6% | 57.8 / 57.5 / 56.0 |
| BM25 | off | 7.0% | 42.2% | 2.7% | 19.8% | 8.8% | 19.5% | 0.2% | 47.2 / 50.0 / 50.4 |
| Vector | on | 39.3% | 21.5% | 16.6% | 8.4% | 1.9% | 12.3% | 0.6% | 63.9 / 56.6 / 62.0 |
| Vector | off | 4.9% | 48.1% | 2.0% | 20.2% | 9.2% | 15.6% | 0.4% | 52.5 / 52.7 / 53.8 |
| Both | on | 34.5% | 22.0% | 14.6% | 14.2% | 2.9% | 11.7% | 0.5% | 57.1 / 55.3 / 57.1 |
| Both | off | 4.9% | 46.4% | 2.1% | 23.4% | 6.8% | 16.3% | 0.2% | 51.0 / 52.1 / 50.8 |

## The scans' answers at p_yes >= 0.5

rec_jev: 37.5 articles per query (median 8, most 1,328); recall 72.1%
rec_qwen: 16.7 articles per query (median 8, most 304); recall 67.9%

## Recall at the same number of answers

Searches pooled over 3 repeats of 100 queries. Intervals: 95%, over queries, of the scan's recall minus the agent's.

| Setup | Thinking | Agent's answers per query | Searches with no answer | Agent | rec_jev | rec_jev minus agent, points | rec_qwen | rec_qwen minus agent, points |
|---|---|---|---|---|---|---|---|---|
| Shell | on | 8.6 | 45 | 52.5% | 51.8% | -0.8 (-4.3 to +2.8) | 52.7% | +0.2 (-2.7 to +3.1) |
| Shell | off | 10.8 | 51 | 41.0% | 50.2% | +9.1 (+5.6 to +12.7) | 51.3% | +10.3 (+7.1 to +13.5) |
| BM25 | on | 8.3 | 9 | 57.1% | 58.8% | +1.7 (-1.5 to +4.8) | 60.7% | +3.6 (+0.9 to +6.2) |
| BM25 | off | 17.2 | 4 | 49.2% | 64.9% | +15.7 (+11.4 to +20.0) | 67.7% | +18.5 (+14.4 to +22.5) |
| Vector | on | 9.1 | 10 | 60.8% | 61.0% | +0.2 (-3.9 to +4.2) | 62.7% | +1.9 (-1.6 to +5.4) |
| Vector | off | 17.3 | 1 | 53.0% | 68.2% | +15.2 (+10.2 to +20.2) | 71.1% | +18.1 (+13.6 to +22.7) |
| Both | on | 8.2 | 16 | 56.5% | 58.2% | +1.6 (-1.7 to +5.0) | 59.3% | +2.8 (-0.2 to +5.9) |
| Both | off | 17.2 | 7 | 51.3% | 66.3% | +15.0 (+10.3 to +19.8) | 68.3% | +17.0 (+12.5 to +21.5) |

## The same, counting only matches of grade 2

| Setup | Thinking | Agent | rec_jev | rec_qwen |
|---|---|---|---|---|
| Shell | on | 54.0% | 53.9% | 55.1% |
| Shell | off | 42.9% | 51.2% | 51.6% |
| BM25 | on | 59.8% | 60.9% | 63.2% |
| BM25 | off | 52.5% | 67.3% | 69.7% |
| Vector | on | 63.0% | 63.5% | 66.2% |
| Vector | off | 56.0% | 71.7% | 73.4% |
| Both | on | 58.3% | 59.6% | 60.8% |
| Both | off | 53.3% | 68.2% | 70.2% |

## The agent's answers beside rec_jev's

| Setup | Thinking | Listed matches the agent records and rec_jev rejects | rec_jev or agent | rec_jev on articles the searches returned | Agent, or scan on returned | Answers per query, agent or scan on returned | rec_jev alone, at that number of answers |
|---|---|---|---|---|---|---|---|
| Shell | on | 7.2% | 79.2% | 0.0% | 52.5% | 8.6 | 51.8% |
| Shell | off | 6.1% | 78.1% | 0.0% | 41.0% | 10.8 | 50.2% |
| BM25 | on | 7.6% | 79.7% | 55.4% | 68.5% | 11.4 | 68.5% |
| BM25 | off | 7.2% | 79.3% | 60.7% | 68.6% | 21.0 | 75.0% |
| Vector | on | 8.5% | 80.5% | 56.0% | 72.1% | 12.2 | 69.8% |
| Vector | off | 9.1% | 81.1% | 61.6% | 72.0% | 21.8 | 77.6% |
| Both | on | 7.6% | 79.7% | 61.3% | 72.1% | 12.1 | 71.2% |
| Both | off | 7.2% | 79.3% | 64.0% | 71.5% | 21.0 | 77.4% |

