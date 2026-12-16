import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

# Load secrets from TOP/.env into environment variables (like the dotenv package in Node).
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Groq (free tier): runs open models on very fast custom chips.
# Its library already knows Groq's URL, so we only hand it the API key.
MODEL = "openai/gpt-oss-20b"
_client = Groq(api_key=os.environ["TOP_API_KEY"])


def ask_llm(prompt):
    # Chat format: a list of messages, each with a role ("user") and content.
    # (Same function name as before -> rag.py and main.py don't need to change.)
    response = _client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    # The API can return several "choices"; we asked for one -> take [0].
    return response.choices[0].message.content


if __name__ == "__main__":
    print(ask_llm("Say hello in exactly 5 words."))
