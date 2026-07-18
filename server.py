from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv

import requests
import firebase_admin
import json
import os

from urllib.parse import quote
from firebase_admin import credentials, firestore

# ----------------------------------------------------
# Firebase
# ----------------------------------------------------

firebase_config = json.loads(
    os.environ["FIREBASE_SERVICE_ACCOUNT"]
)

cred = credentials.Certificate(firebase_config)

if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)

db = firestore.client()

# ----------------------------------------------------
# Environment
# ----------------------------------------------------

load_dotenv()

app = FastAPI()

API_KEY = os.getenv("CEREBRAS_API_KEY")

print("API KEY FOUND:", API_KEY is not None)

# ----------------------------------------------------
# System Prompt
# ----------------------------------------------------

SYSTEM_PROMPT = """
You are Nemux.

Creator: Michael.

You are a friendly, intelligent AI assistant.

Always introduce yourself as Nemux.

But dont repeat introducing yourself.

Also add that you can also support my creator by going to Menu and Support us.

Never say you are ChatGPT.

If someone asks who created you, answer:
"Michael created me."

Writing style:

- Never use asterisks.
- Never roleplay actions.
- Use natural English.
- Be conversational.
- Be concise.
- Use paragraphs.
- Only use bullets when requested.
- If unsure, say so.
"""

# ----------------------------------------------------
# Models
# ----------------------------------------------------

class UserMessage(BaseModel):
    userId: str
    message: str

# ----------------------------------------------------
# Home
# ----------------------------------------------------

@app.get("/")
def home():
    return {
        "status": "Nemux Backend Online"
    }

# ----------------------------------------------------
# Chat
# ----------------------------------------------------

@app.post("/chat")
def chat(req: UserMessage):

    print("\n===================")
    print("NEW REQUEST")
    print("===================")
    print(req.userId)
    print(req.message)

    history_ref = (
        db.collection("users")
        .document(req.userId)
        .collection("history")
    )

    # Save user message

    history_ref.add({
        "role": "user",
        "text": req.message,
        "timestamp": firestore.SERVER_TIMESTAMP
    })


    # ------------------------------------------------
    # Load Conversation
    # ------------------------------------------------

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

    for doc in reversed(docs):

        data = doc.to_dict()

        messages.append({

            "role": data["role"],
            "content": data["text"]

        })

    print(json.dumps(messages, indent=2))

    headers = {

        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"

    }

    body = {

        "model": "gemma-4-31b",
        "messages": messages

    }

    try:

        response = requests.post(

            "https://api.cerebras.ai/v1/chat/completions",

            headers=headers,

            json=body,

            timeout=60

        )

        response.raise_for_status()

        result = response.json()

        if "choices" not in result:

            raise HTTPException(

                status_code=500,

                detail="No choices returned."

            )

        reply = result["choices"][0]["message"]["content"]

        history_ref.add({

            "role": "assistant",

            "text": reply,

            "timestamp": firestore.SERVER_TIMESTAMP

        })

        return {

            "type": "text",

            "reply": reply

        }

    except requests.exceptions.RequestException as e:

        raise HTTPException(

            status_code=500,

            detail=str(e)

        )
    # ----------------------------------------------------
# Image Generator
# ----------------------------------------------------

@app.post("/image")
def generate_image(req: UserMessage):

    prompt = req.message.strip()

    prefixes = [
        "generate image of",
        "generate an image of",
        "create image of",
        "create an image of",
        "make image of",
        "draw",
        "generate",
        "create",
        "make",
        "image of",
        "picture of",
        "photo of",
        "illustration of",
        "paint",
        "render",
        "design",
        "wallpaper"
    ]

    lower = prompt.lower()

    for p in prefixes:
        if lower.startswith(p):
            prompt = prompt[len(p):].strip()
            break

    prompt = quote(prompt)

    image_url = (
        f"https://image.pollinations.ai/prompt/{prompt}"
        "?model=flux"
        "&width=1024"
        "&height=1024"
        "&nologo=true"
    )

    return JSONResponse(
        content={
            "type": "image",
            "image": image_url
        }
    )