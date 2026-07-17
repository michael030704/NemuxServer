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

    body = {
        "model": "gemma-4-31b",
        "messages": [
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