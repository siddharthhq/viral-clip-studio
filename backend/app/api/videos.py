"""Video upload and metadata endpoints."""
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path

from app.services.storage import save_upload
from app.services import ffmpeg_service
from app import crud, db
from app.models import VideoMeta

router = APIRouter(prefix="/api/videos")


def _row_with_preview(row: dict) -> dict:
    row = dict(row)
    row["preview_url"] = f"/api/uploads/{Path(row['stored_path']).name}"
    return row


@router.post("", response_model=VideoMeta)
async def upload_video(file: UploadFile = File(...)):
    video_id, stored_path, size = save_upload(file)
    meta = ffmpeg_service.extract_meta(stored_path)
    conn = db.get_conn()
    try:
        row = crud.create_video(
            conn, file.filename or stored_path.name, str(stored_path), meta, size
        )
    finally:
        conn.close()
    return VideoMeta(**_row_with_preview(row))


@router.get("/{video_id}", response_model=VideoMeta)
def get_video(video_id: str):
    conn = db.get_conn()
    try:
        row = crud.get_video(conn, video_id)
    finally:
        conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="video not found")
    return VideoMeta(**_row_with_preview(row))
