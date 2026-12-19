import logging
import shutil
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from file_reader import ALLOWED_EXTENSIONS
from rag import answer, ingest_file
from vector_store import delete_source, list_sources

# Like `const app = express()` in Node.
app = FastAPI(title="Chat with PDF")

# A logger prints errors in the server terminal (for YOU, the developer) -> like console.error
log = logging.getLogger("uvicorn.error")

# TOP/data/uploads -> create it if missing (Git doesn't keep empty folders)
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# Describes the JSON body we expect: {"question": "...", "source": "notes.txt" (optional)}
# FastAPI checks it for us and returns a 422 error if it's missing/wrong type.
class Turn(BaseModel):
    # One earlier chat message: who said it + what was said
    role: Literal["user", "assistant"]  # only these two words are accepted (else 422)
    content: str


class AskRequest(BaseModel):
    question: str
    source: str | None = None  # optional: None (or left out) = search ALL documents
    history: list[Turn] = []  # optional: earlier messages, oldest first (empty = fresh chat)


@app.get("/health")  # Like app.get("/health", (req, res) => ...)
def health():
    return {"status": "ok"}  # Returning a dict = res.json(...)


@app.get("/documents")
def documents():
    # File names the user can chat with -> the page will use this to fill a dropdown
    return {"documents": list_sources()}


@app.delete("/documents/{name}")  # {name} = URL parameter, like "/documents/:name" in Express
def delete_document(name: str):
    if name not in list_sources():
        raise HTTPException(status_code=404, detail=f"No document named '{name}'")

    delete_source(name)  # 1) remove its chunks from ChromaDB

    # 2) remove the original file from data/uploads.
    # Path(name).name = bare file name only, so "../../x" can't delete files outside the folder.
    # missing_ok=True -> no error if the file was already gone (like fs.rm(..., { force: true }))
    (UPLOAD_DIR / Path(name).name).unlink(missing_ok=True)

    return {"deleted": name}


@app.post("/ask")
def ask(req: AskRequest):
    # Unknown file name -> 404 "Not Found" (client's fault) instead of a confusing answer
    if req.source and req.source not in list_sources():
        raise HTTPException(status_code=404, detail=f"No document named '{req.source}'")

    # req.question is already validated text -> run the full RAG pipeline
    try:
        # model_dump() turns each Turn object into a plain dict: {"role": ..., "content": ...}
        history = [t.model_dump() for t in req.history]
        reply = answer(req.question, source=req.source, history=history)
    except Exception as err:  # e.g. the LLM is busy (503), rate limit hit, no internet...
        # Full details go to the terminal for you; a short, friendly message goes to the user.
        log.exception("Failed to answer question: %s", err)
        raise HTTPException(  # 503 = "Service Unavailable": server-side, try again later
            status_code=503,
            detail="The AI service is busy or unavailable right now. Please try again in a moment.",
        ) from err
    return {"question": req.question, "source": req.source, "answer": reply}


@app.post("/upload")
def upload(file: Annotated[UploadFile, File()]):  # like multer's upload.single("file") in Express
    # .name keeps only "report.pdf" from a sneaky name like "../../evil.pdf" (safety)
    filename = Path(file.filename).name
    # endswith() accepts a TUPLE -> True if the name ends with ANY of them
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(  # 400 = client's fault
            status_code=400,
            detail=f"Only these file types are allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Save to a TEMPORARY name first, so a broken re-upload can't overwrite a good file.
    # (keeps the extension, e.g. ".tmp-notes.pdf", so the right reader is still chosen)
    save_path = UPLOAD_DIR / filename
    tmp_path = UPLOAD_DIR / f".tmp-{filename}"
    with open(tmp_path, "wb") as out:  # "wb" = write binary (PDF/DOCX aren't plain text)
        shutil.copyfileobj(file.file, out)

    try:
        chunks = ingest_file(str(tmp_path), source=filename)  # read -> chunk -> embed -> store
    except ValueError as err:  # our own clear message, e.g. "No readable text found..."
        tmp_path.unlink(missing_ok=True)  # throw the temp file away
        raise HTTPException(status_code=422, detail=str(err)) from err  # 422 = file can't be processed
    except Exception as err:  # library errors, e.g. a damaged or password-protected file
        tmp_path.unlink(missing_ok=True)
        log.exception("Failed to read uploaded file %s", filename)  # details for you, in the terminal
        raise HTTPException(
            status_code=422,
            detail="Could not read this file. It may be damaged or password-protected.",
        ) from err

    tmp_path.replace(save_path)  # success -> temp file becomes the real file (overwrites old version)
    return {"filename": filename, "chunks_stored": chunks}


# Serve the chat page (TOP/frontend) at "/" -> like app.use(express.static("frontend")).
# html=True makes "/" return index.html. Keep this LAST: it catches every URL,
# so routes defined above (/ask, /upload, /health) must be matched first.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
