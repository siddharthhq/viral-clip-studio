"""Save an uploaded video to the data directory with validation."""
import shutil
from pathlib import Path
from fastapi import UploadFile, HTTPException

from . import ffmpeg_service
from ..core.config import UPLOADS_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_MB
from ..core.security import validate_filename


def save_upload(file: UploadFile) -> tuple[str, Path, int]:
    name = validate_filename(file.filename or "upload")
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"unsupported file type: {ext}")

    video_id = str(__import__("uuid").uuid4())
    stored = UPLOADS_DIR / f"{video_id}{ext}"

    size = 0
    try:
        with open(stored, "wb") as out:
            while True:
                chunk = file.file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(
                        status_code=413,
                        detail=f"file too large (limit {MAX_UPLOAD_MB} MB)",
                    )
                out.write(chunk)
    except HTTPException:
        stored.unlink(missing_ok=True)
        raise

    return video_id, stored, size
