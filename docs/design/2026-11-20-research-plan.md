# Research Plan: What an LLM Agent Costs Compared with a Decision Model

Status: draft, 2026-11-20. Nothing is built or run yet.

## 1. Question

Some queries need every matching article in a collection, for example "films set in France that are not comedies". To answer one, a system must give a yes or no for each article. Two kinds of system can do this:

- A **decision model** reads the article and the query once and returns the probability that the answer is yes. It writes no text.
- An **agent** is a general language model with access to a shell. It runs commands to read the article, may reason in writing, and then states its answer.

**Main question.** When an agent gives a yes or no for every article in a collection, where does its GPU time go, and how does its total compare with a decision model doing the same job?

It has four parts:

1. **Totals.** How long each system takes, how many of the true matches it finds (recall), and how many of its yes answers are correct (precision).
2. **Formula.** A formula for the agent's time, built from measurements taken inside the inference engine and checked on queries it was not built from.
3. **Best case.** The least an agent could cost per article according to that formula. This is calculated, not run.
4. **Speed ratio.** How many articles a decision model handles in the time the agent handles one.

## 2. Setup

| Item | Decision |
|---|---|
| Dataset | CRUMB: queries about films and books, each with a list of matching Wikipedia articles. |
| Collection | 10,000 full articles, the same for every system and every query. It holds every article that matches any query (1,120) plus 8,880 random articles. No article is shortened. |
| Queries | 100 for the final results. A separate 47 are used as practice queries for choosing settings. |
| Agent | Qwen3.5-9B. Each reply is one of two actions: run a shell command, or answer yes or no. The engine's structured outputs force every reply into one of these two forms; tool calling is not used. It is run twice: with the model's written reasoning ("thinking") off, and with it on. It has no search index. |
| Decision models | JEV-9B and Kev-9B. The answer is yes when the returned probability is above a cut-off chosen on the practice queries. |
| Reference | Plain Qwen3.5-9B used like a decision model: it reads once, returns a probability and writes nothing. |
| Engine and hardware | vLLM 0.33.0 on one H200 GPU, run on our own server so that we can measure inside it. Each system gets the whole GPU. |
| Cost | GPU-seconds: the seconds the GPU is occupied. Loading the model is not counted. |

## 3. How each system goes through the articles

- **Full coverage.** Every system answers for all 10,000 articles, for every query. No subset is used.
- **Agent.** Our program starts a new, short conversation for each article. It gives the agent the query and the location of one article file. Every reply is a JSON object in one of two forms: `{"action": "bash", "command": "..."}` or `{"action": "answer", "match": "yes" | "no"}`. Our program runs the command and returns its output as the next message, or records the answer. The answer is read from the `match` field; no free text is interpreted.
- **Decision model.** One request per article.
- **Limits on commands.** Commands have no administrator rights, cannot change the articles, have no internet access and are stopped after 10 seconds. Output longer than 8,000 tokens (word pieces, the unit a model reads and writes) is cut off with a note. Every command is recorded.
- **When the agent goes wrong.**
  - A failed command: the agent is shown the error and continues.
  - No answer after 6 steps: the conversation is started again once. If there is still no answer, the article counts as no.
  - All of the agent's attempts count toward its time.
  - Failures of the engine or the machine are retried and not counted, for any system.

## 4. What we measure

For every agent step (one reply from the model):

- **Waiting:** seconds before the engine starts on the request.
- **Reading:** seconds the model spends reading its input (the engine calls this prefill), and how many input tokens were new and how many were already stored from an earlier step (cached).
- **Writing:** seconds the model spends producing output (decode), and how many output tokens were reasoning and how many were the reply.
- **Commands:** seconds the shell commands took.

For each run as a whole: how often stored input was reused, and how often the engine had to pause a request and redo it because memory ran short.

For each decision-model request: waiting time, reading time and input tokens.

For quality: recall, precision and F1 (one score combining the two) for each query, against CRUMB's lists.

## 5. The formula

The agent's time for one article is the sum, over its steps, of waiting, reading, writing and a fixed cost per request, plus the time its commands took:

`time_agent = Σ over steps [ wait + a × new_input_tokens + a_c × cached_input_tokens + b × written_tokens + h ] + command_seconds`

`time_decision = a × input_tokens + h`

`time_best = a × article_tokens + b × fewest_written_tokens`

- `a`: seconds to read one new token. `a_c`: seconds to read one cached token. `b`: seconds to write one token. `h`: fixed seconds per request. All four are measured.
- **Check.** The four values are worked out from some queries and used to predict the time of the others. The formula passes if its typical (median) error is 25% or less.
- **Best case.** It assumes no waiting, no command time and no fixed cost, that cached tokens are free, that the article is read once, and that the agent writes only what one command and one answer need.
- **Speed ratio.** `time_agent ÷ time_decision`, measured with one request at a time, and with each system handling as many requests at once as is fastest for it.

## 6. Keeping the comparison fair

- All systems use the same GPU, engine version, numeric precision, article text and query wording.
- Prompts, cut-offs and engine settings are chosen on the 47 practice queries and fixed before the 100 final queries are run.
- The machine that runs the systems does not hold the lists of correct answers. Scoring is done afterwards.
- JEV-9B's server shortens inputs over 1,024 tokens by default. This limit is raised so that it reads whole articles.

## 7. Steps

1. **Build** the agent program, the two decision-model connections and the measurements inside the engine.
2. **Test run** on the GPU with one practice query.
3. **Practice stage:** settle prompts and cut-offs; measure time per article.
4. **Final run:** each system goes through all 10,000 articles for each of the 100 queries, once.
5. **Analysis:** fit and check the formula, break down the agent's time, calculate the best case.

## 8. Limitations

- One dataset, one model family, one GPU, one engine version and one collection size. The results may not carry over to others.
- CRUMB's lists of matches are incomplete. They come from Wikipedia categories, so an article that truly matches but lacks the category is not listed. Recall is counted on the listed matches and is not affected. Precision comes out lower than it really is for every system, because a correct yes on an unlisted match is counted as wrong. The formula does not depend on the lists.
- The agent is made to look at every article. The study says nothing about agents that first search for likely articles.

## References

1. JEV-9B model card. https://huggingface.co/autotrust/JEV-9B
2. Kev-9B repository and model card. https://github.com/jaredpalmer/kev
3. vLLM metrics documentation. https://docs.vllm.ai/en/latest/usage/metrics/
4. Killingback and Zamani, CRUMB. https://arxiv.org/html/2509.07253v1
