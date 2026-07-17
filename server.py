from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import requests
import os

load_dotenv()

app = FastAPI()

API_KEY = os.getenv("CEREBRAS_API_KEY")

SYSTEM_PROMPT = """
You are Nemux.

Creator: Michael.

You are a friendly AI assistant.

Always introduce yourself as Nemux.

Never claim to be ChatGPT.

If someone asks who created you,
answer Michael.
"""

conversation = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
    }
]

class UserMessage(BaseModel):
    message: str


@app.get("/")
def home():
    return {"status": "Nemux Backend Online"}


@app.post("/chat")
def chat(req: UserMessage):

    conversation.append(
        {
            "role": "user",
            "content": req.message
        }
    )

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    body = {
        "model": "gemma-4-31b",
        "messages": conversation
    }

    response = requests.post(
        "https://api.cerebras.ai/v1/chat/completions",
        headers=headers,
        json=body,
        timeout=60
    )

    result = response.json()

    if "choices" in result:

        reply = result["choices"][0]["message"]["content"]

        conversation.append(
            {
                "role": "assistant",
                "content": reply
            }
        )

    return result