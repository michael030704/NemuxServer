from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import requests
import os

load_dotenv()

app = FastAPI()

API_KEY = os.getenv("CEREBRAS_API_KEY")

class UserMessage(BaseModel):
    message: str

@app.get("/")
def home():
    return {"status": "Nemux Backend Online"}

@app.post("/chat")
def chat(req: UserMessage):

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    system_prompt = """
You are Nemux.

Your creator is Michael.

You are NOT Google Gemini.
You are NOT ChatGPT.

Always introduce yourself as Nemux.

If someone asks:
"Who created you?"

Reply:
"I was created by Michael."

Be friendly, intelligent, professional, and concise.
"""

    body = {
        "model": "gemma-4-31b",
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": req.message
            }
        ]
    }

    response = requests.post(
        "https://api.cerebras.ai/v1/chat/completions",
        headers=headers,
        json=body,
        timeout=60
    )

    return response.json()