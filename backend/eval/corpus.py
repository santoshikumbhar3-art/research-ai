"""Small SYNTHETIC evaluation corpus + question set, written by the project author. It is deliberately tiny:
metrics from it are a regression signal for the pipeline, not a claim about real-world research-paper performance."""

DOCS = {
    "transformers.pdf": [
        "The Transformer architecture replaced recurrence with self-attention, letting every token attend to every other token in parallel. Training is therefore much faster on GPUs than with recurrent networks. Positional encodings are added because attention alone has no notion of word order.",
        "Multi-head attention runs several attention functions side by side, each with its own learned projections. Heads can specialise, for example tracking syntax in one head and coreference in another. The outputs are concatenated and projected back to the model dimension.",
        "Pretraining on large text corpora with a masked or next-token objective gives general language representations. Fine-tuning on small labelled datasets then adapts the model to tasks such as sentiment classification. Scaling model size and data generally lowers loss in a smooth power-law trend.",
    ],
    "rag.pdf": [
        "Retrieval-augmented generation grounds a language model in external documents. A retriever finds passages relevant to the query, and the generator conditions its answer on them. This reduces hallucination because claims can be traced back to sources.",
        "Chunking splits documents into passages before embedding. Chunks that are too large dilute the signal, while chunks that are too small lose context. A modest overlap between neighbouring chunks keeps sentences that straddle a boundary retrievable.",
        "Reranking reorders the retrieved candidates with a stronger relevance model before generation. Hybrid search combines keyword matching with dense vectors so that rare terms such as product codes are still found. Evaluation typically measures recall at K and the faithfulness of generated answers.",
    ],
    "vectordb.pdf": [
        "Approximate nearest neighbour search trades a little accuracy for large speed gains. Graph-based indexes such as HNSW navigate links between vectors to reach close neighbours quickly. Exact brute-force search remains practical for small collections.",
        "Cosine similarity compares the angle between two vectors and ignores their length. Normalising embeddings to unit length makes cosine equivalent to the dot product. Euclidean distance instead measures straight-line separation.",
        "Metadata filtering restricts a similarity query to vectors whose attributes match, such as an owner identifier or a document identifier. Filtering is essential for multi-tenant systems so that one customer never retrieves another customer's data.",
    ],
    "diffusion.pdf": [
        "Diffusion models generate images by learning to reverse a gradual noising process. During training, Gaussian noise is added to an image over many steps and a network learns to predict that noise. Sampling starts from pure noise and removes it step by step.",
        "Latent diffusion runs the denoising process in a compressed latent space produced by an autoencoder. Working on smaller latents cuts memory and compute dramatically compared with operating on full-resolution pixels.",
        "Classifier-free guidance blends conditional and unconditional predictions to steer generation toward a text prompt. A higher guidance scale follows the prompt more closely but can reduce diversity and introduce artifacts.",
    ],
    "federated.pdf": [
        "Federated learning trains a shared model across many devices without collecting their raw data centrally. Each device computes an update on its local data and sends only the update to a coordinating server. The server averages the updates to improve the global model.",
        "Differential privacy adds calibrated random noise to updates so that no single person's data can be inferred from the model. A smaller privacy budget gives stronger protection but usually lowers accuracy.",
        "Communication cost is a major bottleneck in federated systems because devices have slow, unreliable connections. Techniques such as update compression and performing several local steps before each upload reduce the number of rounds needed.",
    ],
}

# (question, expected file, expected page)
QUESTIONS = [
    ("Why is Transformer training faster than recurrent networks on GPUs?", "transformers.pdf", 1),
    ("Why do Transformers need positional encodings?", "transformers.pdf", 1),
    ("What does each attention head do and how are head outputs combined?", "transformers.pdf", 2),
    ("How does fine-tuning adapt a pretrained model to sentiment tasks?", "transformers.pdf", 3),
    ("How does retrieval-augmented generation reduce hallucination?", "rag.pdf", 1),
    ("What happens when document chunks are too large or too small?", "rag.pdf", 2),
    ("Why use overlap between neighbouring chunks?", "rag.pdf", 2),
    ("How does hybrid search find rare product codes?", "rag.pdf", 3),
    ("What is HNSW and how does it find neighbours?", "vectordb.pdf", 1),
    ("What does cosine similarity ignore?", "vectordb.pdf", 2),
    ("Why is metadata filtering essential for multi-tenant systems?", "vectordb.pdf", 3),
    ("How are images generated starting from pure noise in diffusion models?", "diffusion.pdf", 1),
    ("Why is latent diffusion cheaper than pixel-space diffusion?", "diffusion.pdf", 2),
    ("What effect does a higher classifier-free guidance scale have?", "diffusion.pdf", 3),
    ("What does a device send to the server in federated learning?", "federated.pdf", 1),
    ("What is the trade-off of a smaller privacy budget in differential privacy?", "federated.pdf", 2),
    ("How can communication cost be reduced in federated systems?", "federated.pdf", 3),
]

OUT_OF_SCOPE = [
    "Who won the 2010 FIFA World Cup?",
    "What is the boiling point of tungsten?",
    "How do I bake sourdough bread?",
    "What is the capital of Australia?",
]
