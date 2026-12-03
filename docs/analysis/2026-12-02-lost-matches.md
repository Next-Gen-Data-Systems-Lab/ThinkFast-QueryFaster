`python -m thinkfast.lost --agents rec_r1 rec_r2 rec_r3 --scan rec_jev --figure docs/figures/recall-lost.svg`

## How far each listed match got

| Setup | Thinking | recorded after body shown | recorded before any body shown | body shown, not recorded | only id or title shown | returned, never shown | never returned or shown | recorded, each repeat |
|---|---|---|---|---|---|---|---|---|
| Shell | on | 46.4% | 6.2% | 21.6% | 7.6% | 0.0% | 18.3% | 48.7 / 51.4 / 57.5 |
| Shell | off | 23.1% | 17.9% | 10.4% | 9.0% | 0.0% | 39.6% | 36.3 / 42.6 / 44.1 |
| BM25 | on | 36.4% | 20.7% | 15.4% | 9.0% | 3.0% | 15.5% | 57.8 / 57.5 / 56.0 |
| BM25 | off | 7.0% | 42.2% | 2.7% | 19.8% | 8.8% | 19.5% | 47.2 / 50.0 / 50.4 |
| Vector | on | 39.3% | 21.5% | 16.6% | 8.4% | 1.9% | 12.3% | 63.9 / 56.6 / 62.0 |
| Vector | off | 4.9% | 48.1% | 2.0% | 20.2% | 9.2% | 15.6% | 52.5 / 52.7 / 53.8 |
| Both | on | 34.5% | 22.0% | 14.6% | 14.2% | 2.9% | 11.7% | 57.1 / 55.3 / 57.1 |
| Both | off | 4.9% | 46.4% | 2.1% | 23.4% | 6.8% | 16.3% | 51.0 / 52.1 / 50.8 |

## Recall at the same number of answers (rec_jev)

At p_yes >= 0.5 the scan answers 37.5 articles per query (median 8, most 1,328).

| Setup | Thinking | Agent's answers per query | Agent | Scan, same number of answers |
|---|---|---|---|---|
| Shell | on | 8.6 | 52.5% | 51.8% |
| Shell | off | 10.8 | 41.0% | 50.2% |
| BM25 | on | 8.3 | 57.1% | 58.8% |
| BM25 | off | 17.2 | 49.2% | 64.9% |
| Vector | on | 9.1 | 60.8% | 61.0% |
| Vector | off | 17.3 | 53.0% | 68.2% |
| Both | on | 8.2 | 56.5% | 58.2% |
| Both | off | 17.2 | 51.3% | 66.3% |

## The scan's answers (rec_jev, p_yes >= 0.5) on returned articles

| Setup | Thinking | Agent | Scan on returned | Agent or scan on returned | Scan on returned, answers per query | Agent or scan on returned, answers per query |
|---|---|---|---|---|---|---|
| BM25 | on | 57.1% | 55.4% | 68.5% | 7.1 | 11.4 |
| BM25 | off | 49.2% | 60.7% | 68.6% | 8.3 | 21.0 |
| Vector | on | 60.8% | 56.0% | 72.1% | 7.2 | 12.2 |
| Vector | off | 53.0% | 61.6% | 72.0% | 9.8 | 21.8 |
| Both | on | 56.5% | 61.3% | 72.1% | 8.2 | 12.1 |
| Both | off | 51.3% | 64.0% | 71.5% | 8.6 | 21.0 |

