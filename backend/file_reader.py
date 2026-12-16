from pathlib import Path

import pymupdf
from docx import Document  # package name is "python-docx", but you import "docx"

# ONE list of allowed types, used by both main.py (/upload) and extract_document below.
ALLOWED_EXTENSIONS = (".pdf", ".txt", ".docx")


def extract_pages(pdf_path):
    # PDF: has real pages -> one dict per page
    pages = []
    with pymupdf.open(pdf_path) as doc:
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
    doc = Document(docx_path)
    text = "\n".join(p.text for p in doc.paragraphs)
    return [{"page": 1, "text": text.strip()}]


def extract_document(path):
    # Router: pick the right reader by file extension.
    # Every reader returns the SAME format: [{"page": ..., "text": ...}]
    ext = Path(path).suffix.lower()  # "Notes.DOCX" -> ".docx"
    if ext == ".pdf":
        return extract_pages(path)
    elif ext == ".txt":
        return extract_txt(path)
    elif ext == ".docx":
        return extract_docx(path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")  # like `throw new Error(...)` in JS


if __name__ == "__main__":
    result = extract_document("data/uploads/Sample.pdf")
    print("Pages found:", len(result))
    print(result[0])
