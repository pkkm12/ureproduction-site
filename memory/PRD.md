# Trap Studio Pro - PRD

## Problem Statement
Create a professional trap beatmaker web application that generates complete trap instrumentals using user-imported sounds. No internal default sounds imposed.

## Core Requirements
1. Import user samples (kick, snare, hat, 808, melody, etc.) - if no sample uploaded, generate MIDI/patterns only (silence mode)
2. Generate full song structure (intro, verse, chorus, drop, outro)
3. Create realistic trap patterns (hi-hat rolls, 808 glides, humanized swing, velocity variations)
4. FL Studio compatible multi-track MIDI export and ZIP of separated WAV stems
5. Intelligent Beatmaker Assistant: multi-generation (3-5 beats), scoring, AI improvement, partial regeneration

## Architecture
- Frontend: React + Shadcn UI (port 3000)
- Backend: FastAPI (port 8001, prefix /api)
- Database: MongoDB
- Audio: numpy/scipy for synthesis, midiutil for MIDI
- AI: OpenAI (gpt-4o-mini) via Emergent LLM key for composition

## Key API Endpoints
- `POST /api/beats/generate` - Single beat generation
- `POST /api/beats/generate-multi` - Multi-generation (3 beats)
- `POST /api/beats/{id}/improve` - AI improvement
- `POST /api/beats/{id}/regenerate-part` - Partial regeneration (drums/melody/bass/harmony/fx)
- `POST /api/beats/{id}/variation` - Seed variation
- `GET /api/beats/{id}/audio` - Stream WAV
- `GET /api/beats/{id}/midi` - Download MIDI
- `POST /api/samples/upload` - Upload WAV samples

## What's Implemented (Complete)
- [x] Audio engine with professional trap patterns, swing, velocity, humanization
- [x] 10-track MIDI export (FL Studio compatible)
- [x] Silence mode (no default sounds)
- [x] Artist Presets (Metro Boomin, Travis Scott, Lil Baby, Central Cee, Southside)
- [x] PRO mode
- [x] Multi-sample upload per track
- [x] Structure preview (intro/verse/chorus/outro)
- [x] Waveform display & playback
- [x] Stem mixer
- [x] Export to folder (File System Access API)
- [x] **Intelligent Assistant - Multi-generation (3 beats)** - TESTED & STABLE
- [x] **Intelligent Assistant - Scoring system** (density/energy/groove/balance) - TESTED & STABLE
- [x] **Intelligent Assistant - AI Improvement** - TESTED & STABLE
- [x] **Intelligent Assistant - Partial regeneration** (drums/melody/bass/harmony/fx) - TESTED & STABLE

## Backlog
- P1: Mode "Qualite Max" (generate multiple variations internally, keep best patterns)
- P1: Export to FL Studio improved workflow (ZIP/MIDI with clear instructions)
- P2: User-saved kits (saving combinations of uploaded samples)
- P2: Clear UI message about web vs desktop download limitations

## Testing
- Iterations 1-8: Basic features, MIDI, presets, PRO mode
- Iteration 9: Intelligent Assistant (100% pass rate - backend + frontend)
