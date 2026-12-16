import shutil
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from rag import answer, ingest_pdf

# Like `const app = express()` in Node.
app = FastAPI(title="Chat with PDF")

# TOP/data/uploads -> create it if missing (Git doesn't keep empty folders)
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# Describes the JSON body we expect: {"question": "..."}
# FastAPI checks it for us and returns a 422 error if it's missing/wrong type.
class AskRequest(BaseModel):
    question: str


@app.get("/health")  # Like app.get("/health", (req, res) => ...)
def health():
    return {"status": "ok"}  # Returning a dict = res.json(...)


@app.post("/ask")
def ask(req: AskRequest):
    # req.question is already validated text -> run the full RAG pipeline
    return {"question": req.question, "answer": answer(req.question)}


@app.post("/upload")
def upload(file: Annotated[UploadFile, File()]):  # like multer's upload.single("file") in Express
    # .name keeps only "report.pdf" from a sneaky name like "../../evil.pdf" (safety)
    filename = Path(file.filename).name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")  # 400 = client's fault

    # Save the uploaded bytes to data/uploads/<filename>
    save_path = UPLOAD_DIR / filename
    with open(save_path, "wb") as out:  # "wb" = write binary (PDFs aren't plain text)
        shutil.copyfileobj(file.file, out)

    chunks = ingest_pdf(str(save_path), source=filename)  # read -> chunk -> embed -> store
    return {"filename": filename, "chunks_stored": chunks}
