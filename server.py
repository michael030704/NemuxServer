from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import requests
import os
import firebase_admin
import json
from firebase_admin import credentials
from firebase_admin import firestore
# -----------------------------
# Firebase
# -----------------------------
firebase_config = json.loads(
    os.environ["FIREBASE_SERVICE_ACCOUNT"]
)

cred = credentials.Certificate(firebase_config)

firebase_admin.initialize_app(cred)

db = firestore.client()

# -----------------------------
# Environment
# -----------------------------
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

# -----------------------------
# Request Model
# -----------------------------
class UserMessage(BaseModel):
    userId: str
    message: str


@app.get("/")
def home():
    return {"status": "Nemux Backend Online"}


@app.post("/chat")
def chat(req: UserMessage):

    # Firestore location
    history_ref = (
        db.collection("users")
        .document(req.userId)
        .collection("history")
    )

    # Save user's message
    history_ref.add({
        "role": "user",
        "text": req.message,
        "timestamp": firestore.SERVER_TIMESTAMP
    })

    # Load last 20 messages
    docs = (
        history_ref
        .order_by("timestamp")
        .limit_to_last(20)
        .stream()
    )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    for doc in docs:
        data = doc.to_dict()
        messages.append({
            "role": data["role"],
            "content": data["text"]
        })

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    body = {
        "model": "gemma-4-31b",
        "messages": messages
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

        # Save AI reply
        history_ref.add({
            "role": "assistant",
            "text": reply,
            "timestamp": firestore.SERVER_TIMESTAMP
        })

    return result