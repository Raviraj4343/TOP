# Chat with your documents (RAG)

A small web app: upload a document, then ask questions about it in a chat. Answers come
**only from your documents** and cite the file and page (or slide) they used.

Built step by step as a learning project with **Retrieval-Augmented Generation (RAG)**.

## Features

- Upload **PDF, TXT, DOCX and PPTX** files (PDF pages and PowerPoint slides are cited by number)
- Chat with **one document** or **all of them** (dropdown), and **delete** documents
- **Follow-up questions** work ("how does *it* work?"): the chat remembers recent messages
- Ask about a **specific page or slide** ("summarize page 2")
- Says **"I don't know"** instead of guessing when the documents don't contain the answer
- Clear error messages for scanned, empty or damaged files

## Tech stack

| Part | Tool |
|---|---|
| Backend API | Python, FastAPI, Uvicorn |
| Reading files | PyMuPDF, python-docx, python-pptx |
| Embeddings + re-ranking | sentence-transformers (`all-MiniLM-L6-v2`, `ms-marco-MiniLM-L-6-v2`) |
| Vector database | ChromaDB (stored locally in `data/chroma_db`) |
| LLM | Groq API (`openai/gpt-oss-20b`, free tier) |
| Frontend | Plain HTML, CSS, JavaScript |
| Tests | pytest |

## Setup (Windows, cmd)

Requirements: **Python 3.11+** and a free **Groq API key** (https://console.groq.com/keys).

```cmd
git clone <your-repo-url>
cd TOP
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Then open `.env` and replace `your-groq-api-key-here` with your real key.

> The first start downloads two small AI models (~180 MB in total). This happens once; they are cached afterwards.

## Run

```cmd
venv\Scripts\activate
uvicorn main:app --reload --app-dir backend
```

Open **http://127.0.0.1:8000** to chat, or **http://127.0.0.1:8000/docs** for the interactive API page.

## Test

```cmd
python -m pytest -v
```

## How it works

```
UPLOAD   file ─► read text ─► cut into chunks ─► embed (text → numbers) ─► store in ChromaDB

ASK      question ─► (follow-up? rewrite into a full question)
                  ─► vector search: 20 candidate chunks   (fast, rough)
                  ─► re-ranker: keep the best 5            (slow, accurate)
                  ─► LLM writes the answer from those 5 chunks, citing file + page
```

Asking for "page N" / "slide N" skips the search and loads that page directly.

## Project structure

```
backend/
  main.py          FastAPI app: /upload, /ask, /documents, /health + serves the chat page
  config.py        ALL tunable settings: models, chunk size, TOP_K, folders
  file_reader.py   Reads PDF / TXT / DOCX / PPTX into [{"page", "text"}]
  chunker.py       Cuts text into overlapping chunks at natural boundaries
  embeddings.py    Turns text into vectors
  vector_store.py  ChromaDB: store, search, filter by file/page, delete
  reranker.py      Re-scores search results with a cross-encoder
  llm.py           Sends prompts to the LLM (Groq)
  rag.py           The pipeline: ingest, retrieve, build prompt, answer, chat memory
frontend/          index.html, style.css, script.js (the chat page)
tests/             pytest tests for the chunker and file readers
data/              uploads/ and chroma_db/ (created automatically, git-ignored)
```

## API

| Method | Path | Body / result |
|---|---|---|
| `POST` | `/upload` | form-data `file` → `{"filename", "chunks_stored"}` |
| `POST` | `/ask` | `{"question", "source"?, "history"?}` → `{"answer", ...}` |
| `GET` | `/documents` | → `{"documents": ["Sample.pdf", ...]}` |
| `DELETE` | `/documents/{name}` | → `{"deleted": name}` |
| `GET` | `/health` | → `{"status": "ok"}` |

## Configuration

Edit `backend/config.py`. Note:
- Changing `EMBEDDING_MODEL`, `CHUNK_SIZE` or `CHUNK_OVERLAP` only affects files uploaded **afterwards**: re-upload existing files.
- `TOP_K`, `CANDIDATES`, `LLM_MODEL` and chat-memory settings apply immediately (no re-upload).

## Known limitations

- **Scanned PDFs** (images of pages) aren't supported: no OCR.
- Old **.doc / .ppt** formats aren't supported (save as .docx / .pptx).
- **Single user, local only**: no accounts; everyone shares the same documents.
- Chat memory lives in the browser tab: refreshing starts a new conversation.
- The free Groq tier has rate limits; when busy, the app shows a "try again" message.
