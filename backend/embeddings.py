from sentence_transformers import SentenceTransformer

import config

# A small, fast model that turns any text into 384 numbers (a "meaning fingerprint").
# It is downloaded once from Hugging Face on first use, then cached on your PC.
# Which model: see EMBEDDING_MODEL in config.py.

# Load the model ONCE when this file is imported (slow, ~seconds), then reuse it.
# Like connecting to MongoDB once at server start, not on every request.
_model = SentenceTransformer(config.EMBEDDING_MODEL)


def embed_texts(texts):
    # texts: a list of strings -> returns a list of vectors (each vector = list of 384 floats)
    # normalize_embeddings=True scales every vector to length 1, so comparing two vectors
    # becomes a simple dot product (higher = more similar meaning).
    vectors = _model.encode(texts, normalize_embeddings=True)
    return vectors.tolist()  # numpy array -> plain Python lists (easier to store/print)


def similarity(a, b):
    # Dot product: multiply matching numbers and add them up. Range roughly -1 to 1.
    return sum(x * y for x, y in zip(a, b))


if __name__ == "__main__":
    question = "What is RAG?"
    sentences = [
        "Retrieval-Augmented Generation lets an LLM look up facts before answering.",
        "My favourite food is pizza with extra cheese.",
    ]

    q_vec = embed_texts([question])[0]
    s_vecs = embed_texts(sentences)

    print("Numbers per vector:", len(q_vec))
    print("First 5 numbers:", [round(n, 3) for n in q_vec[:5]])
    for sentence, vec in zip(sentences, s_vecs):
        print(f"{similarity(q_vec, vec):.3f}  <- {sentence}")
