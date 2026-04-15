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
from emergentintegrations.llm.chat import LlmChat, UserMessage
import numpy as np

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

VALID_SAMPLE_TYPES = [
    'kick', 'snare', 'clap', 'hihat', 'openhat', 'perc', 'bass808', 'fx',
    'melody', 'counter_melody', 'arp', 'pad', 'chords',
]
VALID_STYLES = ['dark_trap', 'melodic_trap', 'aggressive_trap', 'sad_piano_trap', 'drill',
                'trap_classic']

# Artist presets → style + default BPM + key
ARTIST_PRESETS = {
    'metro_boomin': {'style': 'dark_trap', 'bpm': 140, 'key': 'C', 'scale': 'minor', 'desc': 'Dark, heavy 808, iconic rolls'},
    'travis_scott': {'style': 'melodic_trap', 'bpm': 145, 'key': 'A', 'scale': 'minor_pentatonic', 'desc': 'Spacey, atmospheric, reverb'},
    'lil_baby': {'style': 'aggressive_trap', 'bpm': 150, 'key': 'D', 'scale': 'minor', 'desc': 'Bouncy, energetic, fast hats'},
    'central_cee': {'style': 'drill', 'bpm': 140, 'key': 'E', 'scale': 'phrygian', 'desc': 'UK drill, sliding 808, dark'},
    'southside': {'style': 'aggressive_trap', 'bpm': 148, 'key': 'F', 'scale': 'minor', 'desc': 'Hard hitting, 808 mafia'},
}


async def ai_composition(bpm, style, key, scale):
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    if not api_key:
        return None
    try:
        chat = LlmChat(
            api_key=api_key,
            session_id=f"comp-{uuid.uuid4()}",
            system_message="You are a trap music producer. Return ONLY valid JSON."
        )
        chat.with_model("openai", "gpt-4o-mini")
        prompt = (
            f"Create a {style.replace('_',' ')} trap composition in {key} {scale.replace('_',' ')}.\n"
            f"BPM: {bpm}. Return ONLY JSON:\n"
            f'{{"progression":[4 numbers 0-6],"verse_melody":[16 numbers -1 to 6],'
            f'"chorus_melody":[16 numbers -1 to 6],"verse_bass":[16 numbers -1 to 3],'
            f'"chorus_bass":[16 numbers -1 to 3]}}\n'
            f"Numbers are scale degrees (-1=rest). Style: {style.replace('_',' ')}."
        )
        resp = await chat.send_message(UserMessage(text=prompt))
        text = resp.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0]
        if text.startswith("json"):
            text = text[4:]
        return json.loads(text.strip())
    except Exception as e:
        logger.warning(f"AI composition failed: {e}")
        return None


class BeatGenerateRequest(BaseModel):
    bpm: int = Field(default=140, ge=60, le=200)
    duration: int = Field(default=180, ge=30, le=300)
    style: str = Field(default="dark_trap")
    key: str = Field(default="C")
    scale: str = Field(default="minor")
    seed: Optional[int] = None
    mode: str = Field(default="standard")  # standard or pro
    preset: Optional[str] = None  # artist preset name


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

    # Multi-sample: find next available slot
    existing = sorted(SAMPLES_DIR.glob(f"{sample_type}_*.wav"))
    idx = len(existing) + 1
    filepath = SAMPLES_DIR / f"{sample_type}_{idx}.wav"
    # Also keep a "primary" copy for backward compat
    primary = SAMPLES_DIR / f"{sample_type}.wav"

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)
    if idx == 1:
        with open(primary, "wb") as f:
            f.write(content)

    count = len(list(SAMPLES_DIR.glob(f"{sample_type}_*.wav")))
    logger.info(f"Sample uploaded: {sample_type} #{idx} ({count} total)")
    return {"type": sample_type, "filename": file.filename, "loaded": True, "count": count}


@api_router.get("/samples")
async def list_samples():
    samples = []
    for st in VALID_SAMPLE_TYPES:
        files = sorted(SAMPLES_DIR.glob(f"{st}_*.wav"))
        count = len(files)
        loaded = count > 0 or (SAMPLES_DIR / f"{st}.wav").exists()
        names = [f.name for f in files]
        samples.append({"type": st, "loaded": loaded, "count": count,
                        "filenames": names, "filename": names[0] if names else None})
    return samples


@api_router.delete("/samples/{sample_type}")
async def delete_sample(sample_type: str):
    if sample_type not in VALID_SAMPLE_TYPES:
        raise HTTPException(400, "Invalid sample type")
    # Delete all files for this type
    for f in SAMPLES_DIR.glob(f"{sample_type}*.wav"):
        os.remove(f)
    return {"message": f"All {sample_type} samples deleted"}


@api_router.get("/presets")
async def list_presets():
    return ARTIST_PRESETS


@api_router.post("/beats/generate", response_model=BeatResponse)
async def generate_beat(request: BeatGenerateRequest):
    beat_id = str(uuid.uuid4())
    beat_dir = BEATS_DIR / beat_id
    beat_dir.mkdir(parents=True, exist_ok=True)

    # Apply artist preset if selected
    style = request.style
    bpm = request.bpm
    key = request.key
    scale = request.scale

    if request.preset and request.preset in ARTIST_PRESETS:
        p = ARTIST_PRESETS[request.preset]
        style = p['style']
        bpm = p['bpm']
        key = p['key']
        scale = p['scale']

    if style not in VALID_STYLES:
        raise HTTPException(400, f"Invalid style. Use: {VALID_STYLES}")

    is_pro = request.mode == 'pro'
    logger.info(f"Generating: bpm={bpm}, dur={request.duration}s, style={style}, "
                f"key={key} {scale}, seed={request.seed}, mode={request.mode}, preset={request.preset}")

    beat_engine.load_user_samples(str(SAMPLES_DIR))

    comp_data = await ai_composition(bpm, style, key, scale)

    master, stems, structure, info, midi_data = beat_engine.render_full_beat(
        bpm, request.duration, style, key, scale,
        seed=request.seed, ai_comp=comp_data, pro_mode=is_pro
    )

    if request.preset:
        info['preset'] = request.preset
    info['mode'] = request.mode

    beat_engine.save_wav(master, str(beat_dir / "master.wav"))
    stem_names = []
    for stem_name, audio in stems.items():
        beat_engine.save_wav(audio, str(beat_dir / f"{stem_name}.wav"))
        stem_names.append(stem_name)

    with open(beat_dir / "info.json", "w") as f:
        json.dump(info, f, indent=2)

    if midi_data:
        try:
            with open(str(beat_dir / "composition.mid"), 'wb') as f:
                midi_data.writeFile(f)
            logger.info("MIDI file generated")
        except Exception as e:
            logger.warning(f"MIDI export failed: {e}")

    info_txt = (
        f"Trap Studio Pro - Projet\n\n"
        f"BPM: {request.bpm}\n"
        f"Tonalite: {request.key} {request.scale}\n"
        f"Style: {request.style}\n"
        f"Duree: {info.get('duration_seconds', request.duration)}s\n"
        f"Structure: {' - '.join(f'{s}({b})' for s, b in structure)}\n"
        f"Bars: {info.get('total_bars', 0)}\n"
        f"Seed: {request.seed or 'random'}\n"
    )
    with open(beat_dir / "info.txt", "w") as f:
        f.write(info_txt)

    waveform = beat_engine.get_waveform(master, 200)

    now = datetime.now(timezone.utc).isoformat()
    preset_tag = f"_{request.preset}" if request.preset else ""
    filename = f"trap_{style}{preset_tag}_{bpm}bpm_{key}_{beat_id[:8]}.wav"

    beat_doc = {
        "id": beat_id,
        "bpm": bpm,
        "duration": request.duration,
        "style": style,
        "key": key,
        "scale": scale,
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


@api_router.get("/beats/{beat_id}/midi")
async def get_beat_midi(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    fp = os.path.join(beat.get("beat_dir", str(BEATS_DIR / beat_id)), "composition.mid")
    if not os.path.exists(fp):
        raise HTTPException(404, "MIDI file not available")
    return FileResponse(fp, media_type="audio/midi", filename=f"composition_{beat_id[:8]}.mid")


@api_router.get("/beats/{beat_id}/info_txt")
async def get_beat_info_txt(beat_id: str):
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    fp = os.path.join(beat.get("beat_dir", str(BEATS_DIR / beat_id)), "info.txt")
    if not os.path.exists(fp):
        raise HTTPException(404, "Info file not available")
    return FileResponse(fp, media_type="text/plain", filename=f"info_{beat_id[:8]}.txt")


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


@api_router.post("/beats/{beat_id}/variation", response_model=BeatResponse)
async def generate_variation(beat_id: str):
    """Generate a variation of an existing beat (same params, different seed)."""
    orig = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not orig:
        raise HTTPException(404, "Original beat not found")
    # Generate with new seed
    new_seed = (hash(beat_id) % 100000) + np.random.randint(1, 10000)
    req = BeatGenerateRequest(
        bpm=orig["bpm"], duration=orig["duration"], style=orig["style"],
        key=orig["key"], scale=orig["scale"], seed=new_seed,
        mode=orig.get("info", {}).get("mode", "standard"),
        preset=orig.get("info", {}).get("preset"),
    )
    return await generate_beat(req)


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
