from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import json
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List
import uuid
from datetime import datetime, timezone
from audio_engine import TrapBeatEngine
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

BEATS_DIR = Path("/tmp/beats")
BEATS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()
api_router = APIRouter(prefix="/api")

beat_engine = TrapBeatEngine()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BeatGenerateRequest(BaseModel):
    bpm: int = Field(default=140, ge=60, le=200)
    duration: int = Field(default=8, ge=4, le=60)
    mood: str = Field(default="dark")


class BeatResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    bpm: int
    duration: int
    mood: str
    key: str
    created_at: str
    waveform_data: List[float]
    filename: str


async def generate_composition_with_ai(bpm, duration_seconds, mood):
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    if not api_key:
        raise ValueError("No API key available")

    steps_per_beat = 4
    beats_per_bar = 4
    steps_per_bar = steps_per_beat * beats_per_bar
    step_duration = 60.0 / bpm / steps_per_beat
    total_steps = int(duration_seconds / step_duration)
    total_steps = max((total_steps // steps_per_bar) * steps_per_bar, steps_per_bar)
    num_bars = total_steps // steps_per_bar

    chat = LlmChat(
        api_key=api_key,
        session_id=f"beat-{uuid.uuid4()}",
        system_message="You are a professional trap music producer. Generate beat patterns as JSON. Return ONLY valid JSON, no markdown, no explanation."
    )
    chat.with_model("openai", "gpt-4o-mini")

    prompt = f"""Generate a trap beat composition:
- BPM: {bpm}, Mood: {mood}, Steps: {total_steps} ({num_bars} bars x {steps_per_bar} steps)

Return JSON:
{{"kick_pattern":[{total_steps} values 0/1],"snare_pattern":[{total_steps} values 0/1],"hihat_pattern":[{total_steps} values 0=off/1=closed/2=open/3=roll],"bass_notes":[{total_steps} MIDI 0/24-48],"melody_notes":[{total_steps} MIDI 0/48-84],"key":"X minor"}}

Rules: kick on 1&3 with variations, snare on 2&4, fast hihats with rolls, deep 808 bass, catchy {mood} melody. ONLY JSON."""

    user_msg = UserMessage(text=prompt)
    response = await chat.send_message(user_msg)

    text = response.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:])
        if "```" in text:
            text = text[:text.rfind("```")]
    if text.startswith("json"):
        text = text[4:]

    composition = json.loads(text.strip())
    composition['total_steps'] = total_steps
    composition['num_bars'] = num_bars
    return composition


@api_router.get("/")
async def root():
    return {"message": "Trap Beat Generator API"}


@api_router.post("/beats/generate", response_model=BeatResponse)
async def generate_beat(request: BeatGenerateRequest):
    beat_id = str(uuid.uuid4())
    logger.info(f"Generating beat: bpm={request.bpm}, duration={request.duration}s, mood={request.mood}")

    try:
        composition = await generate_composition_with_ai(request.bpm, request.duration, request.mood)
        logger.info("AI composition generated successfully")
    except Exception as e:
        logger.warning(f"AI composition failed: {e}, using algorithmic fallback")
        composition = beat_engine.generate_fallback_composition(request.bpm, request.duration, request.mood)

    samples = beat_engine.synthesize_beat(composition, request.bpm)

    filepath = BEATS_DIR / f"{beat_id}.wav"
    beat_engine.save_wav(samples, str(filepath))
    logger.info(f"WAV saved: {filepath}")

    waveform = beat_engine.get_waveform_data(samples, 200)

    now = datetime.now(timezone.utc).isoformat()
    filename = f"trap_{request.mood}_{request.bpm}bpm_{beat_id[:8]}.wav"

    beat_doc = {
        "id": beat_id,
        "bpm": request.bpm,
        "duration": request.duration,
        "mood": request.mood,
        "key": composition.get("key", "C minor"),
        "created_at": now,
        "waveform_data": waveform,
        "filename": filename,
        "filepath": str(filepath),
    }

    await db.beats.insert_one(beat_doc)

    return BeatResponse(
        id=beat_doc["id"],
        bpm=beat_doc["bpm"],
        duration=beat_doc["duration"],
        mood=beat_doc["mood"],
        key=beat_doc["key"],
        created_at=beat_doc["created_at"],
        waveform_data=beat_doc["waveform_data"],
        filename=beat_doc["filename"],
    )


@api_router.get("/beats", response_model=List[BeatResponse])
async def get_beats():
    beats = await db.beats.find({}, {"_id": 0, "filepath": 0}).sort("created_at", -1).to_list(100)
    return beats


@api_router.get("/beats/{beat_id}/audio")
async def get_beat_audio(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(status_code=404, detail="Beat not found")

    filepath = beat.get("filepath", str(BEATS_DIR / f"{beat_id}.wav"))
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(
        filepath,
        media_type="audio/wav",
        filename=beat.get("filename", f"{beat_id}.wav"),
    )


@api_router.delete("/beats/{beat_id}")
async def delete_beat(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(status_code=404, detail="Beat not found")

    filepath = beat.get("filepath", str(BEATS_DIR / f"{beat_id}.wav"))
    if os.path.exists(filepath):
        os.remove(filepath)

    await db.beats.delete_one({"id": beat_id})
    return {"message": "Beat deleted"}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
