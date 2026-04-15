from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import json
import shutil
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
from audio_engine import TrapBeatEngine

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

SAMPLES_DIR = Path("/tmp/samples")
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
BEATS_DIR = Path("/tmp/beats")
BEATS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()
api_router = APIRouter(prefix="/api")
beat_engine = TrapBeatEngine()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

VALID_SAMPLE_TYPES = ['kick', 'snare', 'clap', 'hihat', 'openhat', 'perc', 'bass808', 'fx']
VALID_STYLES = ['dark_trap', 'melodic_trap', 'aggressive_trap', 'sad_piano_trap', 'drill']


class BeatGenerateRequest(BaseModel):
    bpm: int = Field(default=140, ge=60, le=200)
    duration: int = Field(default=180, ge=30, le=300)
    style: str = Field(default="dark_trap")
    key: str = Field(default="C")
    scale: str = Field(default="minor")


class BeatResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    bpm: int
    duration: int
    style: str
    key: str
    scale: str
    created_at: str
    waveform_data: List[float]
    filename: str
    structure: list
    stems: List[str]
    info: dict


@api_router.get("/")
async def root():
    return {"message": "Trap Studio Pro API"}


@api_router.post("/samples/upload")
async def upload_sample(file: UploadFile = File(...), sample_type: str = Form(...)):
    if sample_type not in VALID_SAMPLE_TYPES:
        raise HTTPException(400, f"Invalid type. Use: {VALID_SAMPLE_TYPES}")
    if not file.filename.lower().endswith('.wav'):
        raise HTTPException(400, "Only WAV files accepted")

    filepath = SAMPLES_DIR / f"{sample_type}.wav"
    with open(filepath, "wb") as f:
        content = await file.read()
        f.write(content)

    logger.info(f"Sample uploaded: {sample_type} -> {filepath}")
    return {"type": sample_type, "filename": file.filename, "loaded": True}


@api_router.get("/samples")
async def list_samples():
    samples = []
    for st in VALID_SAMPLE_TYPES:
        p = SAMPLES_DIR / f"{st}.wav"
        samples.append({"type": st, "loaded": p.exists(), "filename": f"{st}.wav" if p.exists() else None})
    return samples


@api_router.delete("/samples/{sample_type}")
async def delete_sample(sample_type: str):
    if sample_type not in VALID_SAMPLE_TYPES:
        raise HTTPException(400, "Invalid sample type")
    p = SAMPLES_DIR / f"{sample_type}.wav"
    if p.exists():
        os.remove(p)
    return {"message": f"{sample_type} deleted"}


@api_router.post("/beats/generate", response_model=BeatResponse)
async def generate_beat(request: BeatGenerateRequest):
    beat_id = str(uuid.uuid4())
    beat_dir = BEATS_DIR / beat_id
    beat_dir.mkdir(parents=True, exist_ok=True)

    if request.style not in VALID_STYLES:
        raise HTTPException(400, f"Invalid style. Use: {VALID_STYLES}")

    logger.info(f"Generating: bpm={request.bpm}, dur={request.duration}s, style={request.style}, "
                f"key={request.key} {request.scale}")

    beat_engine.load_user_samples(str(SAMPLES_DIR))

    master, stems, structure, info = beat_engine.render_full_beat(
        request.bpm, request.duration, request.style, request.key, request.scale
    )

    beat_engine.save_wav(master, str(beat_dir / "master.wav"))
    stem_names = []
    for stem_name, audio in stems.items():
        beat_engine.save_wav(audio, str(beat_dir / f"{stem_name}.wav"))
        stem_names.append(stem_name)

    with open(beat_dir / "info.json", "w") as f:
        json.dump(info, f, indent=2)

    waveform = beat_engine.get_waveform(master, 200)

    now = datetime.now(timezone.utc).isoformat()
    filename = f"trap_{request.style}_{request.bpm}bpm_{request.key}_{beat_id[:8]}.wav"

    beat_doc = {
        "id": beat_id,
        "bpm": request.bpm,
        "duration": request.duration,
        "style": request.style,
        "key": request.key,
        "scale": request.scale,
        "created_at": now,
        "waveform_data": waveform,
        "filename": filename,
        "structure": [(s, b) for s, b in structure],
        "stems": stem_names,
        "info": info,
        "beat_dir": str(beat_dir),
    }

    await db.beats.insert_one(beat_doc)

    return BeatResponse(
        id=beat_doc["id"], bpm=beat_doc["bpm"], duration=beat_doc["duration"],
        style=beat_doc["style"], key=beat_doc["key"], scale=beat_doc["scale"],
        created_at=beat_doc["created_at"], waveform_data=beat_doc["waveform_data"],
        filename=beat_doc["filename"], structure=beat_doc["structure"],
        stems=beat_doc["stems"], info=beat_doc["info"],
    )


@api_router.get("/beats", response_model=List[BeatResponse])
async def get_beats():
    beats = await db.beats.find({}, {"_id": 0, "beat_dir": 0}).sort("created_at", -1).to_list(50)
    return beats


@api_router.get("/beats/{beat_id}/audio")
async def get_beat_audio(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    fp = os.path.join(beat.get("beat_dir", str(BEATS_DIR / beat_id)), "master.wav")
    if not os.path.exists(fp):
        raise HTTPException(404, "Audio file not found")
    return FileResponse(fp, media_type="audio/wav", filename=beat.get("filename", "master.wav"))


@api_router.get("/beats/{beat_id}/stem/{stem_name}")
async def get_beat_stem(beat_id: str, stem_name: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    fp = os.path.join(beat.get("beat_dir", str(BEATS_DIR / beat_id)), f"{stem_name}.wav")
    if not os.path.exists(fp):
        raise HTTPException(404, f"Stem '{stem_name}' not found")
    return FileResponse(fp, media_type="audio/wav", filename=f"{stem_name}_{beat_id[:8]}.wav")


@api_router.get("/beats/{beat_id}/info")
async def get_beat_info(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    fp = os.path.join(beat.get("beat_dir", str(BEATS_DIR / beat_id)), "info.json")
    if os.path.exists(fp):
        return FileResponse(fp, media_type="application/json", filename=f"info_{beat_id[:8]}.json")
    return JSONResponse(beat.get("info", {}))


@api_router.delete("/beats/{beat_id}")
async def delete_beat(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    bd = beat.get("beat_dir", str(BEATS_DIR / beat_id))
    if os.path.exists(bd):
        shutil.rmtree(bd, ignore_errors=True)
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
