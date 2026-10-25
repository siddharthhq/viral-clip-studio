"""Serve finished clip files for download."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.config import EXPORTS_DIR
from app.core.security import safe_path

router = APIRouter(prefix="/api/exports")


@router.get("/{filename}")
def export_file(filename: str):
    path = safe_path("exports", filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="export not found")
    return FileResponse(path, media_type="video/mp4", filename=filename)
