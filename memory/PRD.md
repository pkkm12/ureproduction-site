# Trap Studio Pro - PRD

## Problem Statement
Create a professional trap beatmaker web + desktop application that generates complete trap instrumentals using user-imported sounds.

## Architecture
- Frontend: React + Shadcn UI
- Backend: FastAPI (Python)
- Database: MongoDB (web) / File-based JSON (desktop)
- Audio: numpy/scipy, midiutil for MIDI
- AI: emergentintegrations (web) / openai SDK (desktop) - conditional fallback
- Desktop: Electron + electron-builder

## What's Implemented
- [x] Audio engine with pro trap patterns, swing, velocity, humanization
- [x] 10-track MIDI export (FL Studio compatible)
- [x] Silence mode, Artist Presets, PRO mode, Multi-sample upload
- [x] Intelligent Assistant (multi-gen, scoring, improve, partial regen)
- [x] Desktop Electron project (build.bat, start-dev.bat, INSTALLATION.md)
- [x] File-based DB for desktop (no MongoDB needed)
- [x] **emergentintegrations removed from desktop deps** - replaced by conditional fallback to openai SDK
- [x] requirements-desktop.txt without private dependencies

## Desktop Build (Windows)
1. Install Python 3.10+ and Node.js 18+
2. Clone project, run `desktop/build.bat`
3. Installer .exe in `desktop/dist/`
4. Optional: add OPENAI_API_KEY in backend/.env for AI compositions

## Backlog
- P1: Mode "Qualite Max"
- P1: Export FL Studio ameliore
- P2: Sauvegarde kits utilisateur
