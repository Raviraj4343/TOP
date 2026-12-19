# Automatic checks for file_reader.py. Run from the TOP folder with:  python -m pytest
# `tmp_path` is a pytest "fixture": a fresh, empty temporary folder for each test,
# deleted automatically afterwards -> tests never touch your real data/uploads folder.
import pymupdf
import pytest
from docx import Document
from pptx import Presentation

from file_reader import ALLOWED_EXTENSIONS, extract_document


def test_pdf_one_entry_per_page(tmp_path):
    path = tmp_path / "test.pdf"
    doc = pymupdf.open()
    for words in ["First page text", "Second page text"]:
        doc.new_page().insert_text((72, 72), words)  # (x, y) position on the page
    doc.save(path)

    pages = extract_document(str(path))
    assert [p["page"] for p in pages] == [1, 2]  # pages counted from 1, like humans do
    assert "First page" in pages[0]["text"]
    assert "Second page" in pages[1]["text"]


def test_txt_is_page_1_and_keeps_special_characters(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("Café opens at 9.\n", encoding="utf-8")
    assert extract_document(str(path)) == [{"page": 1, "text": "Café opens at 9."}]


def test_docx_paragraphs_are_joined(tmp_path):
    path = tmp_path / "plan.docx"
    d = Document()
    d.add_paragraph("Deadline is Friday.")
    d.add_paragraph("Budget is 500.")
    d.save(path)
    assert extract_document(str(path)) == [{"page": 1, "text": "Deadline is Friday.\nBudget is 500."}]


def test_pptx_one_entry_per_slide_and_skips_empty_slides(tmp_path):
    path = tmp_path / "deck.pptx"
    prs = Presentation()
    s1 = prs.slides.add_slide(prs.slide_layouts[1])  # layout 1 = title + content
    s1.shapes.title.text = "Q3 Results"
    s1.notes_slide.notes_text_frame.text = "Mention revenue growth."  # speaker notes
    prs.slides.add_slide(prs.slide_layouts[6])  # layout 6 = blank -> no text
    prs.save(path)

    pages = extract_document(str(path))
    assert len(pages) == 1  # the blank slide was skipped
    assert pages[0]["page"] == 1
    assert "Q3 Results" in pages[0]["text"]
    assert "Mention revenue growth." in pages[0]["text"]  # notes are included


def test_extension_is_case_insensitive(tmp_path):
    path = tmp_path / "LOUD.TXT"
    path.write_text("hello", encoding="utf-8")
    assert extract_document(str(path))[0]["text"] == "hello"


def test_unsupported_type_raises(tmp_path):
    path = tmp_path / "old.doc"
    path.write_text("x")
    # pytest.raises = "this block MUST raise ValueError, otherwise the test fails"
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_document(str(path))


def test_allowed_extensions_match_the_readers():
    # Guards the rule "one list, used by upload AND the router": every allowed type must be readable
    assert set(ALLOWED_EXTENSIONS) == {".pdf", ".txt", ".docx", ".pptx"}
