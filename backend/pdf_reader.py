import pymupdf

def extract_pages(pdf_path):
    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            pages.append({"page": page_num, "text": text})
    
    return pages
    
    
if __name__ == "__main__":
    result = extract_pages("data/uploads/Sample.pdf")
    print("Pages found:", len(result))
    print(result[0])