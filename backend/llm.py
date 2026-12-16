import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Load secrets from TOP/.env into environment variables (like the dotenv package in Node).
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Google Gemini (free tier). Google's own library already knows the right URL,
# so we only hand it the API key. Fast + cheap "flash" model is plenty for Q&A.
MODEL = "gemini-3.5-flash"
_client = genai.Client(api_key=os.environ["TOP_API_KEY"])


def ask_llm(prompt):
    # Send the prompt, get the model's reply text back.
    # (Same function name as before -> rag.py doesn't need to change.)
    response = _client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


if __name__ == "__main__":
    print(ask_llm("Say hello in exactly 5 words."))
