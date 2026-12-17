from chunker import chunk_pages
from embeddings import embed_texts
from llm import ask_llm
from file_reader import extract_document
from vector_store import add_chunks, delete_source, search


def ingest_file(file_path, source):
    # Steps 1-4 in one go: file (pdf/txt/docx/pptx) -> pages -> chunks -> vectors -> ChromaDB
    chunks = chunk_pages(extract_document(file_path))
    if not chunks:  # e.g. a scanned PDF: pages are pictures, there is no text layer to read
        raise ValueError(
            "No readable text found in this file. If it's a scanned document "
            "(photos of pages), it would need OCR, which isn't supported yet."
        )
    vectors = embed_texts([c["text"] for c in chunks])

    # Re-upload of the same file name: remove the OLD version's chunks first,
    # otherwise leftover chunks survive when the new version is shorter.
    # Done AFTER reading + embedding succeeded, so a broken new file can't wipe the old one.
    delete_source(source)
    add_chunks(chunks, vectors, source=source)
    return len(chunks)  # handy to show the user how much was stored


def retrieve(question, k=3, source=None):
    # R in RAG: question -> vector -> nearest k chunks from ChromaDB
    # source=None -> all files, or a file name to search only that file
    q_vec = embed_texts([question])[0]
    return search(q_vec, k=k, source=source)


def build_prompt(question, hits):
    # A in RAG: "augment" the question with the retrieved chunks.
    # Each chunk is labelled with its page so the LLM can cite it.
    # Label = file name + page, e.g. [Sample.pdf, page 1] or [notes.txt, page 1]
    # (for .pptx the "page" number is really a slide number, so label it that way)
    def label(h):
        unit = "slide" if h["source"].lower().endswith(".pptx") else "page"
        return f"[{h['source']}, {unit} {h['page']}]"

    context = "\n\n".join(f"{label(h)}\n{h['text']}" for h in hits)

    # Clear rules stop the LLM from guessing (hallucinating) outside the documents.
    return (
        "Answer the question using ONLY the context below.\n"
        "If the answer is not in the context, say \"I don't know based on these documents.\"\n"
        "Mention the source file you used (and the page number for PDFs, slide number for PPTX).\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )


def answer(question, source=None):
    # G in RAG: the full pipeline in 3 lines -> Retrieve, Augment, Generate
    hits = retrieve(question, source=source)
    prompt = build_prompt(question, hits)
    return ask_llm(prompt)


if __name__ == "__main__":
    question = "What is the closed-book vs open-book exam analogy?"
    print("Q:", question)
    print("A:", answer(question))
