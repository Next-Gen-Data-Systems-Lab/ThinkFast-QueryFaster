**Think Fast, Query Faster**  
A cost and recall comparison of Jev-like decision models and agentic search

Ayesha, Nabanita, Nida

**Introduction**

LLMs can interpret natural-language queries over large document collections and judge relevance beyond keyword matching. One increasingly common way to use them is agentic search: an LLM searches with a retrieval tool, reads the results, refines its query, and repeats until it decides it has enough \[1\].

This autonomy has a cost. Each step needs LLM inference to process the accumulated context and to generate the next action token by token, and reasoning models add intermediate reasoning tokens, controlled by a tunable reasoning effort parameter \[2\]. Steps run in sequence, since each depends on the last, so batching and KV caching cannot remove their latency \[3, 4\]. And each retrieval call returns only the top-k candidates, so an agent cannot guarantee that it finds every relevant document.

Jev-like decision models offer an alternative. TypeSafe Jev \[5\] and open alternatives such as Laya \[6\], Kev \[7\] and JEV-9B \[8\] evaluate a semantic predicate, such as whether a document satisfies the query, over every document and return a structured decision without decoding. Their cost is dominated by prefill, which processes tokens in parallel, and independent query-document evaluations batch naturally, so such a model can scan an entire corpus instead of relying on top-k retrieval.

In this work we ask when scanning with a decision model beats agentic search on cost and recall, for queries that need every matching document. We measure both on one GPU, express their costs in a common unit (one agent step buys a fixed number of classification decisions), compare them at equal time on three collections with complete answer sets, and test how far freeing the agent closes the gap. Our preliminary results show that at equal time a scan beats every agent we tried.

**Problem Statement**

Given a corpus D of N documents and a natural-language query q, the goal is to return every document in D that satisfies the semantic conditions of q. We measure efficiency as end-to-end latency and GPU memory usage, and quality as recall with respect to the full set of matching documents.

We compare two approaches. Agentic search answers q through a sequence of steps. At each step, the LLM prefills its accumulated context, decodes its next reasoning and action tokens, and calls a retrieval tool that returns the top-k candidates. Steps run sequentially because each one depends on the output of the previous step, and the context grows as the agent reads more documents. Agentic search can avoid examining most of the corpus, but its cost depends on the number of steps, the number of decoded tokens, and the cost of each retrieval call, and top-k retrieval limits its recall. Since the agent is able to rewrite query q to guide its search, it can also improve recall by clarifying query intent. 

A Jev-like model evaluates q against every document in D using a single prefill pass per document and no decoding. These evaluations are independent, so they batch efficiently and scale across GPUs. Because a Jev-like model examines every document, retrieval does not limit its recall, but its cost grows linearly with N. 

Our objective is to characterize these tradeoffs, determine when Jev-like models outperform agentic search under realistic and idealized execution assumptions, and validate the predicted crossover conditions experimentally.

**Background**

*Agentic search:* Retrieval-augmented generation (RAG) grounds LLM outputs in retrieved documents \[9\]. Agentic approaches extend RAG by letting the model decide when and what to retrieve. ReAct \[1\] interleaves reasoning and tool calls, IRCoT \[10\] alternates retrieval with chain-of-thought steps, and Self-RAG \[11\] trains the model to judge when retrieval is needed. More recent systems such as Search-o1 \[12\] and Search-R1 \[13\] integrate search directly into the reasoning process of large reasoning models. These works focus on answer quality, and they rarely analyze end-to-end inference cost.

*LLM-powered data processing:* A parallel line of work in data systems applies LLMs to large document collections through semantic operators such as filters, maps, and joins. LOTUS \[14\] defines a semantic operator model, Palimpzest \[15\] and Abacus \[16\] optimize semantic operator pipelines for cost and quality, and DocETL \[17\] uses LLM agents to rewrite pipelines by decomposing operators or data. Semantic joins are especially costly: a naive implementation calls an LLM for every pair of rows in the cross product, and existing methods that prune pairs with embedding similarity offer limited gains because similarity may not predict the join outcome \[18\]. SemJoin goes further and uses an LLM-agent-based pipeline that chooses an execution strategy based on the characteristics of the input tables \[19\]. These systems reduce the number of expensive LLM calls, while our work asks a complementary question: how cheap can each call become when the model makes a decision instead of generating text? 

*Efficient LLM inference:* Serving systems such as vLLM \[3\] and SGLang \[4\] improve throughput through paged KV cache management, continuous batching, and prefix caching. Sarathi-Serve \[20\], Splitwise \[21\], and DistServe \[22\] show that prefill and decode have very different hardware characteristics and schedule or place them separately. We build on these observations to model the cost of agentic search, which is dominated by decoding, against Jev-like models, which are dominated by prefill.

**Progress**

We implemented both approaches and conducted preliminary experiments on an NVIDIA H200 GPU.

| Task | Status |
| :---- | :---- |
| Qwen2.5-7B agent with vector search | Completed |
| Agent retrieval and stopping configurations | Completed |
| Kev-9B and JEV-9B integration | Completed |
| Batched query-document evaluation | Completed |
| Preliminary latency and recall comparison | Completed |
| Refined theoretical cost and memory analysis | In progress |
| Large-scale evaluation and final analysis | In progress  |
| Qwen3.5-9B as both scan and agent | In progress  |

We evaluated the approaches on 20 Newsgroups, SYNERGY systematic reviews, and arXiv document collections.

**Methodology**

**Datasets**:

We use 3 datasets with different relevance labels:

* **20 Newsgroups** \[23\]: 18,846 discussion posts, each labeled with one of 20 topic categories. We sample 10K documents and create one natural-language query per category.  
* **SYNERGY** \[24\]: 26 medical systematic reviews, each containing 257-48K candidate papers labeled as included or excluded by human reviewers. Each review's eligibility criteria form its query. 169K total  
* **arXiv \[25\]:** Up to 1M papers, 20 category queries. Answer sets reach 59K papers.


  
**Models**:

We use Qwen2.5-7B-Instruct \[26\] as both the search agent and a direct yes/no classifier. Its advertised context capacity is 131K tokens, although our experiments configure shorter windows (typically 2K-4K tokens, increased up to 32K for longer prompts). We compare it with Kev-9B, which can reuse document processing across multiple questions, and JEV-9B, trained to copy Jev's outputs. Both decision models are based on Qwen3.5-9B \[27\], whose backbone supports up to 262K tokens. The scans read the first 2,000 characters of each document.

Agent configurations: The agent uses all-MiniLM-L6-v2 \[28\] embeddings for vector search. The baseline retrieves k \= 20 documents per step, displaying 300 characters each. We additionally test 2,000-character snippets, persistent searching, chooses k (5-100), and their combinations. The combined full-text configuration caps k at 40 to fit the context window. The agent decides when to stop, subject to a maximum-step safeguard.

Evaluation: We measure recall, precision, execution latency, and GPU throughput. For agents, we also distinguish relevant documents encountered during retrieval from those correctly selected.

**Preliminary Results**

**20 Newsgroups, 10K, cutoff 0.5: \[29\]**

| Approach | Recall | Precision | F1 | Seconds per query | Recall at 5 s |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Qwen2.5-7B agent | 0.09 | 0.73 | 0.15 | 5 | 0.09 |
| Strongest agent (chooses k \+ persistent \+ full text) | 0.40 | 0.21 | 0.26 | 346 | — |
| Qwen2.5-7B scan | 0.31 | 0.76 | 0.42 | 59 | 0.26 |
| JEV-9B scan | 0.63 | 0.71 | 0.64 | 79 | 0.43 |
| Kev-9B scan | 0.78 | 0.58 | 0.64 | 83 | 0.48 |

**SYNERGY, 26 reviews, cutoff 0.5: \[29\]**

| Approach | Recall | Precision | F1 | Seconds per query | Recall at 5 s |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Qwen2.5-7B agent | 0.16 | 0.34 | 0.18 | 5 | 0.16 |
| Strongest agent | 0.45 | 0.11 | 0.15 | 253 | — |
| Qwen2.5-7B scan | 0.32 | 0.43 | 0.31 | 61 | 0.26 |
| JEV-9B scan | 0.45 | 0.31 | 0.30 | 144 | 0.21 |
| Kev-9B scan | 0.69 | 0.16 | 0.23 | 126 | 0.37 |

In the plain agent's 5 seconds, the scans reach recall 0.26 \- 0.48 on 20 Newsgroups and 0.21 \- 0.37 on SYNERGY, against 0.09 and 0.16 for the agent. The strongest agent needs 253 \- 346 s per query, by which time every scan has finished.

To understand the agent's low recall, we separate retrieval coverage (relevant documents encountered) from selection accuracy (relevant documents retained after retrieval).  
The stronger agent configurations show substantial improvements:

| Agent configuration | 20NG recall | SYNERGY recall |
| :---- | :---- | :---- |
| Full text, 2,000 chars | 0.11 | 0.29 |
| Chooses k \+ persistent | 0.32 | 0.32 |
| Chooses k \+ persistent \+ full text | 0.40 | 0.45 |

With Chooses k, persistent searching, and longer snippets, the agent encounters approximately 97% of relevant documents on 20 Newsgroups and 83% on SYNERGY. However, it retains only 42% and 38% of encountered relevant documents, respectively, according to the aggregated measurements. This suggests that relevance selection remains a major bottleneck even after retrieval coverage improves.

These improvements also increase inference cost: the strongest agent takes 346 s per query on 20 Newsgroups and 253 s on SYNERGY, several times a full Qwen scan (60 s). Even the plain agent's step costs as much GPU time as 78 Qwen classification decisions.

Overall, stronger retrieval strategies substantially improve agent recall, but exhaustive decision-model scans achieve higher recall on the evaluated 20 Newsgroups and SYNERGY tasks. Our remaining work will characterize the computational and memory costs of both approaches across different corpus sizes and workloads.

**Lessons**

Our first experiments surprised us with very low agent recall, and finding out why was hard. Agent recall depends on several things at once: the embeddings behind the search, how many results each step returns, how much of each document the agent sees, when it decides to stop, and the model's own judgment. Our early agent set-up fixed all of these at the same time, so a low score could not be traced to any one of them. Two changes helped. We now record which relevant documents each search returned, separately from which ones the agent kept. This showed that the freed agents see most of the relevant documents and reject about 60% of them, so judgment, not retrieval, is the main limit. And we keep one plain baseline agent fixed and change one setting at a time. We also learned to read the model's replies, not only the scores: a serving bug silently cut every long-context agent run short, and halved its recall, until we looked at the output. For the final report we will report results by dataset and query type, since the decision models help most on short topic queries and least on long eligibility criteria.

**Timeline**

| Timeline | Planned work |
| :---- | :---- |
| Nov. 10-16 | Validate agent runs and finalize experimental configurations |
| Nov. 17-24 | Complete focused agent-versus-scan experiments and analyze recall, latency, and GPU costs |
| Nov. 25-Dec. 1 | Finalize theoretical analysis and reconcile experimental findings |
| Dec. 2-7 | Complete final report, figures, and presentation |

We have prioritized validating the experimental methodology before expanding the evaluation. This adjustment is necessary because early results revealed implementation issues and confounding factors that could otherwise affect our conclusions.

**Team Contributions**

Nabanita Bag: Contributed to the experimental implementation, analysis scripts, repository setup, code for the experiments, and report development.

Ayesha Shafique & Nida Tanveer: Contributed to experimental design and verification, all write-ups, and result interpretation and analysis.

**Related work**

https\://arxiv.org/pdf/2509.07253 \- Benchmarking Information Retrieval Models on Complex Retrieval Tasks \[30\]

**References**

\[1\] Yao, S., et al. (2023). “ReAct: Synergizing Reasoning and Acting in Language Models.” *International Conference on Learning Representations (ICLR).* https\://arxiv.org/abs/2210.03629

\[2\] OpenAI. (n.d.). “Reasoning models.” *OpenAI API Documentation.* https\://developers.openai.com/api/docs/guides/reasoning

\[3\] Kwon, W., et al. (2023). “Efficient Memory Management for Large Language Model Serving with PagedAttention.” *Proceedings of the 29th ACM Symposium on Operating Systems Principles (SOSP).* https\://arxiv.org/abs/2309.06180

\[4\] Zheng, L., et al. (2024). “SGLang: Efficient Execution of Structured Language Model Programs.” *Advances in Neural Information Processing Systems (NeurIPS).* https\://arxiv.org/abs/2312.07104

\[5\] TypeSafe AI. (n.d.). “System One API.” *TypeSafe Documentation.* https\://docs.typesafe.ai/api/system-one

\[6\] ConvAI Innovations. (n.d.). “Laya.” *Hugging Face Model Card.* https\://huggingface.co/convaiinnovations/laya

\[7\] Palmer, J. (2026). “Kev: An Open Jev-Style Decision Model.” *GitHub Repository.* https\://github.com/jaredpalmer/kev

\[8\] AutoTrust. (2026). “JEV-9B.” *Hugging Face Model Card.* https\://huggingface.co/autotrust/JEV-9B

\[9\] Lewis, P., et al. (2020). “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.” *Advances in Neural Information Processing Systems (NeurIPS).* https\://arxiv.org/abs/2005.11401

\[10\] Trivedi, H., Balasubramanian, N., Khot, T., and Sabharwal, A. (2023). “Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions.” *Proceedings of ACL*, 10014–10037. https\://doi.org/10.18653/v1/2023.acl-long.557

\[11\] Asai, A., et al. (2024). “Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection.” *International Conference on Learning Representations (ICLR).* https\://arxiv.org/abs/2310.11511

\[12\] Li, X., et al. (2025). “Search-o1: Agentic Search-Enhanced Large Reasoning Models.” *arXiv:2501.05366.* https\://arxiv.org/abs/2501.05366

\[13\] Jin, B., et al. (2025). “Search-R1: Training LLMs to Reason and Leverage Search Engines with Reinforcement Learning.” *arXiv:2503.09516.* https\://arxiv.org/abs/2503.09516

\[14\] Patel, L., et al. (2024). “Semantic Operators: A Declarative Model for Rich, AI-based Data Processing.” *arXiv:2407.11418.* https\://arxiv.org/abs/2407.11418

\[15\] Liu, C., et al. (2024). “A Declarative System for Optimizing AI Workloads.” *arXiv:2405.14696.* https\://arxiv.org/abs/2405.14696

\[16\] Russo, M., et al. (2025). “Abacus: A Cost-Based Optimizer for Semantic Operator Systems.” *arXiv:2505.14661.* https\://arxiv.org/abs/2505.14661

\[17\] Shankar, S., Parameswaran, A. G., and Wu, E. (2024). “DocETL: Agentic Query Rewriting and Evaluation for Complex Document Processing.” *arXiv:2410.12189.* https\://arxiv.org/abs/2410.12189

\[18\] Zeighami, S., Shankar, S., and Parameswaran, A. (2025). “Featurized-Decomposition Join: Low-Cost Semantic Joins with Guarantees.” *arXiv:2512.05399.* https\://arxiv.org/abs/2512.05399

\[19\] Gou, C., Banerjee, A., Wang, J., and Liu, C. (2026). “SemJoin: Semantic Join Optimization.” *arXiv:2606.29532.* https\://arxiv.org/abs/2606.29532

\[20\] Agrawal, A., et al. (2024). “Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve.” *arXiv:2403.02310.* https\://arxiv.org/abs/2403.02310

\[21\] Patel, P., et al. (2024). “Splitwise: Efficient Generative LLM Inference Using Phase Splitting.” *arXiv:2311.18677.* https\://arxiv.org/abs/2311.18677

\[22\] Zhong, Y., et al. (2024). “DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving.” *USENIX OSDI.* https\://arxiv.org/abs/2401.09670

\[23\] Lang, K. (1995). “NewsWeeder: Learning to Filter Netnews.” *Proceedings of the 12th International Conference on Machine Learning (ICML).* https\://qwone.com/\~jason/20Newsgroups/

\[24\] De Bruin, J., et al. (2023). “SYNERGY — Open Machine Learning Dataset on Study Selection in Systematic Reviews.” *DataverseNL.* https\://doi.org/10.34894/HE6NAQ

\[25\] Clement, C. B., Bierbaum, M., O’Keeffe, K. P., and Alemi, A. A. (2019). “On the Use of arXiv as a Dataset.” *arXiv:1905.00075.* https\://arxiv.org/abs/1905.00075

\[26\] Qwen Team. (2025). “Qwen2.5 Technical Report.” *arXiv:2412.15115.* https\://arxiv.org/abs/2412.15115

\[27\] Qwen Team. (2026). “Qwen3.5-9B.” *Hugging Face Model Card.* https\://huggingface.co/Qwen/Qwen3.5-9B

\[28\] Reimers, N., and Gurevych, I. (2019). “Sentence-BERT: Sentence Embeddings Using Siamese BERT-Networks.” *Proceedings of EMNLP-IJCNLP.* https\://arxiv.org/abs/1908.10084 (implementation: https\://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)

\[29\] Next-Gen Data Systems Lab. (2026). “ThinkFast-QueryFaster: Experimental Code and Results.” *GitHub Repository.* https\://github.com/Next-Gen-Data-Systems-Lab/ThinkFast-QueryFaster

\[30\] Killingback, J., and Zamani, H. (2025). “Benchmarking Information Retrieval Models on Complex Retrieval Tasks.” *arXiv:2509.07253.* https\://arxiv.org/abs/2509.07253

