# Trap Studio Pro - PRD

## Problem Statement
Professional trap beatmaker web + desktop app. User-imported sounds only (silence mode if no samples). Full song structure, realistic trap patterns, FL Studio MIDI export, intelligent assistant.

## Architecture
- Frontend: React + Shadcn + Craco (@ alias)
- Backend: FastAPI + numpy/scipy audio
- Database: MongoDB (web) / JSON file (desktop)
- AI: emergentintegrations (web) / openai SDK (desktop)
- Desktop: Electron or Browser mode

## Implemented
- [x] Professional audio engine (swing, velocity, humanization)
- [x] 10-track MIDI export
- [x] Silence mode, Artist Presets, PRO mode
- [x] Intelligent Assistant (multi-gen x3, scoring, improve, partial regen)
- [x] Desktop packaging (build-frontend.js, build.bat, start.bat)
- [x] Fixed: emergentintegrations dependency removed for desktop
- [x] Fixed: npm dependency conflicts (ajv, craco, visual-edits)
- [x] Fixed: black screen (frontend build + static serving + diagnostic page)

## Desktop Files
- `desktop/build.bat` — One-click build (calls build-frontend.js)
- `desktop/build-frontend.js` — Cleans deps, builds React, copies to static/
- `desktop/start.bat` — Launch (Python server + browser auto-open)
- `desktop/start-dev.bat` — Launch with Electron window
- `desktop/main.js` — Electron with diagnostics, error logging, build detection
- `backend/file_db.py` — File-based DB for desktop
- `backend/requirements-desktop.txt` — Clean deps (no private packages)

## Backlog
- P1: Mode "Qualite Max"
- P1: Export FL Studio ameliore
- P2: Sauvegarde kits utilisateur
