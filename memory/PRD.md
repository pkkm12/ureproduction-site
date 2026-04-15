# Trap Studio - AI Beat Generator

## Problem Statement
Build a professional trap beat/instrumental generator web app that generates random, professional-quality trap instrumentals with AI assistance, allowing users to customize parameters and download beats as WAV files.

## Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI (dark DAW-inspired theme)
- **Backend**: FastAPI + MongoDB (Motor async driver)
- **AI**: OpenAI GPT-4o-mini via emergentintegrations for beat composition
- **Audio**: numpy + scipy for audio synthesis (kick, snare, hi-hat, 808 bass, melody)
- **Storage**: WAV files in /tmp/beats/, metadata in MongoDB

## User Personas
- Music producers seeking quick beat inspiration
- Content creators needing trap instrumentals
- Beat makers experimenting with AI-generated patterns

## Core Requirements
- AI-assisted trap beat generation with professional quality
- Customizable BPM (60-200), duration (4-60s), mood (dark/melodic/hard/chill/aggressive)
- WAV format output
- Audio preview/playback in browser
- Download to user's chosen folder via browser dialog
- Beat history management

## What's Been Implemented (Feb 2026)
- Full backend with audio synthesis engine (kick, snare, hihat, 808, melody)
- AI composition via OpenAI GPT-4o-mini
- Fallback algorithmic composition when AI fails
- All CRUD endpoints for beats
- Dark DAW-style UI with Outfit/IBM Plex Sans/JetBrains Mono fonts
- BPM slider, duration selector, mood grid, generate button
- Waveform visualization, audio playback, download
- Beat history with load/delete functionality
- French UI

## Prioritized Backlog
### P0
- All core features implemented ✓

### P1
- Add stereo audio support
- Add reverb/delay effects
- Add volume control slider

### P2
- User accounts & saved beats library
- Beat sharing functionality
- Export in multiple formats (MP3, FLAC)
- Custom sample upload/import

## Next Tasks
- Volume control for playback
- Audio effects (reverb, delay)
- Batch generation
- Export format options
