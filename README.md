# Viral Clip Studio

Local-first macOS web app for cutting video clips. Zero cloud, zero paid APIs,
zero authentication. Everything runs on your Mac: React + Vite frontend,
Python + FastAPI backend, FFmpeg + ffprobe for real video processing, local
filesystem storage.

Built for an Apple Silicon M2 with 8 GB RAM — lightweight by design.

## Stack

- Frontend: React 18 + TypeScript + Vite (plain CSS dark theme, no Tailwind)
- Backend: Python 3.12 + FastAPI + uvicorn
- Processing: ffmpeg / ffprobe (stream copy for fast cuts), whisper.cpp for local transcription
- Storage: local filesystem under `backend/data/`, sqlite metadata DB
- Tests: pytest (backend), vitest (frontend)

## Project layout

```
viral-clip-studio/
├── backend/            # FastAPI app (runs on 127.0.0.1:8000)
│   ├── app/            # source package
│   ├── tests/          # pytest suite
│   ├── requirements.txt
│   └── .venv/          # created on setup (gitignored)
├── frontend/           # Vite + React app (runs on :5173)
│   ├── src/
│   ├── tests/          # vitest suite
│   ├── dist/           # build output (gitignored)
│   └── node_modules/   # created on setup (gitignored)
└── backend/data/       # runtime: uploads/, exports/, jobs/, transcripts/, models/, vcs.db (gitignored)
```

## Prerequisites

- Node (tested with v22)
- Python 3.12 (Python 3.15 lacks prebuilt pydantic-core wheels and needs rust)
- ffmpeg + ffprobe on `PATH` (homebrew: `brew install ffmpeg`)
- whisper.cpp (`whisper-cli`) on `PATH` for local transcription (homebrew: `brew install whisper.cpp`)

## Setup (one time)

```bash
# backend
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# frontend
cd ../frontend
npm install   # set npm_config_cache if you hit npm cache permission errors
```

## Run both servers

Terminal 1 — backend:
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend:
```bash
cd frontend
npm run dev      # http://localhost:5173
```

Then open http://localhost:5173. The backend is bound to 127.0.0.1 only.

CORS is pre-configured to allow `http://localhost:5173` and `http://127.0.0.1:5173`.

## Run tests

Backend:
```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -q
```

Frontend:
```bash
cd frontend
npm run test        # vitest run
npm run build       # tsc + vite build
```

## Testing a short video export (end to end)

1. Start both servers (above).
2. Open http://localhost:5173.
3. Drag a short video (MP4/MOV/MKV, under ~2 GB) into the drop zone, or click to browse.
4. The app uploads it to the backend, runs ffprobe, and shows the real duration,
   resolution, format, and size plus a playable preview.
5. Enter a start and end time (mm:ss) within the source duration and click
   **Cut clip**. The backend runs ffmpeg to cut that section into
   `backend/data/exports/<id>.mp4` using stream copy (fast, no re-encode).
6. Poll the job status; when **Completed** appears, click **Download MP4** to
   save the real cut file.
7. The original upload stays untouched under `backend/data/uploads/`.

## Milestone 2 — AI Clip Discovery

### Local transcription (whisper.cpp)

After uploading a video, click **Transcribe** to run whisper.cpp locally on the
video's audio. The backend extracts 16 kHz mono WAV via ffmpeg, then invokes
`whisper-cli` with a lightweight multilingual model (`tiny` by default, ~39 MB).
Transcript segments are cached in `backend/data/transcripts/` and the sqlite DB
so the same video is never re-transcribed.

**Model storage:** The default `tiny` model is ~39 MB. Larger models (base,
small, medium) are more accurate but slower and use more RAM. On an M2 with
8 GB RAM, `tiny` or `base` is recommended. Set `VCS_WHISPER_MODEL_PATH` to
point at a downloaded `ggml-*.bin` model, or place it in `backend/data/models/`.

**Environment variables:**
- `VCS_WHISPER_BIN` — path to whisper-cli (default: `whisper-cli`)
- `VCS_WHISPER_MODEL` — model name (default: `tiny`)
- `VCS_WHISPER_MODEL_PATH` — explicit path to a `.bin` model file
- `VCS_WHISPER_LANGUAGE` — language code or `auto` (default: `auto`)
- `VCS_WHISPER_THREADS` — CPU threads (default: `4`)

### AI candidate discovery

After transcription, click **Find clips** to analyze the transcript and surface
ranked clip candidates. Two modes are available:

- **Local heuristic** (default, no API key): scores candidates using word
  density, punctuation, sentence boundaries, and length. Runs entirely on your
  Mac with no data leaving the machine.
- **Hosted (OpenRouter-compatible)** (optional): sends transcript text only —
  never the original video or audio — to your configured OpenRouter endpoint
  for semantic ranking. Requires `VCS_OPENROUTER_API_KEY` and
  `VCS_OPENROUTER_MODEL` environment variables. Never uses a paid model or
  paid fallback silently.

**Environment variables:**
- `VCS_OPENROUTER_API_KEY` — your OpenRouter API key (server-side only)
- `VCS_OPENROUTER_BASE_URL` — API base URL (default: `https://openrouter.ai/api/v1`)
- `VCS_OPENROUTER_MODEL` — model name (required for hosted mode)
- `VCS_ANALYSIS_MODE` — `local` or `hosted` (default: `local`)
- `VCS_MAX_CANDIDATES` — max candidates to return (default: `8`)
- `VCS_MIN_CLIP_DURATION` — minimum clip length in seconds (default: `3.0`)
- `VCS_MAX_CLIP_DURATION` — maximum clip length in seconds (default: `60.0`)

Each candidate shows a score (estimate, not a virality guarantee), hook,
context/buildup, payoff, strengths, weaknesses, and transcript evidence.
Click **Export** on any candidate to create a real MP4 clip using the existing
FFmpeg service.

## API

- `GET /health` — health + ffmpeg/ffprobe presence
- `POST /api/videos` (multipart `file`) — upload, returns video metadata
- `GET /api/videos/{id}` — video metadata + preview URL
- `POST /api/jobs` (`video_id`, `start`, `end`, `precise`) — create a cut job
- `GET /api/jobs/{id}` — job status + `download_url` when completed
- `GET /api/exports/{filename}` — download a finished MP4
- `POST /api/transcription/{video_id}` — start a transcription job
- `GET /api/transcription/transcript/{video_id}` — get cached transcript
- `GET /api/transcription/status/{job_id}` — transcription job status
- `GET /api/analysis/config` — analysis configuration (no secrets)
- `POST /api/analysis/{video_id}` — start an analysis job
- `GET /api/analysis/candidates/{video_id}` — get ranked clip candidates
- `GET /api/analysis/status/{job_id}` — analysis job status

## Security notes

- All subprocess calls use argument arrays (`shell=False`); user input is never
  interpolated into a shell string.
- File access is confined to `backend/data/`; paths are resolved and checked
  against that directory before any read/write.
- Only whitelisted video extensions are accepted.
- OpenRouter API keys live server-side in environment variables only; they are
  never sent to the browser.
- Hosted analysis sends transcript text only, not the original video or audio.

## What's intentionally not in this milestone

No caption designer, swipe-review feedback, generative video, or paid services.
Those are planned for later milestones.
