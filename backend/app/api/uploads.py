"""Serve original uploaded videos for in-browser preview."""
import mimetypes
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.config import UPLOADS_DIR
from app.core.security import safe_path

router = APIRouter(prefix="/api/uploads")


@router.get("/{filename}")
def upload_file(filename: str):
    path = safe_path("uploads", filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="upload not found")
    media_type = mimetypes.guess_type(path.name)[0] or "video/mp4"
    return FileResponse(path, media_type=media_type, filename=filename)
