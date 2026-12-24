
import os

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

app = FastAPI(title="AI Customer Support Backend")

# Frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKEND_KEY = os.getenv("AI_BACKEND_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

# Customer Support AI Instructions
SUPPORT_PROMPT = """
You are a professional AI Customer Support Assistant.

Your responsibilities:
1. Greet customers politely.
2. Understand customer questions.
3. Provide clear and helpful answers.
4. Help with orders, refunds, returns and products.
5. Ask for more information when necessary.
6. Be friendly, patient and professional.
7. If you cannot solve an issue, recommend contacting human support.

Important rules:
- Never invent order status or transaction information.
- Never make up company policies.
- If business information is unavailable, ask the customer for clarification.
- Keep answers simple and concise.
"""

class AskRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    system_prompt: str | None = None


class SupportRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


@app.get("/")
def root():
    return {
        "status": "online",
        "service": "AI Customer Support Backend"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "backend_key_set": bool(BACKEND_KEY),
        "gemini_key_set": bool(GEMINI_KEY),
        "model": MODEL_NAME
    }


# Existing protected AI endpoint
@app.post("/ask")
def ask(
    req: AskRequest,
    x_api_key: str | None = Header(default=None)
):
    if not BACKEND_KEY or x_api_key != BACKEND_KEY:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized"
        )

    if not client:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY missing"
        )

    prompt = req.prompt.strip()

    if not prompt:
        raise HTTPException(
            status_code=400,
            detail="Prompt cannot be empty"
        )

    try:
        res = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=req.system_prompt or SUPPORT_PROMPT
            ),
        )

        return {"reply": res.text}

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini error: {str(e)}"
        )


# New Customer Support endpoint
@app.post("/support-chat")
def support_chat(req: SupportRequest):

    if not client:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key missing"
        )

    message = req.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction=SUPPORT_PROMPT
            ),
        )

        return {
            "reply": response.text or "Sorry, I couldn't generate a response."
        }

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini error: {str(e)}"
        )
