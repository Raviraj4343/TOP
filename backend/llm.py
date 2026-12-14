import os
from pathlib import Path

from dotenv import load_dotenv
from ollama import Client

# Load secrets from TOP/.env into environment variables (like the dotenv package in Node).
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Ollama Cloud: the model runs on Ollama's servers; your API key proves who you are.
MODEL = "gpt-oss:20b"
_client = Client(
    host="https://ollama.com",
    headers={"Authorization": "Bearer " + os.environ["API_KEY"]},
)


def ask_llm(prompt):
    # Send one user message, get the model's reply text back.
    response = _client.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.message.content


if __name__ == "__main__":
    print(ask_llm("Say hello in exactly 5 words."))
