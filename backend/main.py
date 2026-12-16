from fastapi import FastAPI
from pydantic import BaseModel

from rag import answer

# Like `const app = express()` in Node.
app = FastAPI(title="Chat with PDF")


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
