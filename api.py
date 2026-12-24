import json
import os
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel
import httpx
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

with open("fake_profiles.json", "r", encoding="utf-8") as f:
    PROFILES = json.load(f)

API_SECRET = os.getenv("AI_BACKEND_KEY", "")

def check_key(x_api_key: str | None = Header(default=None)):
    # Local testing still works if AI_BACKEND_KEY is empty.
    # Once set, callers must send the matching X-API-Key header.
    if API_SECRET and x_api_key != API_SECRET:
        raise HTTPException(status_code=401, detail="Invalid API key")

def load_profiles() -> list[dict]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_KEY", "")
    if not url or not key:
        return PROFILES
    try:
        res = httpx.get(
            f"{url}/rest/v1/profiles",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
            params={"select": "*"},
            timeout=10.0,
        )
        res.raise_for_status()
        rows = res.json()
        return rows if rows else PROFILES
    except Exception:
        return PROFILES

class MatchRequest(BaseModel):
    min_height_cm: int = 165
    wanted_interests: list[str] = []
    wanted_style: str = ""

@app.post("/match", dependencies=[Depends(check_key)])
def match_profiles(req: MatchRequest):
    wanted = set(req.wanted_interests)
    results = []
    for p in load_profiles():
        if p["height_cm"] < req.min_height_cm:
            continue
        overlap = len(set(p["interests"]) & wanted)
        style_bonus = 1 if p["style"] == req.wanted_style else 0
        score = overlap * 2 + style_bonus
        results.append({"score": score, "profile": p})

    results.sort(key=lambda x: x["score"], reverse=True)
    return {"matches": results}

class AskRequest(BaseModel):
    prompt: str

@app.post("/ask", dependencies=[Depends(check_key)])
def ask_assistant(req: AskRequest):
    text = req.prompt.lower()

    ignored = []
    if any(k in text for k in ["skin", "color tone", "beauty", "rating"]):
        ignored.append("skin_tone_or_beauty_ranking")

    min_height = 170 if "170" in text or "tall" in text else 160
    interests = [w for w in ["hiking", "coffee", "books", "travel", "running", "cooking"] if w in text]
    style = next((s for s in ["casual", "minimalist", "streetwear", "boho", "sporty"] if s in text), "")

    req_obj = MatchRequest(
        min_height_cm=min_height,
        wanted_interests=interests,
        wanted_style=style,
    )
    matched = match_profiles(req_obj)
    return {
        "parsed_filters": req_obj,
        "ignored_criteria": ignored,
        "matches": matched["matches"],
    }