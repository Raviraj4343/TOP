from embeddings import embed_texts
from vector_store import search


def retrieve(question, k=3):
    # R in RAG: question -> vector -> nearest k chunks from ChromaDB
    q_vec = embed_texts([question])[0]
    return search(q_vec, k=k)


def build_prompt(question, hits):
    # A in RAG: "augment" the question with the retrieved chunks.
    # Each chunk is labelled with its page so the LLM can cite it.
    context = "\n\n".join(f"[Page {h['page']}]\n{h['text']}" for h in hits)

    # Clear rules stop the LLM from guessing (hallucinating) outside the PDF.
    return (
        "Answer the question using ONLY the context below.\n"
        "If the answer is not in the context, say \"I don't know based on this PDF.\"\n"
        "Mention the page number(s) you used.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )


if __name__ == "__main__":
    question = "What is the closed-book vs open-book exam analogy?"
    hits = retrieve(question)
    print(build_prompt(question, hits))  # this exact text will be sent to the LLM next step
