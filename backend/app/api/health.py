"""Health endpoint."""
import shutil
from fastapi import APIRouter

from app.core.config import FFMPEG_BIN, FFPROBE_BIN

router = APIRouter()


@router.get("/health")
def health():
    return {
        "status": "ok",
        "ffmpeg": shutil.which(FFMPEG_BIN) is not None,
        "ffprobe": shutil.which(FFPROBE_BIN) is not None,
    }
