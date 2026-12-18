import re

from chunker import chunk_pages
from embeddings import embed_texts
from llm import ask_llm
from file_reader import extract_document
from vector_store import add_chunks, delete_source, get_page, search

# Finds "page 1", "Page 12", "slide 3", "page no. 2" in a question -> captures the number.
# re = regular expressions, same idea as /\b(?:page|slide)\s*(\d+)/i in JavaScript.
PAGE_PATTERN = re.compile(r"\b(?:page|slide)\s*(?:no\.?|number|#)?\s*(\d+)\b", re.IGNORECASE)

# Chunks FURTHER than this from the question are treated as "not related" and dropped.
# Measured on our data: on-topic questions scored ~0.5-1.4, off-topic ones 1.7+.
# Lower = stricter (fewer, closer chunks); higher = looser. Re-check if you change the embedding model!
MAX_DISTANCE = 1.5

# How many chunks to fetch per question. Measured on Sample.pdf: the right chunk was in the
# top 3 for 5/7 test questions, in the top 5 for 6/7 -> 5 catches more, MAX_DISTANCE trims extras.
TOP_K = 5

NOT_FOUND = "I don't know based on these documents."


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


def retrieve(question, k=TOP_K, source=None):
    # R in RAG: question -> vector -> nearest k chunks from ChromaDB
    # source=None -> all files, or a file name to search only that file
    q_vec = embed_texts([question])[0]
    hits = search(q_vec, k=k, source=source)
    # search() ALWAYS returns k chunks, even unrelated ones -> drop the far-away extras...
    close = [h for h in hits if h["distance"] <= MAX_DISTANCE]  # like hits.filter(...) in JS
    # ...but if NOTHING is close (greetings like "hi", or broad asks like "main points",
    # which match the whole document but no single chunk), keep the best ones and let the
    # LLM decide: it understands intent far better than a distance number.
    return close or hits  # `a or b` = a if a is non-empty, else b (like `a.length ? a : b` in JS)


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
        f"If the answer is not in the context, say exactly \"{NOT_FOUND}\" (no source needed).\n"
        "Exception: if the user only greets you or makes small talk (e.g. \"hi\", \"can we talk\"), "
        "reply briefly and kindly, and invite them to ask about their documents (no source needed).\n"
        "Mention the source file you used (and the page number for PDFs, slide number for PPTX).\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )


def answer(question, source=None):
    # G in RAG: the full pipeline -> Retrieve, Augment, Generate
    match = PAGE_PATTERN.search(question)
    if match:
        # The user named a LOCATION ("page 1"), not a topic -> open that page directly
        page = int(match.group(1))  # group(1) = the captured number, as text -> int
        hits = get_page(page, source=source)
        if not hits:
            return f"I couldn't find page/slide {page} in the selected document(s)."
    else:
        hits = retrieve(question, source=source)  # normal case: search by meaning

    if not hits:  # no documents stored at all -> nothing to read; skip the LLM call
        return "No documents yet. Upload a file first, then ask me about it."
    prompt = build_prompt(question, hits)
    return ask_llm(prompt)


if __name__ == "__main__":
    question = "What is the closed-book vs open-book exam analogy?"
    print("Q:", question)
    print("A:", answer(question))
