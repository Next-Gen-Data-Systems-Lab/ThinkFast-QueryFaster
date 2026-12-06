# ThinkFast, QueryFaster

**Subtitle:** Characterizing the Cost–Recall Trade-offs of Agentic Search and Exhaustive Semantic Scans

**Authors:** Ayesha; Nabanita; Nida

[Reading copy of the manuscript, converted from its LaTeX source for review. Citations appear as [@key] and resolve to the reference list at the end. Each figure is given as its caption plus the values plotted in it. No keywords, CCS concepts, affiliations, acknowledgments, or appendices appear in the source.]

## Abstract

Large language models (LLMs) can answer questions that ask for every article in a collection that meets several conditions, such as every French comedy film released in the 1960s. An exhaustive scan asks a model to check every article, whereas a search agent searches, reads what it finds, and decides where to look next. The two plans give the GPU different work. A scan mostly processes input text, whereas an agent mostly generates tokens. We measure this difference inside the vLLM engine on 100 CRUMB queries over 10,000 Wikipedia articles. A full scan with the JEV-9B decision model finds 72.1% of the listed matches and uses 25,543 GPU-seconds. An agent with vector search finds 59.6% at about one-tenth of that cost. The scan's lead comes from returning more answers, since at the agent's answer count it finds 62.3%. Inside the engine, 66--74% of the agent's GPU time goes to writing reasoning, whereas its shell commands and index searches use almost no GPU time. A simple model of the engine's passes, with a cost per pass, per written token, and per context token, explains why agents with different tools use similar GPU time. Finally, grouping queries that share articles lets the prefix cache cut scan GPU time by a factor of three on a 1,000-article sample.

# 1 Introduction

Many questions over a text collection ask for every item that meets a set of conditions, such as every French comedy film released in the 1960s. Keyword search handles such questions poorly, because an article about a French drama or an Italian comedy shares most of its words with a true match. Large language models (LLMs) can check the conditions directly on article text, and recent data systems expose this check as a filter over a collection [@lotus; @palimpzest; @abacus]. Every check, however, runs a model with billions of parameters on a GPU, so the cost of answering such a question depends on how much work the plan gives the model.

One plan is a *search agent*, an LLM that searches the collection, reads some of the results, and decides where to look next [@dci]. This autonomy has a cost. At each step the model processes its accumulated conversation, a phase called *prefill*, and then writes its next action one token at a time, a phase called *decoding* that is limited by how fast the GPU can read memory [@splitwise]. Reasoning models also write intermediate reasoning before each action. Steps run in sequence because each depends on the last. Batching and caching make each step cheaper, but they cannot shorten this chain [@vllm; @sglang]. An agent also reads only what its searches return, so it cannot guarantee that it finds every match.

Decision models offer an alternative. TypeSafe's System One API and open models such as Laya, Kev, and JEV-9B answer a yes-or-no question about a document with a probability instead of text [@systemone; @laya; @kev; @jev]. Such a model can check every document in an *exhaustive scan*. Each check processes the document once and decodes nothing, and independent checks batch naturally, so a scan does not rely on a search to find the matches. Its cost, however, grows with the size of the collection.

In this work we ask when scanning with a decision model beats agentic search on cost and recall, for queries that need every matching document. Semantic query processors such as LOTUS, Palimpzest, and Abacus estimate cost from model calls and tokens [@lotus; @palimpzest; @abacus], and serving systems such as Orca, vLLM, and Sarathi-Serve study how batching, prefill, and decoding share a GPU [@orca; @vllm; @sarathi]. Neither answers the question, because the two plans give the GPU different kinds of work. We therefore run both plans on the same questions and trace their cost inside the inference engine. We run 100 find-all queries from the CRUMB benchmark over 10,000 Wikipedia articles on one H200 GPU [@crumb]. We compare full scans with four search agents that differ only in their search tools. We time every step the vLLM engine runs on the GPU, record every action of every agent, and ask three research questions.

**RQ1.** Where does the time of a scan and of an agent go inside the inference engine, and how do an agent's search tools change it? (Sections 4 and 5)

**RQ2.** How do grouping queries and prefix caching change the cost of the same work? (Section 6)

**RQ3.** How do the plans compare in GPU time and recall? (Section 7)

This is a measurement study, and we do not propose a new system. Section 2 states the problem, Section 3 describes the workload and the plans, and Section 8 summarizes the answers to the three questions.

# 2 Problem Statement

Given a collection $D$ of $N$ articles and a natural-language query $q$, the goal is to return every article in $D$ that meets the conditions of $q$. We measure quality as recall against the articles the benchmark lists as matches. We measure cost as the GPU time a plan uses and, for agents, as the elapsed time of a search, and we break both down by what the inference engine is doing.

We compare two plans. A *search agent* answers $q$ through a sequence of steps. At each step, the model prefills its conversation, decodes its next reasoning and action, and runs a tool, such as a shell command or an index search, whose output joins the conversation. Steps run in sequence because each depends on the one before, and the conversation grows as the agent reads more. An agent can skip most of the collection and can reword $q$ to make its searches more precise. Its cost, however, depends on how many steps it takes, how many tokens it writes, and how long its conversation grows, and its recall is limited to what its searches return.

An *exhaustive scan* checks $q$ against every article in $D$, with one prefill per article and no decoding. The checks are independent, so they batch efficiently. Because a scan examines every article, retrieval does not limit its recall, but its cost grows linearly with $N$.

# 3 Experimental Methodology

## 3.1 Queries and Articles

We use CRUMB, a benchmark of eight retrieval tasks whose queries each have several conditions [@crumb]. We take its set-operations task, Set-Ops, which is built on QUEST and whose queries combine conditions with operations such as AND and NOT [@quest]. For example, one query asks for animated films from the 1940s that are not American, so a system must check how the conditions apply together. Set-Ops has 423 queries over 325,505 Wikipedia articles. We use its whole-article version, because each article fits together with its query in the scoring models' context windows, so a model can score a whole article in a single request.

We report results on 100 film and book queries from CRUMB's evaluation set. We build one collection of 10,000 whole articles and use it for every plan and query. It contains all 819 articles listed as matches for these queries. The rest are other Wikipedia articles from the benchmark, most of them drawn at random from articles that are not listed matches of any CRUMB query. The collection is large enough that a scan is costly, yet small enough that we can run a full scan for every query. As a result, every plan can reach every listed answer, and the collection holds more known matches than a random sample of the same size would.

## 3.2 Search Plans

A *search plan* is a procedure that takes a question and returns a set of articles. Table 1 lists the plans we evaluate on the full collection, and each run applies one plan to all 100 queries.

#### Full scans.

We run one scan with JEV-9B and one with Qwen3.5-9B. For each query, a scan sends the full text of every article with the question, and it returns every article whose probability of a match is at least 0.5 (Section 4.1). JEV-9B is a decision model that adds a small set of weights trained for yes-or-no decisions and calibration settings for its answer scores [@jev]. Qwen3.5-9B is a general-purpose model that we use with its original weights [@qwen35].

#### Search agents.

A search agent answers a question through a conversation with its tools. All agents use Qwen3.5-9B with reasoning enabled, so the model writes out its reasoning before each action. The collection appears to the agent as a directory of read-only text files, one per article, with the title on the first line. Every reply must be one of five actions, which the server enforces with structured output. The agent can run a shell command, search an index, record articles as matches, hand a task to a sub-agent, or finish. The shell provides the standard Unix tools, such as `grep` or `rg` to find lines that contain a pattern, `cat` to read a whole article, and `head` to read its opening lines. A search ends when the agent finishes, after 250 replies including those of its sub-agents, or when its conversation reaches 220,000 tokens. It returns every article the agent recorded, so an early stop keeps the matches found so far.

The four agents differ only in their search action (Table 1). The Shell agent has no search action and must find candidates with shell commands alone. The BM25 agent can query a keyword index, which ranks articles by the words they share with the search text and gives more weight to rare words [@robertson; @bm25s]. The Vector agent can instead query a similarity index. An embedding model, Qwen3-Embedding-8B, maps each article and each search text to a vector, and the index ranks articles by the cosine similarity of these vectors [@qwenembed; @dpr]. An article can therefore rank highly without sharing the query's exact words. The Both agent can query either index. Each index holds one entry per whole article. In every search call the agent writes its own search text and chooses how many results, $k$, it wants. The tool saves the $k$ results to a file.

  Plan           How it checks or finds articles
  -------------- ---------------------------------
  JEV scan       JEV-9B checks every article
  Qwen scan      Qwen3.5-9B checks every article
  Shell agent    Command-line tools
  BM25 agent     Shell and keyword search
  Vector agent   Shell and similarity search
  Both agent     Shell and both indexes

  : Table 1. Search plans evaluated on all 100 queries. The separate caching study uses the same queries on a fixed sample of articles.

## 3.3 Running and Measuring the Experiments

#### Model.

The agents and the Qwen scan use Qwen3.5-9B with its published weights [@qwen35]. We serve only its language model, which has 7.9 billion parameters in 32 layers with a hidden width of 4,096. The weights are stored as 16-bit floating-point numbers without quantization and occupy 14.8 GiB of GPU memory. The model accepts up to 262,144 tokens, which leaves room for a reply after a conversation reaches our limit of 220,000. JEV-9B is built on the same language model, so it has the same size and shape. When the agents reason, they sample with the settings that the model card recommends, a temperature of 1.0, a top-$p$ of 0.95, and a top-$k$ of 20.

#### Engine and hardware.

We run each plan on one NVIDIA H200 with 140 GiB of memory [@h200]. We serve the models with vLLM 0.33.0, an open-source inference engine [@vllm]. vLLM batches continuously. Each time it runs the model, a step we call a *pass*, it combines tokens from all requests in progress, up to 8,192 tokens. It also keeps a prefix cache of the work done on earlier prompts, which we turn on. We give the agents' language model 78% of the GPU's memory, and its cache then holds 2.78 million tokens, enough for 12 conversations at the limit. Agents with vector search use a second vLLM server for the embedding model, with 15% of the memory.

#### Batch sizes.

The client decides how many requests are in progress, and the engine forms each batch from them. The full scans process one question at a time and keep up to 32 article requests in flight. The engine's limit of 8,192 tokens per pass then sets the batch, so a scan pass holds about 7,400 tokens, or roughly 9 articles. The agents run up to 12 searches concurrently. Each search has one request in progress at a time, so a pass serves at most 12 requests, and the pass in which an agent writes a token serves 10 to 11 requests on average. Each agent reply is capped at 8,192 tokens, and 2 of the 400 searches reach the 250-reply limit.

Our main cost measure is the total language-model GPU time for the 100 questions. We time every pass inside the engine with CUDA events and count each pass once, even when it serves several searches. When we attribute a pass to the requests in it, each request takes an equal share of the pass's fixed cost, a request that writes a token adds its own cost, and the requests that read input share the rest in proportion to their tokens. Elapsed latency is a different quantity, since it also includes tool execution and time spent waiting for the GPU. Section 5.3 reports the elapsed time of the tools. We report the GPU cost of building and querying the vector index separately.

Recall is the fraction of a query's listed matches that a plan returns, averaged over queries with equal weight, and we also report the mean number of answers per query. QUEST derives possible matches from Wikipedia categories and checks the relevance of selected articles [@quest]. These judgments cover only part of the collection for each query, so counting every unlisted answer as wrong would underestimate precision [@buckley]. We therefore report recall on listed matches and leave the relevance of unlisted answers open.

# 4 The Cost of a Scan

## 4.1 How a Scan Works

Each scan request gives the model one article and the question, and the model returns the probability that the article matches. JEV-9B outputs this probability directly. Its prompt gives the article, the question, and the two options `false` and `true`, and the request allows only these two tokens as the first token of the reply. JEV then adds a learned bias to the log-probability of each option and divides it by a calibrated temperature, and a softmax over the two values gives the calibrated probability of true [@jev]. For Qwen3.5-9B, we use vLLM's decision interface. It builds a prompt from the article and the question with the two options labelled yes and no, and it instructs the model to answer with one label. It then reads the log-probabilities of the two label tokens at the first token of the reply, and a softmax over these two values gives the probability of yes [@vllmdecisions]. Both scans return an article when this probability is at least 0.5.

Neither model writes a reply, so a scan request is pure prefill, and its cost does not depend on the answer. The 0.5 cutoff decides which articles become answers but does not change the work.

Both scans check the same 10,000 articles for every query. Across all 100 queries, JEV-9B finds 72.1% of the listed matches for 25,543 GPU-seconds, and Qwen3.5-9B finds 67.9% for 20,285.

## 4.2 A Cost Model for Full Scans

We now build a simple formula for the GPU time of a scan, so that we can see what drives it. The formula follows from how the server runs the model. The server does not run the model once per article. It packs the tokens of many articles into one batch and runs the model once over the whole batch in one pass. A scan for one query takes about 1,140 passes.

Every pass costs time in two ways. The first is a fixed cost that does not depend on how many tokens the pass holds. To run the model at all, the GPU must read all of the model's weights from memory and launch the same sequence of steps, whether the batch holds ten tokens or thousands. The second is a cost for each token, because every token in the batch needs its own arithmetic in every layer of the model. A pass with more tokens therefore takes longer, but it shares its fixed cost among more tokens.

Some prompt tokens need no work at all. The server's *prefix cache* stores the work it has already done for the beginning of earlier prompts. When a new prompt starts with the same text, the server reuses this stored work and computes only the remaining tokens. We therefore count *computed tokens*, the tokens the GPU actually processes, which can be far fewer than the tokens sent. A prompt of $L$ tokens whose first $H$ tokens are already in the cache adds only $L-H$ computed tokens. Within one query each article appears only once, so a full scan that runs one query at a time finds nothing to reuse, and the cache supplies none of its tokens. Section 6 shows how grouping queries lets the cache remove most of this work.

These two costs give our model. For a query $q$, we estimate the GPU time of a scan as

$$ \widehat C_{s}(q) = f_s\, P_s(q) + \alpha_s\, U_s(q) . \qquad (\text{Equation 1}) $$

The first term is the fixed cost, where $f_s$ is the fixed time of one pass and $P_s(q)$ is the number of passes for the query. The second term is the token cost, where $\alpha_s$ is the time to compute one token and $U_s(q)$ is the number of computed tokens for the query. The subscript $s$ stands for the model and its server settings, because each model and setting has its own fixed and per-token times. Earlier work derives hardware limits on such coefficients from a model's size and a GPU's memory bandwidth and arithmetic rate, and we refer the reader to it [@roofline; @genz; @life; @quail].

For a full scan, the number of computed tokens follows directly from the collection. Every query checks all 10,000 articles, and a JEV prompt averages 839 tokens, so each query computes about 8.4 million tokens. Both scans compute about this many tokens in roughly 1,140 passes per query. Qwen averages 24.1 $\mu$s per computed token and JEV 30.5 $\mu$s, so the JEV deployment uses about 26% more GPU time for nearly the same input. JEV-9B's decision weights are served as an adapter that is kept separate from the base weights, which adds work to every adapted layer in every pass. This is the likely cause of the difference, but we did not test a version with the adapter merged into the weights.

The fixed cost makes small passes wasteful. In the JEV scan, passes with 513--1,024 tokens cost about 58 $\mu$s per token, whereas passes with 4,097--8,192 tokens cost about 30 $\mu$s, because a full pass spreads its fixed cost over many more tokens. A scan is therefore cheapest per token when its passes are full.

*Takeaway.* A scan's GPU time is set by the number of input tokens it computes. The threshold and the number of answers do not change it.

# 5 How Search Agents Spend Their Time

A scan does one kind of work, which is reading articles. An agent alternates between reading tool output and writing its next action, and its tools decide what it reads. This section follows one search, compares how the four agents use their tools, measures how long the tools themselves take, and shows where the agents' GPU time goes. It then builds a cost model that explains why the four agents' totals are close.

## 5.1 An Example Search

Consider the Both agent on the query "1947 fiction novels that are set in Los Angeles," for which the benchmark lists one match. The agent starts by listing a few files to see how articles are named. It then searches the BM25 index for "1947 fiction novels Los Angeles" and asks for 30 results. It then reads the opening lines of several candidates with `head`. In its fourth reply it records *In a Lonely Place*, the listed match. The agent does not stop there, because it has no way of knowing how many matches exist. It reads more candidates, runs a second BM25 search and a vector search with reworded text, and finally uses `grep` to scan the whole collection for "1947" and "Los Angeles." It finishes after 24 replies.

Two features of this search matter for cost. First, most replies go into checking that nothing was missed. The agent found the listed match in four replies but kept searching for twenty more. Second, the conversation grows with every step. Each tool output is appended to the conversation, which grows from 379 tokens at the first reply to 47,001 at the last. As Section 5.5 explains, the model must take the whole conversation into account for every token it writes.

## 5.2 How the Tools Change the Search

Table 2 summarizes how the four agents search. All four take a similar number of steps, between 38 and 50 replies per query, but they spend these steps differently.

Without an index, the Shell agent has to find candidates by matching text patterns. Of its shell commands, 58% are `grep` searches, which often run over all 10,000 files, and only 12% open a whole article with `cat`. An index changes this routine. The indexed agents issue 4 to 7 index searches per query and ask for 39 to 46 results each time. They then read the articles the index suggests, so `cat` rises to 28--38% of their commands and `grep` falls to 32--34%. The Both agent prefers keywords and uses BM25 for 74% of its searches. The indexed agents also hand work to sub-agents more often, in 9--18% of queries compared with 2% for the Shell agent.

The tools change what an agent reads much more than how much it writes. Every agent writes about 18,000 to 22,000 tokens per query, and 80--86% of these tokens are reasoning rather than commands. The length of the conversation, in contrast, differs considerably. An index search adds only a short list of titles to the conversation, whereas a `grep` over the collection returns every matching line. As a result, the Shell agent's conversations end at 85,000 tokens, compared with 54,000 to 67,000 for the indexed agents. Section 5.5 shows how this difference in length changes where each agent's GPU time goes.

The indexes also change what the agents find. Figure 1 shows that adding vector search raises recall from 48.7% for the Shell agent to 59.6%, whereas BM25 alone reaches 53.1%.

                                           Shell   BM25   Vector   Both
  -------------------------------------- ------- ------ -------- ------
  Shell commands                            34.7   38.2     34.4   37.3
  Index searches                              --    7.1      4.5    7.3
  Tokens written (thousands)                18.3   21.0     21.1   21.8
  Final conversation (thousand tokens)      84.6   53.6     67.4   53.8

  : Table 2. How the four agents search. Values are per query.

**Figure 1.** A search index raises recall, while GPU time stays similar. Panel (a) shows GPU-seconds per query and panel (b) recall for each agent.

[Figure 1 content, values as plotted: Shell 25.8 GPU-seconds and 48.7 percent recall, BM25 27.0 and 53.1, Vector 25.1 and 59.6, Both 24.0 and 59.6.]

## 5.3 How Long the Search Tools Take

                                             Shell    BM25   Vector    Both
  ---------------------------------------- ------- ------- -------- -------
  Language model (reasoning and replies)     274.7   230.2    254.5   237.2
  Shell commands                              12.3    26.9      8.7    14.5
  BM25 searches                                 --   0.011       --   0.008
  Vector searches                               --      --    0.099   0.043
  Total                                      287.0   257.1    263.3   251.8

  : Table 3. Where the elapsed time of a search goes, in seconds per query. The language-model row is elapsed time while 12 searches share the GPU, so it is much larger than the GPU time charged to one search.

Before turning to the GPU, we measure how long the search tools themselves take. We time every shell command and every index search from the moment the agent issues it until its output is ready, while 12 searches share the machine. Table 3 shows that the tools account for little of a search. Answering one query takes 252 to 287 seconds, and for 90--97% of that time the agent is waiting for a model reply.

#### Shell commands.

Shell commands take 9 to 27 seconds per query, which is 3--10% of the elapsed time. Most commands are fast. Reading one article with `cat` or `head` takes about 12 ms, and a `grep`, which often covers all 10,000 files, takes about 50 ms. Most of the shell time comes from a few slow commands instead. These are loops that start several processes for every file, such as a `for` loop that runs `head` and `grep` on each of the 10,000 articles. Commands that run for a second or longer are only 2--5% of all commands, but they take 83--93% of the shell time. The BM25 agent writes the most such loops, so it spends the most time in the shell.

#### Index searches.

An index search takes milliseconds. A BM25 search takes 1.6 ms on the CPU. A vector search takes 22 ms, because it first sends the search text to the embedding model, which runs on the GPU for about 5 ms. With 4 to 7 searches per query, index search adds at most 0.1 seconds to a query.

Each index is built once, before the first query. Building the BM25 index takes 2.6 seconds on the CPU. Building the vector index means embedding all 10,000 articles, which takes 196 seconds and keeps the GPU busy for 190 of them, or 1.9 GPU-seconds per query when shared over the 100 queries. Embedding the search texts adds about 0.02 GPU-seconds per query. These are the only GPU costs of the tools, since shell commands and BM25 search run entirely on the CPU, and we report them separately from the language-model GPU time.

The tools' own running time therefore adds little to an agent's cost. The tools change the cost mainly through their output, which joins the conversation and which the model must take into account in every later reply. Sections 5.4 and 5.5 measure this effect on the GPU.

## 5.4 Where an Agent's GPU Time Goes

**Figure 2.** Writing reasoning takes most of an agent's GPU time. GPU-seconds of one search, split by what the model is doing. Other covers replies cut at the length limit and work after a reply's last token.

[Figure 2 content, values as plotted: Reasoning takes 16.9 to 18.7 of 24.0 to 27.0 GPU-seconds per search, writing the action 2.9 to 4.1, and reading input 3.3 to 3.8.]

Figure 2 splits the GPU time of one search by what the model is doing. Writing dominates. Decoding takes about 86% of each agent's GPU time, and writing reasoning alone takes 66--74%. The rest of the decoding is the action and the small part labelled Other. Reading input, which is the prefill, takes the remaining 14%. Every reply resends the whole conversation, but the server does not read it again. Its prefix cache keeps the work already done on the earlier conversation, so the model reads only the text added since the previous reply, which is mostly the latest tool output. It also rereads a short stretch before that text, because the cache resumes only at fixed block boundaries. The cache supplies 94--95% of prompt tokens, so an agent and its sub-agents compute only 86,000 to 97,000 input tokens per query, about 1% of the 8.4 million that a scan computes.

## 5.5 A Cost Model for an Agent

Most of an agent's GPU time goes to decoding, which stresses the GPU differently from prefill. To generate one token, the model must read all of its weights and the stored state of every earlier token in the conversation, which we call its *context*. Generating a single token involves little arithmetic, so a decoding pass is limited by memory traffic rather than by computation [@splitwise; @roofline]. Two consequences follow. First, several requests can generate a token in the same pass and share the cost of reading the weights [@orca; @vllm]. Second, a longer conversation adds context that must be read again for every new token. The number of tokens an agent writes and the length of its conversations can therefore change GPU time independently.

We capture both effects with a model of passes that only generate tokens. Let $n_p$ count the requests generating a token in pass $p$, and let $K_{pi}$ count the context tokens of request $i$ in that pass. We estimate the duration of the pass as

$$ \widehat t_p=f_d+a_dn_p+c_d\sum_{i=1}^{n_p}K_{pi}. \qquad (\text{Equation 2}) $$

The pass pays a fixed cost $f_d$, each generating request adds $a_d$, and each context token adds $c_d$. These three coefficients belong to the deployment and not to the agent. They depend on the model, the GPU, and the server's settings, so each deployment has its own values. The work cited in Section 4 gives their hardware limits. The form of the equation does not depend on these values, and it already shows how decoding behaves. A pass pays $f_d$ once, however many requests generate a token in it, so a pass that serves more requests spreads its fixed cost over more tokens. This is why batching makes decoding cheap per token. The context term works against this saving once conversations grow long. A request pays $c_d$ for every context token each time it writes a token, and its context grows with every tool output the agent reads.

To estimate the GPU time of a whole query, we add a charge for input to this decoding model. We charge $g_p$ per newly computed input token, a rate that also belongs to the deployment, and add the decoding charges of Equation 2 for every token the agent writes. Each generating request pays an equal share of its pass's fixed cost. Some passes both process input and generate tokens; in those passes we divide the fixed cost among all requests and approximate the remaining input work with the per-token charge.

Formally, let $U_q$ count the newly computed input tokens of query $q$, and let $\mathcal D_q$ contain the tokens written for it, including those written by sub-agents. Token $i$ is generated with $K_i$ context tokens in a pass serving $n_i$ requests. The vector index costs $I$ GPU-seconds to build and serves $Q$ queries, and GPU embedding call $j$ costs $E_{qj}$. Our estimate for an agent is

$$ \widehat C_{a}(q)=g_p U_q+
 \sum_{i\in\mathcal D_q}
 \left(\frac{f_d}{n_i}+a_d+c_dK_i\right)
 +\sum_j E_{qj}+\frac{I}{Q}. \qquad (\text{Equation 3}) $$

Each term corresponds to something the agent does. The input term grows with the new text the agent reads, such as tool outputs and sub-agent reports. The fixed-share term depends on how many searches share the GPU while the agent writes. The per-request term counts the tokens the agent writes, and the context term weights each of those tokens by the length of the conversation behind it. The last two terms charge the vector index. They are the cost of embedding each search text and the one-time cost of building the index, shared among the queries it serves. We report these index costs separately from the language-model terms (Section 5.3).

#### What the model shows.

The model explains why the four agents end up with similar GPU time, and it does so without any value for its coefficients. In Equation 3, each coefficient multiplies a quantity that we count directly in every run. The fixed cost $f_d$ multiplies $\sum_i 1/n_i$, the number of passes that an agent pays for in full. The context cost $c_d$ multiplies $\sum_i K_i$, the context tokens read for all the tokens it writes. An agent's cost therefore depends on how many tokens it writes, on how many requests share the pass behind each of those tokens, and on how long the conversation behind each of them is.

These counts show how the tools trade one cost for another. The Shell agent writes the fewest tokens, 18,300 per query, but each of them is generated against 61,000 tokens of context, compared with 35,000 to 44,000 for the indexed agents. The indexed agents therefore read 18--32% fewer context tokens in total. They give this saving back in fixed cost. The Shell agent pays for the equivalent of 1,878 full passes per query and the indexed agents for 2,322 to 2,889, which is 24--54% more. They write 15--19% more tokens and, for the BM25 and Both agents, generate more of them in passes shared by fewer requests. This is consistent with their shell time, the longest of the four agents (Table 3), because a search that waits for a command takes no part in the passes and leaves their fixed cost to fewer requests. One term falls and the other rises, and the four agents' measured GPU time ranges only from 24.0 to 27.0 seconds per query.

*Takeaway.* An agent's GPU time is mostly decoding, and it is driven by how often the GPU runs a pass for the agent and by how long its conversations grow. Search tools change the balance between these two costs. A compact list of results keeps conversations short and cuts the context cost by 18--32%, but the indexed agents write more and pay more fixed cost, so their total GPU time stays close to the Shell agent's.

# 6 The Effect of Grouping and Caching

The two plans have used the prefix cache very differently so far. The agents take 94--95% of their prompt tokens from it, whereas the full scans take none. This section asks whether a scan can use the cache as well, and shows that it can when several queries are answered together.

**Figure 3.** Grouping queries that share articles cuts scan GPU time threefold. JEV GPU time for the same 100,000 query--article checks over a 1,000-article sample, with queries sent in groups of 1, 10, or 100 with up to 64 requests in flight. Labels give the input tokens the GPU computes.

[Figure 3 content, values as plotted: Groups of 1 use 2,614 GPU-seconds and 87.2 million tokens, groups of 10 use 1,018 and 33.7 million, and groups of 100 use 875 and 28.3 million.]

## 6.1 Why Grouping Queries Helps

A scan sends one request for every pair of a query and an article, and each prompt starts with the article and ends with the question. When a scan handles one query at a time, every request carries a different article. No request shares a prefix with an earlier one, so the cache supplies nothing. Two requests share a prefix only when two queries ask about the same article. If the server holds several queries at once, it can send all of their questions about one article together, and every question after the first can take the article from the cache.

The cache cannot supply the whole article. It stores a prompt in blocks of 576 tokens and reuses only complete blocks. The end of an article, and any article shorter than one block, is therefore computed again for every question.

## 6.2 Experiment

We measure the saving with JEV-9B on the same 100 queries, sent in groups of 1, 10, or 100. A group of 100 stands for a batch of queries that are all known in advance. A group of 10 stands for queries that arrive a few at a time, and a group of 1 is the scan as we ran it before. Four decisions keep the three settings comparable.

First, we use a random sample of 1,000 articles in place of the full collection. Each setting then checks the same 100,000 pairs, a tenth of a full scan, which makes three settings affordable.

Second, within a group we score each article for the group's first query and send the remaining queries only after that request returns. Requests that are sent together are computed in the same pass and cannot reuse one another's work.

Third, we empty the cache after every group. On the full collection the articles of one group hold 8.4 million tokens and do not fit in the cache of about 3 million tokens, so nothing would carry over from one group to the next. On the sample they would fit, and emptying the cache keeps the sample faithful to the full collection.

Fourth, all three settings keep up to 64 requests in flight. The group of 1 on this sample is therefore our baseline, and we do not compare with the full scan, which kept 32.

## 6.3 Results

Figure 3 shows the result. With groups of 1 the cache supplies no tokens, as in the full scan. With groups of 10 it supplies 61.3% of the prompt tokens, and with groups of 100 it supplies 67.5%. The tokens that the GPU computes fall from 87.2 million to 33.7 million and 28.3 million. GPU time falls with them, from 2,614 seconds to 1,018 and 875, which is 2.6 and 3.0 times less. The GPU time per computed token stays at about 30 $\mu$s in all three settings, so the whole saving comes from computing fewer tokens, as Equation 1 suggests. Most of the saving arrives early. A group of 10 already gives a factor of 2.6, because nine of every ten requests can reuse their article.

Grouping does not change the answers. In both grouped settings, the yes-or-no decision differs from the ungrouped scan for 9 of the 100,000 pairs.

Grouping has a price that GPU time does not show. The server must hold a query until its group is complete, so a query waits for the others before it is answered. Our runs start with all queries available and do not measure this wait.

## 6.4 Implications for Agents

An agent already uses the cache in this way. Each of its requests repeats the conversation of the previous one, and the cache supplies 94--95% of its prompt tokens (Section 5.4). The cache therefore has little more to give an agent. What it cannot remove is the cost of context. A cached token needs no prefill, but the model still reads its stored state every time it writes a token. In Equation 3, a tool output of $\delta$ tokens that stays in the conversation while the agent writes $D$ more tokens adds about $c_d\delta D$ of decoding time, whether or not it was cached. A long tool output therefore keeps costing GPU time for the rest of the search. This is why the Shell agent, which has the longest conversations, reads the most context (Section 5.5).

*Takeaway.* A scan can use the prefix cache only when queries are grouped. Grouping then removes two-thirds of the scan's input tokens and cuts its GPU time by a factor of three. The comparison in the next section uses ungrouped scans, so it shows the scan at its most expensive.

# 7 Comparing Search Plans

**Figure 4.** Scans find the most listed matches at about ten times an agent's GPU time. Total GPU-seconds for the 100 queries and recall for each plan.

[Figure 4 content, values as plotted: JEV scan 25,543 GPU-seconds and 72.1 percent recall, Qwen scan 20,285 and 67.9, agents 2,397 to 2,701 and 48.7 to 59.6 percent.]

We now compare the complete answers and total GPU time of every plan on the same 100 queries. Table 4 lists the two full scans and every agent configuration, and Figure 4 compares their cost and recall. Decision models return every article scored at least 0.5, and agents return every article they recorded. As Section 6 shows, these totals also depend on the serving schedule. The scoring runs batch requests within one question, whereas the agent runs batch requests across questions.

  ---------------- -------- --------- ----------- --------
                     Recall                  Same    Total
  Plan                  (%)   Answers   count (%)    GPU-s
  JEV full scan        72.1     37.50          --   25,543
  Qwen full scan       67.9     16.73          --   20,285
  Shell agent          48.7      5.29        48.1    2,585
  BM25 agent           53.1      7.51        58.5    2,701
  Vector agent         59.6      8.75        62.3    2,512
  Both agent           59.6      8.50        61.4    2,397
  ---------------- -------- --------- ----------- --------

  : Table 4. Complete outputs on the 100 queries. Recall is averaged across queries. Answers are per query. Same count is the recall of the JEV scan when it keeps, for each query, only as many of its highest-scored articles as the agent returned. GPU-seconds are the total language-model time for all 100 queries. The 190 GPU-seconds for building the vector index are not included.

#### Full scans.

The full scans find the most listed matches and cost the most. JEV finds 72.1% at 25,543 GPU-seconds, and Qwen finds 67.9% at 20,285. Their mean answer counts differ by more than a factor of two, 37.5 against 16.7 per query, but the difference comes from a few queries. Both scans return a median of 8 answers per query, and JEV's two largest queries return 1,328 and 797 answers, 57% of all its answers. Because the benchmark lists only part of the matches for each query, we cannot tell how many of these extra answers are relevant.

#### Search agents.

The agents cost about one-tenth as much as a scan and find fewer listed matches, between 48.7% and 59.6% depending on their tools (Section 5.2). The cost gap follows from the work each plan performs. A scan prefills every article, whereas an agent computes about 1% as much input and spends most of its GPU time decoding in passes shared by up to 12 concurrent searches. The GPU is busy for 95--100% of an agent run, so the 100 queries finish in 40 to 46 minutes, whereas the JEV scan needs at least the 7.1 hours of its GPU time.

#### Recall at equal answer counts.

The JEV scan returns 37.5 answers per query and the agents return 5 to 9, so the scan's higher recall could come from its longer answer lists. To separate the two effects, we cut the scan's answers for each query to the number that the agent returned for that query and keep the articles with the highest probabilities. The last recall column of Table 4 shows that the difference then nearly disappears. At the agents' answer counts the scan finds 48.1--62.3% of the listed matches, against 48.7--59.6% for the four agents. It is 0.6 points behind the Shell agent and at most 5.4 points ahead of the others. The Qwen scan gives the same picture, with 48.3--63.7%. The scan's 12.5-point lead over the Vector agent therefore comes mostly from the additional answers it returns, about 29 more per query. Because the benchmark lists only part of the matches, we cannot say how many of these additional answers are correct.

#### Collection size and schedule.

This comparison holds for one collection size and one schedule. A scan's cost is proportional to the number of articles, about 25.5 ms of GPU time per article with JEV-9B. The JEV scan of the 1,000-article sample in Section 6 costs 26 GPU-seconds per query, which is what an agent costs on the full collection. At about 1,000 articles the two plans would therefore cost the same if the agent's cost did not change, and below that size the scan would be cheaper. We did not run agents on smaller or larger collections, so we do not know how their cost changes with size. The schedule matters as well. If the threefold saving from grouping queries held on the full collection, a scan would cost about three and a half times as much as an agent instead of ten. We did not run a grouped full scan.

*Takeaway.* On this collection, a full scan with a decision model finds 12.5 points more of the listed matches than the best of the four agents, at about ten times its GPU time. It does so by returning about four times as many answers, and at the agents' answer counts its recall is within a few points of theirs. The agents save cost because they compute about 1% of a scan's input, but they pay for it by decoding.

# 8 Summary of Findings

**RQ1. Where the time goes.**

1.  **A scan is pure prefill.** Neither scan model writes a reply, so a scan's cost follows the input tokens it computes, about 8.4 million per query, or 255 GPU-seconds with JEV-9B.

2.  **An agent's time goes to writing.** Writing reasoning takes 66--74% of a search's GPU time. The tools themselves are cheap. Shell commands take 3--10% of a search's elapsed time, a BM25 search takes 1.6 ms on the CPU, and a vector search takes 22 ms and about 0.02 GPU-seconds per query. Prefill is cheap because the prefix cache supplies about 94% of prompt tokens.

3.  **Tools trade context cost for fixed cost.** The Shell agent writes the fewest tokens, but each token it writes sees 61,000 tokens of context, against 35,000 to 44,000 with a search index. The indexed agents write more and pay more fixed cost per pass, so all four agents use 24.0 to 27.0 GPU-seconds per query. A model with a fixed cost per pass, a cost per written token, and a cost per context token explains this balance.

**RQ2. Grouping and caching.**

1.  **The schedule changes the cost of identical work.** Grouping queries that share articles lets the prefix cache supply 67.5% of prompt tokens and cuts scan GPU time threefold.

**RQ3. Comparing plans.**

1.  **Scans find the most and cost the most.** The JEV scan finds 72.1% of the listed matches for 25,543 GPU-seconds, and the agents find 48.7--59.6% for about one-tenth of that. The scan's lead comes from its longer answer lists. Cut to the agents' answer counts, it finds 48.1--62.3%.

# 9 Related Work

#### Semantic query processing.

LOTUS uses language models to evaluate operators such as filtering and ranking over text [@lotus]. Palimpzest and Abacus choose among plans with different costs and quality [@palimpzest; @abacus], and Russo and Kraska place semantic operators in agentic analytics workflows [@russo]. A reranker such as monoT5 estimates the relevance of articles returned by a retriever [@monot5], and agents that interact directly with a collection can read documents and reformulate later searches [@dci]. These systems estimate cost from model calls and tokens. We hold the queries and the collection fixed and measure how each plan's choices change the work on the GPU.

#### Inference serving and cost.

Orca and vLLM schedule requests together at the level of a single model pass [@orca; @vllm]. Sarathi-Serve and DistServe study how input processing and generation interfere in a serving system [@sarathi; @distserve]. Splitwise explains why prefill and decoding place different demands on the hardware [@splitwise], and our measurements quantify this difference for search plans. SGLang and Preble use prefix caching, and InferCept retains model state across tool calls [@sglang; @preble; @infercept]. Vidur simulates serving performance from operator measurements, and Halo models prefill, decoding, and caching for batches of agent workflows [@vidur; @halo]. StepSplit separates shared and request-specific work when it attributes energy [@stepsplit], and Kim et al. characterize the latency and energy of serving agents [@kim]. These studies examine serving workloads on their own. We connect the same serving mechanisms to the cost and answers of alternative plans for one question.

# 10 Conclusion

The cost of an LLM search plan is set by the kind of work it gives the GPU. A scan pays for every input token it reads, so its cost grows with the collection. An agent pays mainly for the tokens it writes and for the conversation behind each of them, so its cost depends on how long it reasons and how much tool output it keeps. A scan therefore becomes cheaper by reading fewer articles or by reusing cached articles across grouped queries, and an agent by writing less and keeping its conversations short. A search index shortens the conversations, but our indexed agents wrote more, so their GPU time stayed close to the Shell agent's.

Our conclusions are limited to recall, one 10,000-article collection, and one GPU under the tested schedules. Measuring precision would require relevance judgments for the unlisted answers, and agent costs may scale differently on larger collections.

# References

- [@infercept] Reyna Abhyankar, Zijian He, Vikranth Srivatsa, Hao Zhang, and Yiying Zhang. 2024. InferCept: Efficient Intercept Support for Augmented Large Language Model Inference. In International Conference on Machine Learning (ICML). 81--95.
- [@vidur] Amey Agrawal, Nitin Kedia, Jayashree Mohan, Ashish Panwar, Nipun Kwatra, Bhargav Gulavani, Ramachandran Ramjee, and Alexey Tumanov. 2024a. Vidur: A Large-Scale Simulation Framework for LLM Inference. In Proceedings of Machine Learning and Systems (MLSys). arXiv:2405.05465.
- [@sarathi] Amey Agrawal, Nitin Kedia, Ashish Panwar, Jayashree Mohan, Nipun Kwatra, Bhargav S. Gulavani, Alexey Tumanov, and Ramachandran Ramjee. 2024b. Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve. In 18th USENIX Symposium on Operating Systems Design and Implementation (OSDI). arXiv:2403.02310.
- [@jev] autotrust. 2026. JEV-9B Model Card. https://huggingface.co/autotrust/JEV-9B. Revision 7ac669b8fb476ba926491e3d1c39f9330d68dbed; archived model name.
- [@genz] Abhimanyu Bambhaniya, Ritik Raj, Geonhwa Jeong, Souvik Kundu, Sudarshan Srinivasan, Suvinay Subramanian, Midhilesh Elavazhagan, Madhu Kumar, and Tushar Krishna. 2024. Demystifying AI Platform Design for Distributed Inference of Next-Generation LLM Models. arXiv:2406.01698.
- [@buckley] Chris Buckley and Ellen M. Voorhees. 2004. Retrieval Evaluation with Incomplete Information. In ACM SIGIR Conference on Research and Development in Information Retrieval. \urldef\tempurlhttps://doi.org/10.1145/1008992.1009000 \tempurl
- [@laya] Convai Innovations. 2026. Laya Model Card. https://huggingface.co/convaiinnovations/laya. Accessed 2026-12-05.
- [@quail] Charles Frye and Shreya Shankar. 2026. Quail: Speeding up AI-SQL by Jointly Optimizing Query Planner and Inference Engine. Modal blog, https://modal.com/blog/quail-billion-tpm.
- [@dpr] Vladimir Karpukhin, Barlas Oguz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen, and Wen tau Yih. 2020. Dense Passage Retrieval for Open-Domain Question Answering. In Conference on Empirical Methods in Natural Language Processing (EMNLP). \urldef\tempurlhttps://doi.org/10.18653/v1/2020.emnlp-main.550 \tempurl
- [@crumb] Julian Killingback and Hamed Zamani. 2025. Benchmarking Information Retrieval Models on Complex Retrieval Tasks. arXiv:2509.07253.
- [@kim] Jiin Kim, Byeongjun Shin, Jinha Chung, and Minsoo Rhu. 2025. The Cost of Dynamic Reasoning: Demystifying AI Agents and Test-Time Scaling from an AI Infrastructure Perspective. arXiv:2506.04301.
- [@vllm] Woosuk Kwon, Zhuohan Li, Siyuan Zhuang, Ying Sheng, Lianmin Zheng, Cody Hao Yu, Joseph E. Gonzalez, Hao Zhang, and Ion Stoica. 2023. Efficient Memory Management for Large Language Model Serving with PagedAttention. In Proceedings of the 29th Symposium on Operating Systems Principles (SOSP). arXiv:2309.06180.
- [@dci] Zhuofeng Li, Haoxiang Zhang, Cong Wei, Pan Lu, Ping Nie, Yi Lu, Yuyang Bai, Shangbin Feng, Hangxiao Zhu, Ming Zhong, Yuyu Zhang, Jianwen Xie, Yejin Choi, James Zou, Jiawei Han, Wenhu Chen, Jimmy Lin, Dongfu Jiang, and Yu Zhang. 2026. Beyond Semantic Similarity: Rethinking Retrieval for Agentic Search via Direct Corpus Interaction. arXiv:2605.05242.
- [@palimpzest] Chunwei Liu, Matthew Russo, Michael Cafarella, Lei Cao, Peter Baille Chen, Zui Chen, Michael Franklin, Tim Kraska, Samuel Madden, and Gerardo Vitagliano. 2024. A Declarative System for Optimizing AI Workloads. arXiv:2405.14696.
- [@bm25s] Xing Han Lù. 2024. BM25S: Orders of Magnitude Faster Lexical Search via Eager Sparse Scoring. arXiv:2407.03618.
- [@stepsplit] Qi Luo, Ziwen Wang, Kunlin Li, Changxi Liu, and Yun Chen. 2026. Scaling Shapley Energy Attribution to Large LLM Batches. arXiv:2611.13802.
- [@quest] Chaitanya Malaviya, Peter Shaw, Ming-Wei Chang, Kenton Lee, and Kristina Toutanova. 2023. QUEST: A Retrieval Dataset of Entity-Seeking Queries with Implicit Set Operations. In Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (ACL). arXiv:2305.11694.
- [@monot5] Rodrigo Nogueira, Zhiying Jiang, Ronak Pradeep, and Jimmy Lin. 2020. Document Ranking with a Pretrained Sequence-to-Sequence Model. In Findings of the Association for Computational Linguistics: EMNLP. \urldef\tempurlhttps://doi.org/10.18653/v1/2020.findings-emnlp.63 \tempurl
- [@h200] NVIDIA. 2026. H200 Tensor Core GPU. https://www.nvidia.com/en-us/data-center/h200/. Hardware specifications, accessed December 3, 2026.
- [@kev] Jared Palmer. 2026. Kev-9B Model Card. https://huggingface.co/jaredpalmer/kev-9b.
- [@lotus] Liana Patel, Siddharth Jha, Melissa Pan, Harshit Gupta, Parth Asawa, Carlos Guestrin, and Matei Zaharia. 2025. Semantic Operators and Their Optimization: Enabling LLM-Based Data Processing with Accuracy Guarantees in LOTUS. Proceedings of the VLDB Endowment 18, 11 (2025), 4171--4184. \urldef\tempurlhttps://doi.org/10.14778/3749646.3749685 \tempurl
- [@splitwise] Pratyush Patel, Esha Choukse, Chaojie Zhang, Aashaka Shah, \'I\ nigo Goiri, Saeed Maleki, and Ricardo Bianchini. 2024. Splitwise: Efficient Generative LLM Inference Using Phase Splitting. In Proceedings of the 51st Annual International Symposium on Computer Architecture (ISCA). arXiv:2311.18677.
- [@life] Rajeev Patwari, Ashish Sirasao, and Devleena Das. 2025. Forecasting LLM Inference Performance via Hardware-Agnostic Analytical Modeling. arXiv:2508.00904.
- [@qwen35] Qwen Team. 2026. Qwen3.5-9B Model Card. https://huggingface.co/Qwen/Qwen3.5-9B. Revision c202236235762e1c871ad0ccb60c8ee5ba337b9a.
- [@robertson] Stephen Robertson and Hugo Zaragoza. 2009. The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval 3, 4 (2009), 333--389. \urldef\tempurlhttps://doi.org/10.1561/1500000019 \tempurl
- [@russo] Matthew Russo and Tim Kraska. 2025. Deep Research is the New Analytics System: Towards Building the Runtime for AI-Driven Analytics. arXiv:2509.02751.
- [@abacus] Matthew Russo, Chunwei Liu, Sivaprasad Sudhir, Gerardo Vitagliano, Michael Cafarella, Tim Kraska, and Samuel Madden. 2026. Abacus: A Cost-Based Optimizer for Semantic Operator Systems. Proceedings of the VLDB Endowment 19, 5 (2026), 1060--1073. \urldef\tempurlhttps://doi.org/10.14778/3796195.3796215 \tempurl
- [@halo] Junyi Shen, Noppanat Wadlom, and Yao Lu. 2025. Batch Query Processing and Optimization for Agentic Workflows. arXiv:2509.02121.
- [@preble] Vikranth Srivatsa, Zijian He, Reyna Abhyankar, Dongming Li, and Yiying Zhang. 2024. Preble: Efficient Distributed Prompt Scheduling for LLM Serving. arXiv:2407.00023.
- [@systemone] TypeSafe. 2026. System One API. https://docs.typesafe.ai/api/system-one. API version 0.2.0, accessed 2026-12-05.
- [@vllmdecisions] vLLM Project. 2026. Structured Decisions Models. https://github.com/vllm-project/vllm/blob/v0.33.0/docs/models/structured_decisions_models.md#how-it-works vLLM v0.33.0 documentation.
- [@roofline] Samuel Williams, Andrew Waterman, and David Patterson. 2009. Roofline: An Insightful Visual Performance Model for Multicore Architectures. Commun. ACM 52, 4 (2009), 65--76.
- [@orca] Gyeong-In Yu, Joo Seong Jeong, Geon-Woo Kim, Soojeong Kim, and Byung-Gon Chun. 2022. Orca: A Distributed Serving System for Transformer-Based Generative Models. In USENIX Symposium on Operating Systems Design and Implementation (OSDI). https://www.usenix.org/conference/osdi22/presentation/yu
- [@qwenembed] Yanzhao Zhang, Mingxin Li, Dingkun Long, Xin Zhang, Huan Lin, Baosong Yang, Pengjun Xie, An Yang, Dayiheng Liu, Junyang Lin, Fei Huang, and Jingren Zhou. 2025. Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models. arXiv:2506.05176.
- [@sglang] Lianmin Zheng, Liangsheng Yin, Zhiqiang Xie, Chuyue Sun, Jeff Huang, Cody Hao Yu, Shiyi Cao, Christos Kozyrakis, Ion Stoica, Joseph E. Gonzalez, Clark Barrett, and Ying Sheng. 2024. SGLang: Efficient Execution of Structured Language Model Programs. In Advances in Neural Information Processing Systems, Vol. 37.
- [@distserve] Yinmin Zhong, Shengyu Liu, Junda Chen, Jianbo Hu, Yibo Zhu, Xuanzhe Liu, Xin Jin, and Hao Zhang. 2024. DistServe: Disaggregating Prefill and Decoding for Goodput-Optimized Large Language Model Serving. In USENIX Symposium on Operating Systems Design and Implementation (OSDI). 193--210.
