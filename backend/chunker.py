import config

# Where we prefer to cut, best first: paragraph break, line break, end of sentence, space.
SEPARATORS = ["\n\n", "\n", ". ", " "]


def _find_cut(text, start, end):
    # Look for the LAST good separator in the second half of the chunk window,
    # so chunks never end mid-word and never become too small.
    window_start = start + (end - start) // 2
    for sep in SEPARATORS:
        pos = text.rfind(sep, window_start, end)  # rfind = search backwards (like lastIndexOf in JS)
        if pos != -1:
            return pos + len(sep)  # cut just AFTER the separator
    return end  # no good spot (e.g. one giant word/URL) -> fall back to a hard cut


def chunk_pages(pages, size=config.CHUNK_SIZE, overlap=config.CHUNK_OVERLAP):
    # size = max characters per chunk; overlap = roughly how much the next chunk repeats.
    # (Defaults come from config.py; a caller can still pass other values, e.g. in a test.)
    # Same output format as before: [{"page": 1, "chunk": 0, "text": "..."}]
    chunks = []
    for page in pages:
        text = page["text"]
        start, i = 0, 0
        while start < len(text):  # a while loop: each step can move a different distance now
            end = min(start + size, len(text))
            if end < len(text):  # not the last piece -> move the cut to a natural boundary
                end = _find_cut(text, start, end)

            chunk_text = text[start:end].strip()
            if chunk_text:  # skip pieces that are only whitespace
                chunks.append({"page": page["page"], "chunk": i, "text": chunk_text})
                i += 1
            if end >= len(text):
                break

            # Next chunk starts `overlap` characters back (so context isn't lost at the cut)...
            next_start = max(end - overlap, start + 1)
            # ...moved forward to the start of a word, so it never begins mid-word either.
            space = text.find(" ", next_start, end)
            start = space + 1 if space != -1 else next_start
    return chunks


if __name__ == "__main__":
    from file_reader import extract_document

    pages = extract_document("data/uploads/Sample.pdf")
    chunks = chunk_pages(pages)
    print("Chunks found:", len(chunks))
    print(chunks[0])
    print(chunks[1])
