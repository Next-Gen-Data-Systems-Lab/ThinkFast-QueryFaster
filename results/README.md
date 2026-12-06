# Results

Git holds only the runs behind the main README, and only their small files (5 MB). The full set is 3.7 GB and is kept outside git; ask for a copy to rerun the analysis.

| Runs | What they are |
| --- | --- |
| `rec_r{1,2,3}_search{,_bm25,_vector,_both}_{off,on}` | The agent: shell, BM25, vector or both, reasoning off or on, three repeats |
| `rec_jev`, `rec_qwen` | The scans with JEV-9B and Qwen3.5-9B |
| `rec_classify_{off,on}` | The agent judging one article at a time |
| `practice2_jev`, `practice2_qwen` | Scans of the practice queries, used to choose the cut-off |
| `match_*` | The same number of requests at a time: 1, 12 and 32 |
| `ovh1_*` | Cost of recording passes (0.57%) |

| File | Tracked | Holds |
| --- | --- | --- |
| `<run>.settings.jsonl` | yes | Settings of the run |
| `<run>.runs.jsonl` | yes | One line per query: time, counts, engine timers |
| `<run>.jsonl` | yes, except six scans of 13 to 280 MB | Agent: its answer per query. Scan: `p_yes` per article |
| `<stage>.code-<hash>.tgz` | yes | The code the stage ran |
| `<run>.steps.jsonl` | no | Every step of every search |
| `<run>.passes.jsonl.gz` | no | Every forward pass, from `thinkfast/passes.py` |
