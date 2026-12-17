import io
from pathlib import Path

import pymupdf
from docx import Document  # package name is "python-docx", but you import "docx"
from pptx import Presentation  # package name is "python-pptx", but you import "pptx"

# ONE list of allowed types, used by both main.py (/upload) and extract_document below.
ALLOWED_EXTENSIONS = (".pdf", ".txt", ".docx", ".pptx")


def extract_pdf(pdf_path):
    # PDF: has real pages -> one dict per page
    pages = []
    # Read the bytes into memory first (the file is closed right away), then parse from memory.
    # Why: if parsing fails, Windows would otherwise keep the file locked and we couldn't delete it.
    data = Path(pdf_path).read_bytes()
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            pages.append({"page": page_num, "text": text})

    return pages


def extract_txt(txt_path):
    # TXT: already plain text, no pages -> whole file = "page 1" (the chunker still splits it)
    # errors="ignore" skips odd bytes instead of crashing on a badly-encoded file
    text = Path(txt_path).read_text(encoding="utf-8", errors="ignore")
    return [{"page": 1, "text": text.strip()}]


def extract_docx(docx_path):
    # DOCX: a list of paragraphs, no stored page numbers -> join them as "page 1"
    # io.BytesIO = an in-memory "file" -> same no-lock reason as in extract_pdf
    doc = Document(io.BytesIO(Path(docx_path).read_bytes()))
    text = "\n".join(p.text for p in doc.paragraphs)
    return [{"page": 1, "text": text.strip()}]


def extract_pptx(pptx_path):
    # PPTX: each SLIDE becomes one "page" -> the LLM can cite "slide 3" like a PDF page.
    # A slide is a set of "shapes" (text boxes, titles, tables, pictures...).
    prs = Presentation(io.BytesIO(Path(pptx_path).read_bytes()))  # in-memory, no file lock
    pages = []
    for slide_num, slide in enumerate(prs.slides, start=1):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:  # titles, text boxes, bullet lists
                parts.append(shape.text_frame.text)
            elif shape.has_table:  # tables: one line per row, cells joined by " | "
                for row in shape.table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
        # Speaker notes often hold the real explanation behind short bullet points
        if slide.has_notes_slide:
            parts.append(slide.notes_slide.notes_text_frame.text)

        text = "\n".join(p for p in parts if p.strip()).strip()  # drop empty bits
        if text:  # skip slides with no text at all (e.g. only a picture)
            pages.append({"page": slide_num, "text": text})
    return pages


def extract_document(path):
    # Router: pick the right reader by file extension.
    # Every reader returns the SAME format: [{"page": ..., "text": ...}]
    ext = Path(path).suffix.lower()  # "Notes.DOCX" -> ".docx"
    if ext == ".pdf":
        return extract_pdf(path)
    elif ext == ".txt":
        return extract_txt(path)
    elif ext == ".docx":
        return extract_docx(path)
    elif ext == ".pptx":
        return extract_pptx(path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")  # like `throw new Error(...)` in JS


if __name__ == "__main__":
    result = extract_document("data/uploads/Sample.pdf")
    print("Pages found:", len(result))
    print(result[0])
