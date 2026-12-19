# ONE place for every setting you might want to tune or swap.
# Other files do `import config` and read e.g. config.TOP_K, so a change here applies everywhere.
# (Like a config.js / .env-style settings module in a Node project.)
from pathlib import Path

# ---------- Folders ----------
# This file is TOP/backend/config.py -> parent = backend -> parent = TOP
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"  # original uploaded files
DB_PATH = BASE_DIR / "data" / "chroma_db"  # ChromaDB's files (vectors + text)
FRONTEND_DIR = BASE_DIR / "frontend"  # the chat page
ENV_FILE = BASE_DIR / ".env"  # secrets (API key) - never commit this file

# ---------- Models ----------
# Changing EMBEDDING_MODEL means every document must be re-uploaded (old vectors won't match)!
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # text -> 384 numbers (fast; bigger models tested no better)
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"  # re-scores (question, chunk) pairs
LLM_MODEL = "openai/gpt-oss-20b"  # Groq model that writes the answers
LLM_API_KEY_NAME = "TOP_API_KEY"  # the variable NAME in .env that holds the key

# ---------- Chunking ----------
# New values only affect files uploaded AFTER the change (re-upload old ones to re-chunk them).
CHUNK_SIZE = 500  # max characters per chunk
CHUNK_OVERLAP = 100  # roughly how many characters the next chunk repeats

# ---------- Retrieval ----------
# Measured on Sample.pdf (7 test questions): vector search alone put the right chunk 1st-12th;
# fetching 20 and re-ranking put it 1st in 7/7.
CANDIDATES = 20  # stage 1: chunks fetched by vector search (fast, rough)
TOP_K = 5  # stage 2: best chunks kept after re-ranking and sent to the LLM

# ---------- Chat memory ----------
MAX_HISTORY = 6  # earlier messages used for follow-up questions
MAX_TURN_CHARS = 500  # each old message is trimmed to this (keeps prompts small)
