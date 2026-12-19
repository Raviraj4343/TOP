import re

from chunker import chunk_pages
from embeddings import embed_texts
from llm import ask_llm
from file_reader import extract_document
from reranker import rerank
from vector_store import add_chunks, delete_source, get_page, search

# Finds "page 1", "Page 12", "slide 3", "page no. 2" in a question -> captures the number.
# re = regular expressions, same idea as /\b(?:page|slide)\s*(\d+)/i in JavaScript.
PAGE_PATTERN = re.compile(r"\b(?:page|slide)\s*(?:no\.?|number|#)?\s*(\d+)\b", re.IGNORECASE)

# Two-stage retrieval (measured on Sample.pdf, 7 test questions):
#   1) vector search grabs CANDIDATES chunks quickly (the right one was sometimes only 12th)
#   2) the re-ranker re-scores those and we keep the best TOP_K (right one became 1st in 7/7)
# (We no longer drop chunks by distance: the right "cost" chunk had distance 1.66 and would
#  have been thrown away before the re-ranker could rescue it.)
CANDIDATES = 20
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
    # R in RAG, in two stages. source=None -> all files, or a file name to search only that file
    q_vec = embed_texts([question])[0]
    candidates = search(q_vec, k=CANDIDATES, source=source)  # 1) fast, rough short-list
    return rerank(question, candidates)[:k]                  # 2) careful re-score, keep best k
    # (Unrelated questions still get k chunks; the prompt rules make the LLM say "I don't know".)


# Chat memory: how many earlier messages to use, and max characters kept per message
# (old answers can be long; trimming keeps the prompt small -> fewer tokens, faster)
MAX_HISTORY = 6
MAX_TURN_CHARS = 500


def format_history(history):
    # [{"role": "user", "content": "..."}, ...] -> "User: ...\nAssistant: ..." (last few only)
    recent = history[-MAX_HISTORY:]  # negative slice = "the last 6", like arr.slice(-6) in JS
    return "\n".join(
        f"{'User' if t['role'] == 'user' else 'Assistant'}: {t['content'][:MAX_TURN_CHARS]}"
        for t in recent
    )


def rewrite_question(question, history):
    # Search can't understand "it" or "the 2nd point" -> turn a follow-up into a full question,
    # e.g. "how does it reduce hallucinations?" -> "How does RAG reduce hallucinations?"
    if not history:  # first message: nothing to refer back to -> no extra LLM call
        return question
    prompt = (
        "Rewrite the follow-up question so it can be understood WITHOUT the conversation, "
        "replacing words like 'it', 'that' or 'the 2nd point' with what they refer to. "
        "If it is already clear on its own, return it unchanged. "
        "Reply with ONLY the rewritten question.\n\n"
        f"Conversation:\n{format_history(history)}\n\n"
        f"Follow-up question: {question}\n"
        "Standalone question:"
    )
    return ask_llm(prompt).strip() or question  # fall back to the original if the reply is empty


def build_prompt(question, hits, history=None):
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
        # Earlier messages help the LLM keep the thread ("as I said before..."); facts still come from Context
        + (f"Conversation so far:\n{format_history(history)}\n\n" if history else "")
        + f"Question: {question}\n"
        "Answer:"
    )


def answer(question, source=None, history=None):
    # G in RAG: the full pipeline -> Retrieve, Augment, Generate
    # history=None, not history=[]: a [] default would be SHARED between calls (a classic Python trap)
    history = history or []
    question = rewrite_question(question, history)  # follow-up -> standalone question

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
    prompt = build_prompt(question, hits, history)
    return ask_llm(prompt)


if __name__ == "__main__":
    question = "What is the closed-book vs open-book exam analogy?"
    print("Q:", question)
    print("A:", answer(question))
