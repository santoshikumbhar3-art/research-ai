# Evaluation results (local)

**Local mode.** Embeddings are a lexical hashing stand-in and the 'LLM' is an extractive sentence selector. These numbers describe that stand-in on a tiny synthetic corpus; they say nothing about Amazon Bedrock quality. Precision@K is capped at 1/K here because each question has exactly one relevant page.

- Date (UTC): 2026-12-19T12:09:27+00:00
- Embedder: `HashingEmbedder`  LLM: `LocalExtractiveLLM`  rerank: True  min_score: 0.25
- Corpus: 5 docs / 15 pages; 17 in-scope + 4 out-of-scope questions

| Metric | Value |
|---|---|
| recall@1 | 1.0 |
| recall@3 | 1.0 |
| recall@5 | 1.0 |
| precision@1 | 1.0 |
| precision@3 | 0.3333 |
| precision@5 | 0.2 |
| mrr | 1.0 |
| faithfulness_proxy_mean | 1.0 |
| answer_relevance_proxy_mean | 0.375 |
| answered_in_scope | 17 |
| citation_correct_rate | 1.0 |
| false_refusal_rate | 0.0 |
| out_of_scope_refusal_rate | 1.0 |
| latency retrieval_mean (ms) | 2.092 |
| latency retrieval_p95 (ms) | 2.488 |
| latency response_mean (ms) | 4.004 |
| latency response_p95 (ms) | 5.052 |

Faithfulness and answer-relevance are weak lexical/embedding-similarity proxies, not LLM-judge scores. With the local extractive generator, faithfulness is high by construction.

## Per-question retrieval

| Question | Expected | First relevant rank | Answered | Citation correct |
|---|---|---|---|---|
| Why is Transformer training faster than recurrent networks on GPUs? | transformers.pdf p1 | 1 | True | True |
| Why do Transformers need positional encodings? | transformers.pdf p1 | 1 | True | True |
| What does each attention head do and how are head outputs combined? | transformers.pdf p2 | 1 | True | True |
| How does fine-tuning adapt a pretrained model to sentiment tasks? | transformers.pdf p3 | 1 | True | True |
| How does retrieval-augmented generation reduce hallucination? | rag.pdf p1 | 1 | True | True |
| What happens when document chunks are too large or too small? | rag.pdf p2 | 1 | True | True |
| Why use overlap between neighbouring chunks? | rag.pdf p2 | 1 | True | True |
| How does hybrid search find rare product codes? | rag.pdf p3 | 1 | True | True |
| What is HNSW and how does it find neighbours? | vectordb.pdf p1 | 1 | True | True |
| What does cosine similarity ignore? | vectordb.pdf p2 | 1 | True | True |
| Why is metadata filtering essential for multi-tenant systems? | vectordb.pdf p3 | 1 | True | True |
| How are images generated starting from pure noise in diffusion models? | diffusion.pdf p1 | 1 | True | True |
| Why is latent diffusion cheaper than pixel-space diffusion? | diffusion.pdf p2 | 1 | True | True |
| What effect does a higher classifier-free guidance scale have? | diffusion.pdf p3 | 1 | True | True |
| What does a device send to the server in federated learning? | federated.pdf p1 | 1 | True | True |
| What is the trade-off of a smaller privacy budget in differential privacy? | federated.pdf p2 | 1 | True | True |
| How can communication cost be reduced in federated systems? | federated.pdf p3 | 1 | True | True |

## Out-of-scope questions

| Question | Refused |
|---|---|
| Who won the 2010 FIFA World Cup? | True |
| What is the boiling point of tungsten? | True |
| How do I bake sourdough bread? | True |
| What is the capital of Australia? | True |
