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
from sample_analyzer import classify_sample
import numpy as np

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Desktop mode: use file DB if no MONGO_URL or DESKTOP_MODE is set
DESKTOP_MODE = os.environ.get('DESKTOP_MODE', '').lower() in ('1', 'true', 'yes')
mongo_url = os.environ.get('MONGO_URL', '')

if DESKTOP_MODE or not mongo_url:
    from file_db import get_file_db, DATA_DIR
    db = get_file_db()
    client = None
    DESKTOP_MODE = True
else:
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


async def _call_llm(system_msg, user_prompt):
    """Call LLM with fallback: emergentintegrations → openai SDK."""
    # Try emergentintegrations first (available on Emergent platform)
    api_key = os.environ.get('EMERGENT_LLM_KEY')
    if api_key:
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            chat = LlmChat(api_key=api_key, session_id=f"comp-{uuid.uuid4()}", system_message=system_msg)
            chat.with_model("openai", "gpt-4o-mini")
            resp = await chat.send_message(UserMessage(text=user_prompt))
            return resp.strip()
        except ImportError:
            pass
        except Exception as e:
            logger.warning(f"Emergent LLM failed: {e}")

    # Fallback: standard OpenAI SDK (desktop mode)
    oai_key = os.environ.get('OPENAI_API_KEY') or api_key
    if oai_key:
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=oai_key)
            resp = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": system_msg}, {"role": "user", "content": user_prompt}],
                temperature=0.8, max_tokens=300,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            logger.warning(f"OpenAI SDK failed: {e}")
    return None


async def ai_composition(bpm, style, key, scale):
    prompt = (
        f"Create a {style.replace('_',' ')} trap composition in {key} {scale.replace('_',' ')}.\n"
        f"BPM: {bpm}. Return ONLY JSON:\n"
        f'{{"progression":[4 numbers 0-6],"verse_melody":[16 numbers -1 to 6],'
        f'"chorus_melody":[16 numbers -1 to 6],"verse_bass":[16 numbers -1 to 3],'
        f'"chorus_bass":[16 numbers -1 to 3]}}\n'
        f"Numbers are scale degrees (-1=rest). Style: {style.replace('_',' ')}."
    )
    text = await _call_llm("You are a trap music producer. Return ONLY valid JSON.", prompt)
    if not text:
        return None
    try:
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0]
        if text.startswith("json"):
            text = text[4:]
        return json.loads(text.strip())
    except Exception as e:
        logger.warning(f"AI composition parse failed: {e}")
        return None


class BeatGenerateRequest(BaseModel):
    bpm: int = Field(default=140, ge=60, le=200)
    duration: int = Field(default=180, ge=30, le=300)
    style: str = Field(default="dark_trap")
    key: str = Field(default="C")
    scale: str = Field(default="minor")
    seed: Optional[int] = None
    mode: str = Field(default="standard")
    preset: Optional[str] = None
    mood: Optional[str] = None  # dark, sad, aggressive, melodic, drill
    impact: bool = False  # impact mode: stronger drops, more silence, more contrast
    signature: bool = False  # signature mode: stronger hooks, grace notes, controlled breaks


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
    return {"message": "BeatmakerKiller API"}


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
    for f in SAMPLES_DIR.glob(f"{sample_type}*.wav"):
        os.remove(f)
    return {"message": f"All {sample_type} samples deleted"}


@api_router.post("/samples/auto-upload")
async def auto_upload_sample(file: UploadFile = File(...)):
    """Upload a WAV file, auto-detect its type, return classification with confidence."""
    if not file.filename.lower().endswith('.wav'):
        raise HTTPException(400, "Only WAV files accepted")

    # Save to temp for analysis
    temp_path = SAMPLES_DIR / f"_temp_{uuid.uuid4().hex[:8]}.wav"
    content = await file.read()
    with open(temp_path, "wb") as f:
        f.write(content)

    # Classify
    result = classify_sample(str(temp_path))
    detected_type = result['category']
    confidence = result['confidence']

    # Move to correct slot
    existing = sorted(SAMPLES_DIR.glob(f"{detected_type}_*.wav"))
    idx = len(existing) + 1
    final_path = SAMPLES_DIR / f"{detected_type}_{idx}.wav"
    primary = SAMPLES_DIR / f"{detected_type}.wav"
    os.rename(temp_path, final_path)
    if idx == 1:
        shutil.copy2(final_path, primary)

    count = len(list(SAMPLES_DIR.glob(f"{detected_type}_*.wav")))
    logger.info(f"Auto-detected: {file.filename} → {detected_type} ({confidence}%)")

    return {
        "type": detected_type,
        "confidence": confidence,
        "filename": file.filename,
        "loaded": True,
        "count": count,
        "all_scores": result.get('all_scores', {}),
        "features": result.get('features', {}),
    }


@api_router.post("/samples/reassign")
async def reassign_sample(filename: str = Form(...), new_type: str = Form(...)):
    """Manually reassign a sample to a different type (correct auto-detection)."""
    if new_type not in VALID_SAMPLE_TYPES:
        raise HTTPException(400, f"Invalid type. Use: {VALID_SAMPLE_TYPES}")
    # Find the file across all types
    found = None
    old_type = None
    for st in VALID_SAMPLE_TYPES:
        for f in SAMPLES_DIR.glob(f"{st}_*.wav"):
            if f.name == filename:
                found = f
                old_type = st
                break
        if found:
            break
    if not found:
        raise HTTPException(404, "File not found")
    # Move to new type
    existing = sorted(SAMPLES_DIR.glob(f"{new_type}_*.wav"))
    idx = len(existing) + 1
    new_path = SAMPLES_DIR / f"{new_type}_{idx}.wav"
    os.rename(found, new_path)
    # Update primary
    if not list(SAMPLES_DIR.glob(f"{new_type}.wav")):
        shutil.copy2(new_path, SAMPLES_DIR / f"{new_type}.wav")
    # Clean old primary if no more files
    if old_type and not list(SAMPLES_DIR.glob(f"{old_type}_*.wav")):
        old_primary = SAMPLES_DIR / f"{old_type}.wav"
        if old_primary.exists():
            os.remove(old_primary)
    return {"old_type": old_type, "new_type": new_type, "filename": new_path.name}


# ── KITS ──
KITS_DIR = Path("/tmp/kits")
KITS_DIR.mkdir(parents=True, exist_ok=True)


@api_router.post("/kits/save")
async def save_kit(name: str = Form(...)):
    """Save current loaded samples as a named kit."""
    kit_id = str(uuid.uuid4())
    kit_dir = KITS_DIR / kit_id
    kit_dir.mkdir(parents=True, exist_ok=True)

    samples_info = []
    for st in VALID_SAMPLE_TYPES:
        files = sorted(SAMPLES_DIR.glob(f"{st}_*.wav"))
        for f in files:
            dest = kit_dir / f.name
            shutil.copy2(f, dest)
            samples_info.append({"type": st, "filename": f.name})

    kit_doc = {
        "id": kit_id,
        "name": name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "samples": samples_info,
        "sample_count": len(samples_info),
    }
    await db.kits.insert_one(kit_doc)
    logger.info(f"Kit saved: {name} ({len(samples_info)} samples)")
    return {"id": kit_id, "name": name, "sample_count": len(samples_info)}


@api_router.get("/kits")
async def list_kits():
    """List all saved kits."""
    kits = await db.kits.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)
    return kits


@api_router.post("/kits/{kit_id}/load")
async def load_kit(kit_id: str):
    """Load a saved kit: replace all current samples."""
    kit = await db.kits.find_one({"id": kit_id}, {"_id": 0})
    if not kit:
        raise HTTPException(404, "Kit not found")
    kit_dir = KITS_DIR / kit_id
    if not kit_dir.exists():
        raise HTTPException(404, "Kit files not found")

    # Clear current samples
    for f in SAMPLES_DIR.glob("*.wav"):
        os.remove(f)

    # Copy kit samples
    loaded = []
    for f in kit_dir.glob("*.wav"):
        dest = SAMPLES_DIR / f.name
        shutil.copy2(f, dest)
        loaded.append(f.name)
        # Set primary
        parts = f.stem.split("_")
        if len(parts) >= 2 and parts[-1] == "1":
            st = "_".join(parts[:-1])
            primary = SAMPLES_DIR / f"{st}.wav"
            if not primary.exists():
                shutil.copy2(f, primary)

    logger.info(f"Kit loaded: {kit['name']} ({len(loaded)} files)")
    return {"name": kit["name"], "loaded_files": len(loaded)}


@api_router.delete("/kits/{kit_id}")
async def delete_kit(kit_id: str):
    """Delete a saved kit."""
    kit = await db.kits.find_one({"id": kit_id}, {"_id": 0})
    if not kit:
        raise HTTPException(404, "Kit not found")
    kit_dir = KITS_DIR / kit_id
    if kit_dir.exists():
        shutil.rmtree(kit_dir, ignore_errors=True)
    await db.kits.delete_one({"id": kit_id})
    return {"message": f"Kit '{kit['name']}' deleted"}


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
        seed=request.seed, ai_comp=comp_data, pro_mode=is_pro,
        mood=request.mood, impact_mode=request.impact,
        signature_mode=request.signature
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
        f"BeatmakerKiller - Projet\n\n"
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


@api_router.get("/beats/{beat_id}/zip")
async def get_beat_zip(beat_id: str):
    """Export full project as ZIP: master WAV + stems + MIDI + info."""
    import zipfile
    beat = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not beat:
        raise HTTPException(404, "Beat not found")
    bd = beat.get("beat_dir", str(BEATS_DIR / beat_id))
    info = beat.get("info", {})
    zip_name = f"BeatmakerKiller_{beat.get('style','beat')}_{beat.get('bpm',140)}bpm_{beat_id[:8]}.zip"
    zip_path = os.path.join(bd, zip_name)

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Master WAV
        master_path = os.path.join(bd, "master.wav")
        if os.path.exists(master_path):
            zf.write(master_path, f"master_{beat_id[:8]}.wav")
        # Stems
        for stem in beat.get("stems", ["drums", "melody", "harmony", "bass", "fx"]):
            stem_path = os.path.join(bd, f"{stem}.wav")
            if os.path.exists(stem_path):
                zf.write(stem_path, f"stems/{stem}.wav")
        # MIDI
        midi_path = os.path.join(bd, "composition.mid")
        if os.path.exists(midi_path):
            zf.write(midi_path, "midi/composition.mid")
        # Info
        info_path = os.path.join(bd, "info.txt")
        if os.path.exists(info_path):
            zf.write(info_path, "info.txt")
        info_json = os.path.join(bd, "info.json")
        if os.path.exists(info_json):
            zf.write(info_json, "info.json")
        # README for FL Studio
        readme = (
            "BEATMAKERKILLER - Projet Export\n"
            "================================\n\n"
            f"BPM: {info.get('bpm', 140)}\n"
            f"Tonalite: {info.get('key', 'C minor')}\n"
            f"Style: {info.get('style', 'dark trap')}\n"
            f"Mood: {info.get('mood', 'dark')}\n"
            f"Score: {info.get('score', {}).get('overall', 0)}/100\n"
            f"Duree: {info.get('duration_seconds', 0)}s\n\n"
            "FICHIERS:\n"
            "- master_*.wav     → Beat complet\n"
            "- stems/           → Pistes separees (drums, melody, harmony, bass, fx)\n"
            "- midi/            → Fichier MIDI 10 pistes\n\n"
            "IMPORT DANS FL STUDIO:\n"
            "1. Ouvre FL Studio\n"
            "2. File > Import > Audio/MIDI\n"
            "3. Importe le fichier MIDI pour avoir les patterns\n"
            "4. OU importe les stems WAV directement dans le Playlist\n"
            f"5. Regle le BPM sur {info.get('bpm', 140)}\n"
            "6. Tu peux remplacer les sons par tes propres plugins\n"
        )
        zf.writestr("LISEZ-MOI.txt", readme)

    return FileResponse(zip_path, media_type="application/zip", filename=zip_name)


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
    new_seed = (hash(beat_id) % 100000) + np.random.randint(1, 10000)
    req = BeatGenerateRequest(
        bpm=orig["bpm"], duration=orig["duration"], style=orig["style"],
        key=orig["key"], scale=orig["scale"], seed=new_seed,
        mode=orig.get("info", {}).get("mode", "standard"),
        preset=orig.get("info", {}).get("preset"),
    )
    return await generate_beat(req)


class MultiGenResponse(BaseModel):
    beats: List[BeatResponse]
    best_id: str


@api_router.post("/beats/generate-multi", response_model=MultiGenResponse)
async def generate_multi(request: BeatGenerateRequest):
    """Generate 3 beats with different seeds, score them, return best first."""
    count = 3
    base_seed = request.seed if request.seed else np.random.randint(0, 100000)
    results = []

    for i in range(count):
        req = BeatGenerateRequest(
            bpm=request.bpm, duration=request.duration, style=request.style,
            key=request.key, scale=request.scale, seed=int(base_seed + i * 7777),
            mode=request.mode, preset=request.preset, mood=request.mood,
            impact=request.impact, signature=request.signature,
        )
        beat = await generate_beat(req)
        results.append(beat)

    # Sort by score (best first)
    results.sort(key=lambda b: b.info.get('score', {}).get('overall', 0), reverse=True)
    best_id = results[0].id if results else ""
    return MultiGenResponse(beats=results, best_id=best_id)


class QualityMaxResponse(BaseModel):
    beat: BeatResponse
    candidates_tested: int
    improvement_passes: int
    workflow: List[str]


@api_router.post("/beats/quality-max", response_model=QualityMaxResponse)
async def quality_max(request: BeatGenerateRequest):
    """QUALITE MAX: Generate 5 beats, pick best, auto-improve twice. Full autonomous workflow."""
    workflow = []
    base_seed = request.seed if request.seed else np.random.randint(0, 100000)

    # Phase 1: Generate 5 candidates
    workflow.append("Phase 1: Generation de 5 candidats...")
    candidates = []
    for i in range(5):
        req = BeatGenerateRequest(
            bpm=request.bpm, duration=min(request.duration, 120),
            style=request.style, key=request.key, scale=request.scale,
            seed=int(base_seed + i * 5555), mode="pro", preset=request.preset,
            mood=request.mood, impact=request.impact, signature=request.signature,
        )
        beat = await generate_beat(req)
        candidates.append(beat)

    # Phase 2: Score and rank
    workflow.append("Phase 2: Analyse et scoring des 5 candidats")
    candidates.sort(key=lambda b: b.info.get('score', {}).get('overall', 0), reverse=True)
    best = candidates[0]
    best_score = best.info.get('score', {}).get('overall', 0)
    workflow.append(f"Meilleur candidat: {best_score}/100")

    # Phase 3: Auto-improve the best (2 passes)
    passes = 0
    current_id = best.id
    for p in range(2):
        workflow.append(f"Phase 3.{p+1}: Amelioration IA (passe {p+1})")
        try:
            improved = await improve_beat(current_id)
            new_score = improved.info.get('score', {}).get('overall', 0)
            if new_score >= best_score:
                best = improved
                best_score = new_score
                current_id = improved.id
                passes += 1
                workflow.append(f"  Score ameliore: {new_score}/100")
            else:
                workflow.append(f"  Pas d'amelioration ({new_score} vs {best_score}), arret")
                break
        except Exception:
            workflow.append("  Erreur amelioration, arret")
            break

    # Phase 4: Delete losing candidates (cleanup)
    workflow.append("Phase 4: Nettoyage des candidats inferieurs")
    for c in candidates:
        if c.id != best.id:
            try:
                await delete_beat(c.id)
            except Exception:
                pass

    workflow.append(f"Resultat final: {best_score}/100")

    return QualityMaxResponse(
        beat=best,
        candidates_tested=5,
        improvement_passes=passes,
        workflow=workflow,
    )


class BeatmakerHumainResponse(BaseModel):
    beat: BeatResponse
    candidates_tested: int
    rejected: int
    improvement_passes: int
    compatibility: dict
    workflow: List[str]


@api_router.post("/beats/beatmaker-humain", response_model=BeatmakerHumainResponse)
async def beatmaker_humain(request: BeatGenerateRequest):
    """
    MODE BEATMAKER HUMAIN: Full autonomous pipeline.
    1. Generate 5 candidates
    2. Score + check layer compatibility
    3. Reject bad beats (quality gate)
    4. Select the best surviving candidate
    5. Auto-improve weaknesses (up to 3 passes)
    6. Final quality check
    7. Return the best result
    """
    workflow = []
    base_seed = request.seed if request.seed else np.random.randint(0, 100000)
    rejected_count = 0
    max_candidates = 5

    # Phase 1: Generate candidates
    workflow.append("PHASE 1 — Generation de 5 candidats")
    candidates = []
    for i in range(max_candidates):
        req = BeatGenerateRequest(
            bpm=request.bpm, duration=min(request.duration, 120),
            style=request.style, key=request.key, scale=request.scale,
            seed=int(base_seed + i * 7777), mode="pro", preset=request.preset,
            mood=request.mood, impact=request.impact, signature=request.signature,
        )
        beat = await generate_beat(req)
        candidates.append(beat)

    # Phase 2: Score + Layer Compatibility
    workflow.append("PHASE 2 — Analyse et compatibilite des couches")
    scored = []
    for beat in candidates:
        score = beat.info.get('score', {})
        overall = score.get('overall', 0)

        # Load stems from disk for compatibility check
        bd = BEATS_DIR / beat.id
        import scipy.io.wavfile as wavfile
        stems_data = {}
        for sn in ['drums', 'melody', 'harmony', 'bass', 'fx']:
            sp = str(bd / f"{sn}.wav")
            if os.path.exists(sp):
                _, data = wavfile.read(sp)
                stems_data[sn] = data.astype(np.float32) / 32767.0
            else:
                stems_data[sn] = np.zeros(1, np.float32)

        compat = beat_engine.check_layer_compatibility(stems_data)
        beat.info['compatibility'] = compat
        combined = int(overall * .7 + compat['compatibility'] * .3)
        scored.append((combined, beat, compat))

    scored.sort(key=lambda x: x[0], reverse=True)
    for comb, b, compat in scored:
        workflow.append(f"  Candidat {b.id[:8]}: score={b.info['score']['overall']}/100, compat={compat['compatibility']}/100, combine={comb}")

    # Phase 3: Quality Gate — reject bad candidates
    workflow.append("PHASE 3 — Filtre qualite (rejet des beats insuffisants)")
    survivors = []
    for comb, beat, compat in scored:
        passed, reasons = beat_engine.quality_gate(beat.info.get('score', {}), compat)
        if passed:
            survivors.append((comb, beat, compat))
        else:
            rejected_count += 1
            workflow.append(f"  REJETE {beat.id[:8]}: {', '.join(reasons)}")
            try:
                await delete_beat(beat.id)
            except Exception:
                pass

    # If all rejected, keep the best anyway
    if not survivors:
        workflow.append("  Tous rejetes — on garde le meilleur candidat")
        survivors = [scored[0]]

    workflow.append(f"  {len(survivors)} survivants sur {max_candidates}")

    # Phase 4: Select the best
    best_combined, best, best_compat = survivors[0]
    best_score = best.info.get('score', {}).get('overall', 0)
    workflow.append(f"PHASE 4 — Selection: {best.id[:8]} (score={best_score}, compat={best_compat['compatibility']})")

    # Clean losing survivors
    for _, b, _ in survivors[1:]:
        try:
            await delete_beat(b.id)
        except Exception:
            pass

    # Phase 5: Auto-improve weaknesses (up to 3 passes)
    workflow.append("PHASE 5 — Amelioration des faiblesses")
    passes = 0
    current_id = best.id
    for p in range(3):
        # Identify weaknesses
        score = best.info.get('score', {})
        weaknesses = []
        if score.get('groove', 0) < 40:
            weaknesses.append("groove")
        if score.get('variety', 0) < 30:
            weaknesses.append("variete")
        if score.get('energy', 0) < 30:
            weaknesses.append("energie")
        if score.get('bounce', 0) < 30:
            weaknesses.append("bounce")
        if score.get('musicality', 0) < 40:
            weaknesses.append("musicalite")

        if not weaknesses and p > 0:
            workflow.append(f"  Passe {p+1}: Aucune faiblesse detectee, arret")
            break

        workflow.append(f"  Passe {p+1}: Faiblesses = {', '.join(weaknesses) if weaknesses else 'mineures'}")
        try:
            improved = await improve_beat(current_id)
            new_score = improved.info.get('score', {}).get('overall', 0)
            if new_score > best_score:
                best = improved
                best_score = new_score
                current_id = improved.id
                passes += 1
                workflow.append(f"    Ameliore: {new_score}/100")
            else:
                workflow.append(f"    Pas d'amelioration ({new_score} vs {best_score})")
                break
        except Exception:
            workflow.append("    Erreur amelioration")
            break

    # Phase 6: Final quality check
    workflow.append("PHASE 6 — Verification finale")
    final_score = best.info.get('score', {})
    final_compat = best.info.get('compatibility', best_compat)
    passed, reasons = beat_engine.quality_gate(final_score, final_compat)
    if passed:
        workflow.append(f"  VALIDE — Score final: {final_score.get('overall', 0)}/100")
    else:
        workflow.append(f"  ATTENTION — {', '.join(reasons)} (exporte quand meme)")

    workflow.append(f"RESULTAT: {final_score.get('overall', 0)}/100 | {rejected_count} rejetes | {passes} ameliorations")

    return BeatmakerHumainResponse(
        beat=best,
        candidates_tested=max_candidates,
        rejected=rejected_count,
        improvement_passes=passes,
        compatibility=final_compat if isinstance(final_compat, dict) else {},
        workflow=workflow,
    )


class EliteResponse(BaseModel):
    beat: BeatResponse
    total_generated: int
    total_rejected: int
    improvement_passes: int
    taste_score: int
    taste_reasons: List[str]
    compatibility: dict
    workflow: List[str]


@api_router.post("/beats/elite", response_model=EliteResponse)
async def elite_mode(request: BeatGenerateRequest):
    """
    MODE ELITE: Extreme selection pipeline. Generates many, keeps only the best.
    Round 1: 8 beats → keep top 2
    Round 2: 4 variants of each top 2 (8 more) → keep THE best
    Improve: 2 passes
    Result: 1 exceptional beat
    """
    workflow = []
    base_seed = request.seed if request.seed else np.random.randint(0, 100000)
    total_gen = 0
    total_rejected = 0

    def _make_req(seed_val):
        return BeatGenerateRequest(
            bpm=request.bpm, duration=min(request.duration, 120),
            style=request.style, key=request.key, scale=request.scale,
            seed=int(seed_val), mode="pro", preset=request.preset,
            mood=request.mood, impact=request.impact, signature=True,
        )

    async def _score_beat(beat):
        """Score a beat with full analysis: score + compat + taste."""
        bd = BEATS_DIR / beat.id
        import scipy.io.wavfile as wavfile
        stems_data = {}
        for sn in ['drums', 'melody', 'harmony', 'bass', 'fx']:
            sp = str(bd / f"{sn}.wav")
            if os.path.exists(sp):
                _, data = wavfile.read(sp)
                stems_data[sn] = data.astype(np.float32) / 32767.0
            else:
                stems_data[sn] = np.zeros(1, np.float32)
        master_path = str(bd / "master.wav")
        if os.path.exists(master_path):
            _, master_data = wavfile.read(master_path)
            master = master_data.astype(np.float32) / 32767.0
        else:
            master = np.zeros(1, np.float32)
        compat = beat_engine.check_layer_compatibility(stems_data)
        score = beat.info.get('score', {})
        taste, taste_reasons = beat_engine.taste_score(master, stems_data, score)
        overall = score.get('overall', 0)
        combined = int(overall * .4 + compat['compatibility'] * .2 + taste * .4)
        return combined, score, compat, taste, taste_reasons

    # ── ROUND 1: Generate 8 candidates ──
    workflow.append("ROUND 1 — Generation de 8 candidats")
    r1_candidates = []
    for i in range(8):
        beat = await generate_beat(_make_req(base_seed + i * 3333))
        total_gen += 1
        combined, score, compat, taste, t_reasons = await _score_beat(beat)
        r1_candidates.append((combined, beat, score, compat, taste, t_reasons))

    r1_candidates.sort(key=lambda x: x[0], reverse=True)
    for c, b, sc, cp, ts, _ in r1_candidates:
        workflow.append(f"  {b.id[:8]}: combined={c} (score={sc.get('overall',0)}, compat={cp['compatibility']}, taste={ts})")

    # Keep top 2 (25%)
    top2 = r1_candidates[:2]
    for _, b, _, _, _, _ in r1_candidates[2:]:
        total_rejected += 1
        try:
            await delete_beat(b.id)
        except Exception:
            pass
    workflow.append(f"  FILTRE: garde {len(top2)}/8 (top 25%)")

    # ── ROUND 2: 4 variants of each top 2 = 8 more ──
    workflow.append("ROUND 2 — 8 variantes des 2 meilleurs")
    r2_candidates = list(top2)  # Include originals
    for rank, (_, orig_beat, _, _, _, _) in enumerate(top2):
        orig_seed = orig_beat.info.get('seed', base_seed) or base_seed
        for v in range(4):
            variant_seed = int(orig_seed + (v + 1) * 1111 + rank * 7000)
            beat = await generate_beat(_make_req(variant_seed))
            total_gen += 1
            combined, score, compat, taste, t_reasons = await _score_beat(beat)
            r2_candidates.append((combined, beat, score, compat, taste, t_reasons))

    r2_candidates.sort(key=lambda x: x[0], reverse=True)
    for c, b, sc, cp, ts, _ in r2_candidates[:5]:
        workflow.append(f"  {b.id[:8]}: combined={c} (score={sc.get('overall',0)}, taste={ts})")

    # Keep THE best
    best_combined, best, best_score, best_compat, best_taste, best_taste_reasons = r2_candidates[0]
    for _, b, _, _, _, _ in r2_candidates[1:]:
        total_rejected += 1
        try:
            await delete_beat(b.id)
        except Exception:
            pass
    workflow.append(f"  SELECTION FINALE: {best.id[:8]} combined={best_combined}")

    # ── IMPROVE: 2 passes ──
    workflow.append("AMELIORATION — 2 passes IA")
    passes = 0
    current_id = best.id
    current_score = best_score.get('overall', 0)
    for p in range(2):
        try:
            improved = await improve_beat(current_id)
            new_s = improved.info.get('score', {}).get('overall', 0)
            if new_s > current_score:
                best = improved
                current_score = new_s
                current_id = improved.id
                passes += 1
                workflow.append(f"  Passe {p+1}: {current_score}/100")
            else:
                workflow.append(f"  Passe {p+1}: pas d'amelioration ({new_s} vs {current_score})")
                break
        except Exception:
            workflow.append(f"  Passe {p+1}: erreur")
            break

    # Re-score final beat
    final_combined, final_score, final_compat, final_taste, final_taste_reasons = await _score_beat(best)

    # ── ELITE QUALITY GATE ──
    workflow.append("FILTRE ELITE — Verification stricte")
    passed, gate_reasons = beat_engine.elite_quality_gate(final_score, final_compat, final_taste, threshold=55)
    if passed:
        workflow.append(f"  ELITE VALIDE — score={final_score.get('overall',0)} taste={final_taste}")
    else:
        workflow.append(f"  ATTENTION — {', '.join(gate_reasons)}")

    # ── MEMORY: save best beat characteristics ──
    memory_doc = {
        "beat_id": best.id,
        "score": final_score,
        "taste": final_taste,
        "taste_reasons": final_taste_reasons,
        "compatibility": final_compat.get('compatibility', 0),
        "bpm": request.bpm, "mood": request.mood or "auto",
        "style": request.style, "key": request.key,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        await db.elite_memory.insert_one(memory_doc)
    except Exception:
        pass

    workflow.append(f"RESULTAT ELITE: {final_score.get('overall',0)}/100 | taste={final_taste} | {total_gen} generes | {total_rejected} rejetes | {passes} ameliorations")

    return EliteResponse(
        beat=best,
        total_generated=total_gen,
        total_rejected=total_rejected,
        improvement_passes=passes,
        taste_score=final_taste,
        taste_reasons=final_taste_reasons,
        compatibility=final_compat,
        workflow=workflow,
    )


@api_router.post("/beats/{beat_id}/improve", response_model=BeatResponse)
async def improve_beat(beat_id: str):
    """Use AI to analyze and improve a beat."""
    orig = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not orig:
        raise HTTPException(404, "Beat not found")

    info = orig.get("info", {})
    score = info.get("score", {})

    # Get AI composition with improvement focus
    improved_comp = None
    weak = []
    if score.get('groove', 50) < 60:
        weak.append("more groove variation")
    if score.get('energy', 50) < 60:
        weak.append("more dynamic energy between sections")
    if score.get('density', 50) < 60:
        weak.append("denser patterns")
    advice = ", ".join(weak) if weak else "make it catchier and more professional"

    prompt = (
        f"Improve this {info.get('style','dark trap')} beat in {info.get('key','C minor')}.\n"
        f"Current score: {score}. Needs: {advice}.\n"
        f"Return ONLY JSON:\n"
        f'{{"progression":[4 numbers 0-6],"verse_melody":[16 numbers -1 to 6],'
        f'"chorus_melody":[16 numbers -1 to 6],"verse_bass":[16 numbers -1 to 3],'
        f'"chorus_bass":[16 numbers -1 to 3]}}'
    )
    text = await _call_llm("You are an expert trap producer. Return ONLY valid JSON.", prompt)
    if text:
        try:
            if text.startswith("```"):
                text = text.split("\n", 1)[1].rsplit("```", 1)[0]
            if text.startswith("json"):
                text = text[4:]
            improved_comp = json.loads(text.strip())
            logger.info("AI improvement composition generated")
        except Exception as e:
            logger.warning(f"AI improve parse failed: {e}")

    # Regenerate with improved composition + different seed
    new_seed = (hash(beat_id) % 100000) + np.random.randint(1, 5000)

    # Generate with AI improvements
    beat_id_new = str(uuid.uuid4())
    beat_dir = BEATS_DIR / beat_id_new
    beat_dir.mkdir(parents=True, exist_ok=True)

    style = orig["style"]
    bpm_val = orig["bpm"]
    key_val = orig["key"]
    scale_val = orig["scale"]

    beat_engine.load_user_samples(str(SAMPLES_DIR))
    master, stems, structure, new_info, midi_data = beat_engine.render_full_beat(
        bpm_val, orig["duration"], style, key_val, scale_val,
        seed=new_seed, ai_comp=improved_comp, pro_mode=True
    )
    new_info['mode'] = 'pro'
    new_info['improved_from'] = beat_id

    beat_engine.save_wav(master, str(beat_dir / "master.wav"))
    stem_names = []
    for sn, audio in stems.items():
        beat_engine.save_wav(audio, str(beat_dir / f"{sn}.wav"))
        stem_names.append(sn)
    with open(beat_dir / "info.json", "w") as f:
        json.dump(new_info, f, indent=2)
    if midi_data:
        try:
            with open(str(beat_dir / "composition.mid"), 'wb') as f:
                midi_data.writeFile(f)
        except Exception:
            pass
    with open(beat_dir / "info.txt", "w") as f:
        f.write(f"BeatmakerKiller - Improved\nBPM: {bpm_val}\nKey: {key_val} {scale_val}\nStyle: {style}\n")

    waveform = beat_engine.get_waveform(master, 200)
    now = datetime.now(timezone.utc).isoformat()
    filename = f"trap_{style}_improved_{bpm_val}bpm_{beat_id_new[:8]}.wav"

    beat_doc = {
        "id": beat_id_new, "bpm": bpm_val, "duration": orig["duration"],
        "style": style, "key": key_val, "scale": scale_val,
        "created_at": now, "waveform_data": waveform, "filename": filename,
        "structure": [(s, b) for s, b in structure], "stems": stem_names,
        "info": new_info, "beat_dir": str(beat_dir),
    }
    await db.beats.insert_one(beat_doc)

    return BeatResponse(
        id=beat_doc["id"], bpm=beat_doc["bpm"], duration=beat_doc["duration"],
        style=beat_doc["style"], key=beat_doc["key"], scale=beat_doc["scale"],
        created_at=beat_doc["created_at"], waveform_data=beat_doc["waveform_data"],
        filename=beat_doc["filename"], structure=beat_doc["structure"],
        stems=beat_doc["stems"], info=beat_doc["info"],
    )


class RegeneratePartRequest(BaseModel):
    part: str = Field(..., description="Part to regenerate: drums, melody, harmony, bass, fx")


@api_router.post("/beats/{beat_id}/regenerate-part", response_model=BeatResponse)
async def regenerate_part(beat_id: str, request: RegeneratePartRequest):
    """Regenerate only a specific stem (drums/melody/harmony/bass/fx), keep the rest."""
    valid_parts = ["drums", "melody", "harmony", "bass", "fx"]
    if request.part not in valid_parts:
        raise HTTPException(400, f"Invalid part. Use: {valid_parts}")

    orig = await db.beats.find_one({"id": beat_id}, {"_id": 0})
    if not orig:
        raise HTTPException(404, "Beat not found")

    orig_dir = orig.get("beat_dir", str(BEATS_DIR / beat_id))

    # Load original stems from disk
    import scipy.io.wavfile as wavfile
    original_stems = {}
    for stem_name in ["drums", "melody", "harmony", "bass", "fx"]:
        stem_path = os.path.join(orig_dir, f"{stem_name}.wav")
        if os.path.exists(stem_path):
            sr, data = wavfile.read(stem_path)
            original_stems[stem_name] = data.astype(np.float32) / 32767.0
        else:
            original_stems[stem_name] = None

    # Re-render full beat with a new seed to get new stems
    new_seed = (hash(beat_id) % 100000) + np.random.randint(10000, 50000)
    beat_engine.load_user_samples(str(SAMPLES_DIR))
    comp_data = await ai_composition(orig["bpm"], orig["style"], orig["key"], orig["scale"])

    _, new_stems, structure, new_info, midi_data = beat_engine.render_full_beat(
        orig["bpm"], orig["duration"], orig["style"], orig["key"], orig["scale"],
        seed=new_seed, ai_comp=comp_data, pro_mode=True
    )

    # Replace only the requested part, keep the rest from original
    final_stems = {}
    for stem_name in ["drums", "melody", "harmony", "bass", "fx"]:
        if stem_name == request.part:
            final_stems[stem_name] = new_stems[stem_name]
        elif original_stems.get(stem_name) is not None:
            # Match lengths
            orig_len = len(original_stems[stem_name])
            new_len = len(new_stems[stem_name])
            if orig_len == new_len:
                final_stems[stem_name] = original_stems[stem_name]
            elif orig_len < new_len:
                padded = np.zeros(new_len, np.float32)
                padded[:orig_len] = original_stems[stem_name]
                final_stems[stem_name] = padded
            else:
                final_stems[stem_name] = original_stems[stem_name][:new_len]
        else:
            final_stems[stem_name] = new_stems[stem_name]

    # Remix master
    target_len = len(new_stems[request.part])
    master = np.zeros(target_len, np.float32)
    sm = {'drums': .85, 'melody': .7, 'harmony': .5, 'bass': .9, 'fx': .4}
    for name, audio in final_stems.items():
        al = min(len(audio), target_len)
        master[:al] += audio[:al] * sm.get(name, .5)
    pk = np.max(np.abs(master))
    if pk > 0:
        master = master / pk * .92

    # Save new beat
    beat_id_new = str(uuid.uuid4())
    beat_dir = BEATS_DIR / beat_id_new
    beat_dir.mkdir(parents=True, exist_ok=True)

    beat_engine.save_wav(master, str(beat_dir / "master.wav"))
    stem_names = []
    for sn, audio in final_stems.items():
        beat_engine.save_wav(audio, str(beat_dir / f"{sn}.wav"))
        stem_names.append(sn)
    with open(beat_dir / "info.json", "w") as f:
        json.dump(new_info, f, indent=2)
    if midi_data:
        try:
            with open(str(beat_dir / "composition.mid"), 'wb') as f:
                midi_data.writeFile(f)
        except Exception:
            pass
    with open(beat_dir / "info.txt", "w") as f:
        f.write(f"BeatmakerKiller - Partial Regen ({request.part})\nBPM: {orig['bpm']}\nKey: {orig['key']} {orig['scale']}\nStyle: {orig['style']}\n")

    waveform = beat_engine.get_waveform(master, 200)
    now = datetime.now(timezone.utc).isoformat()
    filename = f"trap_{orig['style']}_regen_{request.part}_{orig['bpm']}bpm_{beat_id_new[:8]}.wav"

    new_info['mode'] = 'pro'
    new_info['regenerated_part'] = request.part
    new_info['regenerated_from'] = beat_id
    new_info['score'] = beat_engine.score_beat(master, final_stems)

    beat_doc = {
        "id": beat_id_new, "bpm": orig["bpm"], "duration": orig["duration"],
        "style": orig["style"], "key": orig["key"], "scale": orig["scale"],
        "created_at": now, "waveform_data": waveform, "filename": filename,
        "structure": [(s, b) for s, b in structure], "stems": stem_names,
        "info": new_info, "beat_dir": str(beat_dir),
    }
    await db.beats.insert_one(beat_doc)

    return BeatResponse(
        id=beat_doc["id"], bpm=beat_doc["bpm"], duration=beat_doc["duration"],
        style=beat_doc["style"], key=beat_doc["key"], scale=beat_doc["scale"],
        created_at=beat_doc["created_at"], waveform_data=beat_doc["waveform_data"],
        filename=beat_doc["filename"], structure=beat_doc["structure"],
        stems=beat_doc["stems"], info=beat_doc["info"],
    )


app.include_router(api_router)

# Desktop mode: serve React build as static files
STATIC_DIR = ROOT_DIR / "static"
if DESKTOP_MODE:
    import mimetypes
    from starlette.responses import FileResponse as StarletteFileResponse, HTMLResponse

    # Mount CRA static assets if they exist
    if (STATIC_DIR / "static").exists():
        from starlette.staticfiles import StaticFiles
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR / "static")), name="react-static")

    DIAGNOSTIC_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>BeatmakerKiller</title>
<style>body{margin:0;background:#09090B;color:#fff;font-family:'Segoe UI',sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh}
.box{max-width:500px;padding:40px;text-align:center}
.logo{width:56px;height:56px;background:#F94144;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;font-size:28px;margin-bottom:16px}
h1{font-size:20px;letter-spacing:2px;margin:0 0 8px}
.sub{font-size:11px;color:#8A8A93;letter-spacing:1px;margin:0 0 20px}
.msg{background:#1a1a1e;border:1px solid #27272A;border-radius:6px;padding:16px;text-align:left;margin:12px 0}
.msg p{font-size:11px;color:#ccc;line-height:1.6;margin:4px 0}
code{background:#09090B;border:1px solid #27272A;border-radius:3px;padding:4px 8px;font-size:10px;color:#10B981;display:block;margin:4px 0}
.ok{color:#10B981;font-size:12px;margin-top:16px}</style></head><body>
<div class="box"><div class="logo">&#9889;</div><h1>TRAP STUDIO PRO</h1>
<p class="sub">MOTEUR OK - FRONTEND NON COMPILE</p>
<div class="msg"><p>Ouvre un terminal et lance :</p>
<code>cd desktop</code><code>build.bat</code>
<p>Ou manuellement :</p>
<code>cd frontend && npm install && npm run build</code>
<code>xcopy /s /e /y frontend\\build\\* backend\\static\\</code></div>
<p class="ok">API OK: http://localhost:8001/api/</p></div></body></html>"""

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # Check if static build exists (check every request in case it was added after startup)
        index_file = STATIC_DIR / "index.html"
        if not index_file.exists():
            return HTMLResponse(DIAGNOSTIC_HTML)

        if not full_path or full_path == "/":
            return StarletteFileResponse(str(index_file), media_type="text/html")

        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            mime, _ = mimetypes.guess_type(str(file_path))
            return StarletteFileResponse(str(file_path), media_type=mime or "application/octet-stream")

        # SPA fallback
        return StarletteFileResponse(str(index_file), media_type="text/html")


app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    if client:
        client.close()
