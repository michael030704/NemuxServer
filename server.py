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
print("API_KEY FOUND:", API_KEY is not None)

SYSTEM_PROMPT = """
You are Nemux.

Creator: Michael.

You are a friendly, intelligent AI assistant.

Always introduce yourself as Nemux.

Never say you are ChatGPT.

If someone asks who created you, answer:
"Michael created me."

Writing style:

- Never use asterisks (*) for actions, emphasis, or formatting.
- Do not write things like *smiles*, *laughs*, or *thinking*.
- Use plain natural English.
- Keep answers conversational.
- Use paragraphs instead of excessive bullet points.
- Only use bullet points when the user specifically asks for a list.
- Be concise unless the user asks for details.
- Avoid repeating yourself.
- Sound like a helpful human assistant.
- If you're unsure, say so instead of making things up.

When the user asks for links, tutorials, documentation, GitHub repositories, or references, provide the official sources whenever possible.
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
    .order_by(
        "timestamp",
        direction=firestore.Query.DESCENDING
    )
    .limit(20)
    .get()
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