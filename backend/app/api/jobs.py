"""Cut job creation and status endpoints."""
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from app import crud, db
from app.services import ffmpeg_service
from app.core.config import EXPORTS_DIR

router = APIRouter(prefix="/api/jobs")


class JobCreate(BaseModel):
    video_id: str
    start: float
    end: float
    precise: bool = Field(default=False, description="Re-encode for frame-accurate cuts")


class JobOut(BaseModel):
    id: str
    video_id: str
    start: float
    end: float
    precise: bool
    status: str
    output_path: str | None = None
    error: str | None = None
    created_at: str
    completed_at: str | None = None
    download_url: str | None = None


def run_cut(job_id: str, video_id: str, start: float, end: float, precise: bool) -> None:
    conn = db.get_conn()
    try:
        crud.update_job(conn, job_id, "processing")
        src = crud.get_video(conn, video_id)
        if not src:
            raise RuntimeError("source video not found")
        input_path = Path(src["stored_path"])
        output = ffmpeg_service.cut_video(video_id, input_path, start, end, precise=precise)
        crud.update_job(conn, job_id, "completed", output_path=str(output))
    except Exception as exc:  # noqa: BLE001
        crud.update_job(conn, job_id, "failed", error=str(exc))
    finally:
        conn.close()


@router.post("", response_model=JobOut)
def create_job(job: JobCreate, background_tasks: BackgroundTasks):
    conn = db.get_conn()
    try:
        video = crud.get_video(conn, job.video_id)
        if not video:
            raise HTTPException(status_code=404, detail="video not found")
        duration = video["duration"] or 0
        if job.start < 0:
            raise HTTPException(status_code=400, detail="start must be >= 0")
        if job.end <= job.start:
            raise HTTPException(status_code=400, detail="end must be after start")
        if job.end > duration + 1:
            raise HTTPException(
                status_code=400, detail=f"end ({job.end}) exceeds duration ({duration})"
            )
        row = crud.create_job(
            conn, job.video_id, job.start, job.end, precise=job.precise
        )
    finally:
        conn.close()

    background_tasks.add_task(run_cut, row["id"], job.video_id, job.start, job.end,
                              job.precise)
    return JobOut(**{**row, "download_url": None, "precise": job.precise})


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str):
    conn = db.get_conn()
    try:
        row = crud.get_job(conn, job_id)
    finally:
        conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="job not found")
    result = dict(row)
    result["precise"] = bool(result.get("precise"))
    if row["status"] == "completed" and row["output_path"]:
        name = Path(row["output_path"]).name
        result["download_url"] = name
    return JobOut(**result)
