def chunk_pages(pages, size=500, overlap=100):
    chunks = []
    step = size - overlap
    for page in pages:
        text = page["text"]
        for i, start in enumerate(range(0, len(text), step)):
            chunk_text = text[start:start + size]
            chunks.append({"page":page["page"], "chunk": i, "text": chunk_text})
            if start + size >= len(text):
                break
    return chunks

if __name__ == "__main__":
    from file_reader import extract_document
    
    pages = extract_document("data/uploads/Sample.pdf")
    chunks = chunk_pages(pages)
    print("Chunks found:", len(chunks))
    print(chunks[0])
    print(chunks[1])