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


def count():
    # How many chunks are stored in total
    return _collection.count()


if __name__ == "__main__":
    from pdf_reader import extract_pages
    from chunker import chunk_pages
    from embeddings import embed_texts

    pdf = "data/uploads/Sample.pdf"
    chunks = chunk_pages(extract_pages(pdf))            # PDF -> pages -> chunks
    vectors = embed_texts([c["text"] for c in chunks])  # chunks -> vectors
    add_chunks(chunks, vectors, source="Sample.pdf")    # vectors -> ChromaDB

    print("Stored chunks:", count())
    first = _collection.get(ids=["Sample.pdf-p1-c0"])   # read one back to check
    print("Metadata:", first["metadatas"][0])
    print("Text:", first["documents"][0][:80], "...")
