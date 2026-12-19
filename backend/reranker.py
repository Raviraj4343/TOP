from sentence_transformers import CrossEncoder

import config

# A "cross-encoder" reads the question AND a chunk TOGETHER and scores how well the chunk
# answers it. Much more accurate than comparing two separate vectors, but slower, so we only
# use it on a short-list (~20 chunks), never on the whole database.
# Downloaded once from Hugging Face on first use (~90 MB), then cached on your PC.
# Which model: see RERANKER_MODEL in config.py.

# Load ONCE when the file is imported (slow), then reuse -> same idea as in embeddings.py
_model = CrossEncoder(config.RERANKER_MODEL)


def rerank(question, hits):
    # hits: the chunks from search() -> returns the SAME chunks, best match first
    if not hits:
        return hits
    scores = _model.predict([(question, h["text"]) for h in hits])  # one score per (question, chunk) pair
    # zip pairs each score with its chunk; sort by score, highest first
    ranked = sorted(zip(scores, hits), key=lambda pair: pair[0], reverse=True)
    return [h for _, h in ranked]  # `_` = "I don't need this value" (the score)
