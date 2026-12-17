from pathlib import Path

import chromadb

# Build an absolute path to TOP/data/chroma_db, based on where THIS file lives.
# (__file__ = backend/vector_store.py -> parent = backend -> parent = TOP)
# This works no matter which folder you run the command from.
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "chroma_db"

# PersistentClient saves everything to disk, so data survives restarts.
# Like MongoDB: client = the server connection, collection = a table/collection.
_client = chromadb.PersistentClient(path=str(DB_PATH))
_collection = _client.get_or_create_collection("pdf_chunks")


def add_chunks(chunks, vectors, source):
    # chunks:  [{"page": 1, "chunk": 0, "text": "..."}, ...]  (from chunk_pages)
    # vectors: one embedding per chunk, in the SAME order       (from embed_texts)
    # source:  the PDF's file name, so we know where each chunk came from

    # A unique, predictable ID per chunk, e.g. "Sample.pdf-p1-c0"
    ids = [f"{source}-p{c['page']}-c{c['chunk']}" for c in chunks]

    # upsert = insert, or update if the ID already exists -> re-running never duplicates
    _collection.upsert(
        ids=ids,
        embeddings=vectors,                            # the numbers (used for searching)
        documents=[c["text"] for c in chunks],         # the original text (returned to us later)
        metadatas=[{"source": source, "page": c["page"], "chunk": c["chunk"]} for c in chunks],
    )


def delete_source(source):
    # Remove EVERY chunk of one file -> like MongoDB deleteMany({ source: "notes.txt" })
    _collection.delete(where={"source": source})


def count():
    # How many chunks are stored in total
    return _collection.count()


def list_sources():
    # All distinct file names stored, e.g. ["Sample.pdf", "notes.txt"]
    # include=["metadatas"] -> fetch only the labels, not the text or the big vectors
    metas = _collection.get(include=["metadatas"])["metadatas"]
    return sorted({m["source"] for m in metas})  # {...} = a set -> removes duplicates


def get_page(page, source=None):
    # ALL chunks of one page (or slide), looked up by metadata, NOT by meaning.
    # Like MongoDB find({ page: 1, source: "Sample.pdf" }) -> no vectors involved.
    if source:
        where = {"$and": [{"page": page}, {"source": source}]}  # Chroma needs $and for 2 conditions
    else:
        where = {"page": page}
    r = _collection.get(where=where, include=["documents", "metadatas"])
    hits = [
        {"text": d, "page": m["page"], "source": m["source"], "chunk": m["chunk"], "distance": 0.0}
        for d, m in zip(r["documents"], r["metadatas"])
    ]
    # Chroma returns them in no fixed order -> sort so the page reads top to bottom
    return sorted(hits, key=lambda h: (h["source"], h["chunk"]))  # lambda = small arrow function


def search(query_vector, k=3, source=None):
    # Find the k stored chunks whose vectors are NEAREST to the question's vector.
    # source=None -> search ALL files; source="notes.txt" -> search only that file.
    # where= works like a MongoDB filter: find({ source: "notes.txt" })
    where = {"source": source} if source else None
    results = _collection.query(query_embeddings=[query_vector], n_results=k, where=where)

    # Chroma can search many questions at once, so every field is a list of lists.
    # We asked ONE question, so we take item [0] of each.
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]

    # zip = walk the 3 lists side by side; build one clean dict per match
    return [
        {"text": d, "page": m["page"], "source": m["source"], "distance": dist}
        for d, m, dist in zip(docs, metas, dists)
    ]


if __name__ == "__main__":
    from file_reader import extract_document
    from chunker import chunk_pages
    from embeddings import embed_texts

    pdf = "data/uploads/Sample.pdf"
    chunks = chunk_pages(extract_document(pdf))         # file -> pages -> chunks
    vectors = embed_texts([c["text"] for c in chunks])  # chunks -> vectors
    add_chunks(chunks, vectors, source="Sample.pdf")    # vectors -> ChromaDB

    print("Stored chunks:", count())

    # --- Step 5: search by meaning ---
    question = "What is the closed-book vs open-book exam analogy?"
    q_vec = embed_texts([question])[0]                  # question -> vector (same model!)
    print("\nQ:", question)
    for hit in search(q_vec, k=3):
        # lower distance = closer meaning
        print(f"\n[page {hit['page']}] distance={hit['distance']:.3f}")
        print(hit["text"][:150].replace("\n", " "), "...")
