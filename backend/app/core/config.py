"""Application configuration. All paths are pinned to the app data directory."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = Path(os.getenv("VCS_DATA_DIR", BASE_DIR / "data"))
UPLOADS_DIR = DATA_DIR / "uploads"
EXPORTS_DIR = DATA_DIR / "exports"
JOBS_DIR = DATA_DIR / "jobs"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
MODELS_DIR = DATA_DIR / "models"
DB_PATH = DATA_DIR / "vcs.db"

HOST = os.getenv("VCS_HOST", "127.0.0.1")
PORT = int(os.getenv("VCS_PORT", "8000"))

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
MAX_UPLOAD_MB = int(os.getenv("VCS_MAX_UPLOAD_MB", "2000"))

FFMPEG_BIN = os.getenv("VCS_FFMPEG_BIN", "ffmpeg")
FFPROBE_BIN = os.getenv("VCS_FFPROBE_BIN", "ffprobe")
WHISPER_BIN = os.getenv("VCS_WHISPER_BIN", "whisper-cli")

# Default Whisper model: tiny multilingual (~39 MB). Fast on M2 8 GB RAM,
# acceptable accuracy for clip discovery. Override with VCS_WHISPER_MODEL.
WHISPER_MODEL = os.getenv("VCS_WHISPER_MODEL", "tiny")
WHISPER_MODEL_PATH = os.getenv("VCS_WHISPER_MODEL_PATH", "")
WHISPER_LANGUAGE = os.getenv("VCS_WHISPER_LANGUAGE", "auto")
WHISPER_THREADS = int(os.getenv("VCS_WHISPER_THREADS", "4"))

# OpenRouter-compatible hosted analysis (optional). Credentials live server-side
# in environment variables only. Never sent to the browser.
OPENROUTER_API_KEY = os.getenv("VCS_OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("VCS_OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL = os.getenv("VCS_OPENROUTER_MODEL", "")

# Analysis defaults
ANALYSIS_MODE = os.getenv("VCS_ANALYSIS_MODE", "local")  # local | hosted
MAX_CANDIDATES = int(os.getenv("VCS_MAX_CANDIDATES", "8"))
MIN_CLIP_DURATION = float(os.getenv("VCS_MIN_CLIP_DURATION", "3.0"))
MAX_CLIP_DURATION = float(os.getenv("VCS_MAX_CLIP_DURATION", "60.0"))
CHUNK_DURATION = float(os.getenv("VCS_CHUNK_DURATION", "60.0"))
CHUNK_OVERLAP = float(os.getenv("VCS_CHUNK_OVERLAP", "10.0"))

# CORS origins allowed to call the API (Vite dev server + direct access)
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

for d in (UPLOADS_DIR, EXPORTS_DIR, JOBS_DIR, TRANSCRIPTS_DIR, MODELS_DIR):
    d.mkdir(parents=True, exist_ok=True)
