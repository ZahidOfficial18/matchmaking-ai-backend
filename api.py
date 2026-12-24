import os
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from google import genai

app = FastAPI()

BACKEND_KEY = os.getenv("AI_BACKEND_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None


class AskRequest(BaseModel):
    prompt: str


@app.post("/ask")
def ask(req: AskRequest, x_api_key: str | None = Header(default=None)):
    if not BACKEND_KEY or x_api_key != BACKEND_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not client:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY missing")

    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=req.prompt,
    )
    return {"reply": res.text}
