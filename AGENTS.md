# Viral Clip Studio — agent instructions

Local-first macOS clip cutter with AI clip discovery (Milestone 2).
React + Vite frontend, Python + FastAPI backend, ffmpeg/ffprobe + whisper.cpp
for local transcription, local filesystem storage. Backend binds to 127.0.0.1 only.
Zero cloud, zero paid APIs by default, no auth.

## Verified environment facts (do not guess)

- Backend **must** run under Python 3.12, not Python 3.15 (no prebuilt pydantic-core wheel, no rust). Use `python3.12 -m venv .venv`.
- ffmpeg + ffprobe + whisper-cli are on PATH via homebrew (`brew install ffmpeg whisper.cpp`).
- Frontend dev server: Vite on `http://localhost:5173`. Backend: `127.0.0.1:8000`.
  CORS allows both `localhost:5173` and `127.0.0.1:5173`.
- Runtime data lives in `backend/data/` (uploads, exports, jobs, transcripts, models, vcs.db) — gitignored, created at run time.
- All ffmpeg/ffprobe/whisper-cli calls use subprocess argument arrays (`shell=False`). User input is never interpolated into a shell string.
- File access is confined to `backend/data/` via path resolution checks (`safe_path`).
- `npm` may complain about a root-owned `~/.npm` cache; workaround: set `npm_config_cache` or chown `~/.npm`.
- whisper.cpp default model is `tiny` (~39 MB, multilingual). Set `VCS_WHISPER_MODEL_PATH` to use a different model.
- OpenRouter API key (`VCS_OPENROUTER_API_KEY`) is server-side only, never sent to the browser. Hosted analysis is optional; local heuristic works without it.

## Exact commands

Backend (terminal 1):
```bash
cd backend
python3.12 -m venv .venv      # one time
source .venv/bin/activate
pip install -r requirements.txt   # one time
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend (terminal 2):
```bash
cd frontend
npm install          # one time
npm run dev          # :5173
npm run test         # vitest
npm run build        # tsc + vite build
```

Backend tests:
```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -q   # 16 tests (8 Milestone 1 + 8 Milestone 2)
```

Open http://localhost:5173 to use the app.

## End-to-end smoke test (Milestone 1)

1. Start both servers.
2. Upload a short video (< ~2 GB, mp4/mov/mkv) via the drop zone.
3. Confirm ffprobe metadata and preview render.
4. Enter start/end within duration, click Cut clip.
5. Wait for job Completed, then Download MP4. A real MP4 appears in `backend/data/exports/`.

## Milestone 2 workflow (AI clip discovery)

1. Upload a video.
2. Click **Transcribe** — backend runs whisper.cpp locally, caches transcript.
3. Review transcript segments; click a segment to seek the preview.
4. Click **Find clips** — local heuristic (or hosted OpenRouter if configured) ranks candidates.
5. Review ranked candidate cards (score, hook, context, payoff, strengths, weaknesses).
6. Click **Export** on a candidate to create a real MP4 clip via FFmpeg.
7. Download the MP4 when the job completes.

## Code boundaries

- `backend/app/main.py` — FastAPI app, CORS, routers, startup DB init.
- `backend/app/api/` — `health`, `videos`, `jobs` (cut), `exports`, `uploads`,
  `transcription` (transcribe/get/status), `analysis` (config/analyze/candidates/status).
- `backend/app/services/ffmpeg_service.py` — ffprobe metadata + ffmpeg cut (arg arrays).
- `backend/app/services/whisper_service.py` — whisper-cli invocation (arg arrays), audio extraction, segment parsing.
- `backend/app/services/transcript_service.py` — transcript caching, avoids re-transcription.
- `backend/app/services/analysis_service.py` — local heuristic + optional OpenRouter hosted analysis.
- `backend/app/services/candidate_service.py` — candidate validation, dedup, overlap removal, global ranking.
- `backend/app/core/security.py` — path confinement to DATA_DIR; filename validation.
- `backend/app/db.py` / `crud.py` — sqlite metadata (videos, jobs, transcripts, clip_candidates).
- `frontend/src/App.tsx` — view state (upload/editor/transcript/candidates/job).
- `frontend/src/services/api.ts` — fetch client to `http://127.0.0.1:8000` (all endpoints).
- `frontend/src/components/` — UploadZone, VideoPreview, ClipEditor, TimelineRange,
  JobCard, TranscriptPreview, AnalysisControls, CandidateCard, CandidateCards.
- `frontend/src/lib/time.ts` — formatTime / parseTime / validateRange / clamp / percentOf (unit-tested).

## Constraints to keep

- No paid APIs, cloud uploads, authentication, paid fallbacks, or paid models by default.
- Keep dependency count low; prefer standard library (sqlite) over new packages.
- Do not shell-concatenate user input; keep `shell=False`.
- Do not change the backend host from 127.0.0.1 without updating CORS.
- Hosted analysis sends transcript text only, never the original video/audio.
- API keys are server-side environment variables only; never committed, never exposed to the browser.
