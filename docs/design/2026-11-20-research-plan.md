# Research Plan: Cost of an LLM Agent versus a Decision Model

## 1. Question

Some queries need every matching article in a collection. To answer one, a system must say yes or no for each article.

- A **decision model** reads the article and the query once and returns the probability of yes.
- An **agent** is a general language model that runs shell commands to read the article, then answers.

When an agent does this for every article, where does its GPU time go, and how does its total compare with a decision model?

1. **Totals.** Time, recall and precision of each system.
2. **Formula.** The agent's time as a formula built from engine measurements, checked on queries not used to build it.
3. **Best case.** The lowest agent cost per article under that formula. Calculated, not run.
4. **Speed ratio.** Articles a decision model handles while the agent handles one.

## 2. Setup

| Item | Decision |
|---|---|
| Dataset | CRUMB: film and book queries, each with a list of matching Wikipedia articles. |
| Collection | 10,000 whole articles, the same for every system and query: all 1,120 articles that match any query, plus 8,880 random ones. |
| Queries | 100 for results; 47 others for choosing settings. |
| Agent | Qwen3.5-9B, run with thinking off and with thinking on. |
| Decision models | JEV-9B and Kev-9B. The answer is yes when the probability is above a cut-off. |
| Reference | Qwen3.5-9B used as a decision model. |
| Engine, hardware | vLLM 0.33.0 on one H200, on our own server. |
| Cost | GPU-seconds, excluding model loading. |

## 3. Method

- Every system answers for all 10,000 articles, for every query.
- **Decision model:** one request per article.
- **Agent:** one conversation per article. It receives the query and the article's file path. Structured outputs force each reply into one of two forms:
  - `{"action": "bash", "command": "..."}`: the program runs the command and returns its output.
  - `{"action": "answer", "match": "yes" | "no"}`: the program records the answer.
- If the agent gives no answer in 6 steps, the conversation is restarted once; after that the article counts as no. All attempts count toward its time.

## 4. Measurements

Per agent step:

- **Waiting:** seconds before the engine starts.
- **Reading (prefill):** seconds; input tokens, split into new and cached.
- **Writing (decode):** seconds; output tokens, split into reasoning and reply.
- **Commands:** seconds.

Per decision-model request: waiting and reading seconds; input tokens.

Per query: recall and precision.

## 5. Formula

`time_agent = Σ over steps [ wait + a × new_input_tokens + a_c × cached_input_tokens + b × written_tokens + h ] + command_seconds`

`time_decision = a × input_tokens + h`

`time_best = a × article_tokens + b × fewest_written_tokens`

- `a`, `a_c`: seconds to read one new token, one cached token. `b`: seconds to write one token. `h`: fixed seconds per request.
- **Check:** the four values are fitted on some queries and used to predict the others. Median error must be 25% or less.
- **Speed ratio:** `time_agent ÷ time_decision`.

## 6. Limitations

- One dataset, model family, GPU, engine version and collection size.
- CRUMB's lists are incomplete, because they come from Wikipedia categories. Recall is unaffected; precision is understated for every system.
- The agent looks at every article. Nothing is claimed about agents that search first.
