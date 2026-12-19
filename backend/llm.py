import os

from dotenv import load_dotenv
from groq import Groq

import config

# Load secrets from TOP/.env into environment variables (like the dotenv package in Node).
load_dotenv(config.ENV_FILE)

# Groq (free tier): runs open models on very fast custom chips.
# Its library already knows Groq's URL, so we only hand it the API key.
# Model + key name: see LLM_MODEL and LLM_API_KEY_NAME in config.py.
MODEL = config.LLM_MODEL
_client = Groq(api_key=os.environ[config.LLM_API_KEY_NAME])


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
