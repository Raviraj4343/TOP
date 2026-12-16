from chunker import chunk_pages
from embeddings import embed_texts
from llm import ask_llm
from pdf_reader import extract_pages
from vector_store import add_chunks, search


def ingest_pdf(pdf_path, source):
    # Steps 1-4 in one go: PDF -> pages -> chunks -> vectors -> ChromaDB
    chunks = chunk_pages(extract_pages(pdf_path))
    vectors = embed_texts([c["text"] for c in chunks])
    add_chunks(chunks, vectors, source=source)
    return len(chunks)  # handy to show the user how much was stored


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


def answer(question):
    # G in RAG: the full pipeline in 3 lines -> Retrieve, Augment, Generate
    hits = retrieve(question)
    prompt = build_prompt(question, hits)
    return ask_llm(prompt)


if __name__ == "__main__":
    question = "What is the closed-book vs open-book exam analogy?"
    print("Q:", question)
    print("A:", answer(question))
