import os
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

app = FastAPI(title="Matchmaking AI Backend")

# Allow your future frontend/website to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten this to your frontend domain later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKEND_KEY = os.getenv("AI_BACKEND_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

SYSTEM_PROMPT = (
    "You are a helpful, friendly AI matchmaking assistant. "
    "Give clear, concise, and practical answers tailored to the user's request."
)

client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None


class AskRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="User message for the AI")
    system_prompt: str | None = Field(
        default=None,
        description="Optional override for the assistant's instructions",
    )


@app.get("/")
def root():
    return {"status": "online", "service": "matchmaking-ai-backend"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "backend_key_set": bool(BACKEND_KEY),
        "gemini_key_set": bool(GEMINI_KEY),
        "model": MODEL_NAME,
    }


@app.post("/ask")
def ask(req: AskRequest, x_api_key: str | None = Header(default=None)):
    if not BACKEND_KEY or x_api_key != BACKEND_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not client:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY missing")

    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    try:
        res = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=req.system_prompt or SYSTEM_PROMPT,
            ),
        )
        return {"reply": res.text}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gemini error: {str(e)}")
