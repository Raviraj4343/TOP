# Automatic checks for chunker.py. Run from the TOP folder with:  python -m pytest
# pytest finds every function whose name starts with "test_" and runs it.
# `assert X` = "X must be true, otherwise this test FAILS" (like expect(X).toBe(true) in Jest).
from chunker import chunk_pages

# A realistic page: several sentences, long enough to need many chunks.
SENTENCE = "Retrieval augmented generation finds relevant text before answering. "
LONG_TEXT = SENTENCE * 20  # ~1400 characters


def make_pages(text, page=1):
    # chunk_pages expects the same format file_reader returns
    return [{"page": page, "text": text}]


def test_short_text_is_one_chunk():
    chunks = chunk_pages(make_pages("Hello world."), size=100, overlap=20)
    assert len(chunks) == 1
    assert chunks[0]["text"] == "Hello world."


def test_text_exactly_size_long_is_one_chunk():
    # Edge case: exactly AT the limit -> 1 chunk (an off-by-one bug could make 2)
    text = "a" * 100
    chunks = chunk_pages(make_pages(text), size=100, overlap=20)
    assert len(chunks) == 1
    assert chunks[0]["text"] == text


def test_empty_text_gives_no_chunks():
    # e.g. a blank or scanned page -> nothing to store
    assert chunk_pages(make_pages(""), size=100, overlap=20) == []
    assert chunk_pages(make_pages("   \n  "), size=100, overlap=20) == []


def test_chunks_are_never_bigger_than_size():
    chunks = chunk_pages(make_pages(LONG_TEXT), size=100, overlap=20)
    assert len(chunks) > 1  # long text really was split
    for c in chunks:
        assert len(c["text"]) <= 100


def test_no_chunk_starts_or_ends_mid_word():
    # The bug we fixed in step 14: old chunks ended like "...LLMs (su"
    words = set(LONG_TEXT.split())  # every whole word that exists in the text
    for c in chunk_pages(make_pages(LONG_TEXT), size=100, overlap=20):
        parts = c["text"].split()
        assert parts[0] in words, f"chunk starts mid-word: {c['text'][:30]!r}"
        assert parts[-1] in words, f"chunk ends mid-word: {c['text'][-30:]!r}"


def test_page_number_and_chunk_index_are_kept():
    chunks = chunk_pages(make_pages(LONG_TEXT, page=7), size=100, overlap=20)
    assert all(c["page"] == 7 for c in chunks)  # all() = every item is True
    assert [c["chunk"] for c in chunks] == list(range(len(chunks)))  # 0, 1, 2, ... in order


def test_neighbouring_chunks_overlap():
    # Overlap = the end of one chunk is repeated at the start of the next (no context lost at cuts)
    chunks = chunk_pages(make_pages(LONG_TEXT), size=100, overlap=30)
    for a, b in zip(chunks, chunks[1:]):  # pairs: (0,1), (1,2), (2,3)...
        first_word_of_b = b["text"].split()[0]
        assert first_word_of_b in a["text"], "next chunk should repeat words from the previous one"


def test_no_words_are_lost():
    # Every word of the page must appear in at least one chunk
    chunks = chunk_pages(make_pages(LONG_TEXT), size=100, overlap=20)
    all_chunk_words = set(" ".join(c["text"] for c in chunks).split())
    assert set(LONG_TEXT.split()) <= all_chunk_words  # <= on sets = "is contained in"
