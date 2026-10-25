"""Transcription endpoints: start job, get transcript, check status."""
import os
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app import crud, db
from app.core.config import WHISPER_LANGUAGE, WHISPER_THREADS
from app.services import transcript_service, whisper_service

router = APIRouter(prefix="/api/transcription")


class TranscribeRequest(BaseModel):
    language: str = WHISPER_LANGUAGE
    threads: int = WHISPER_THREADS


class TranscribeResponse(BaseModel):
    job_id: str
    status: str


def _run_transcription(job_id: str, video_id: str, stored_path: str,
                       language: str, threads: int) -> None:
    conn = db.get_conn()
    try:
        crud.update_job(conn, job_id, "processing", progress=10)
        result = transcript_service.transcribe_video(
            video_id, stored_path, language=language, threads=threads
        )
        segments_json = json.dumps(result["segments"])
        crud.update_job(
            conn, job_id, "completed", progress=100,
            result_json=json.dumps({
                "segments": result["segments"],
                "model": result["model"],
                "language": result["language"],
                "from_cache": result["from_cache"],
            }),
        )
    except Exception as exc:  # noqa: BLE001
        crud.update_job(conn, job_id, "failed", error=str(exc))
    finally:
        conn.close()


import json  # noqa: E402


@router.post("/{video_id}", response_model=TranscribeResponse)
def transcribe_video_endpoint(video_id: str, req: TranscribeRequest,
                              background_tasks: BackgroundTasks):
    conn = db.get_conn()
    try:
        video = crud.get_video(conn, video_id)
        if not video:
            raise HTTPException(status_code=404, detail="video not found")
        # Check for existing transcript.
        existing = crud.get_transcript(conn, video_id)
        if existing:
            return TranscribeResponse(
                job_id="cached", status="cached"
            )
        # Prevent duplicate transcription jobs for same video.
        existing_jobs = conn.execute(
            "SELECT id, status FROM jobs WHERE video_id = ? AND job_type = 'transcribe' "
            "ORDER BY created_at DESC LIMIT 1",
            (video_id,),
        ).fetchall()
        if existing_jobs:
            row = dict(existing_jobs[0])
            if row["status"] in ("queued", "processing"):
                return TranscribeResponse(job_id=row["id"], status=row["status"])
        jid = crud.create_job(
            conn, video_id, 0, 0, job_type="transcribe"
        )["id"]
    finally:
        conn.close()

    background_tasks.add_task(
        _run_transcription, jid, video_id, video["stored_path"],
        req.language, req.threads,
    )
    return TranscribeResponse(job_id=jid, status="queued")


@router.get("/transcript/{video_id}")
def get_transcript(video_id: str):
    conn = db.get_conn()
    try:
        video = crud.get_video(conn, video_id)
        if not video:
            raise HTTPException(status_code=404, detail="video not found")
        cached = crud.get_transcript(conn, video_id)
    finally:
        conn.close()
    if not cached:
        raise HTTPException(status_code=404, detail="transcript not found")
    return {
        "video_id": video_id,
        "model": cached["model"],
        "language": cached["language"],
        "segments": json.loads(cached["segments_json"]),
        "created_at": cached["created_at"],
    }


@router.get("/status/{job_id}")
def transcription_status(job_id: str):
    conn = db.get_conn()
    try:
        job = crud.get_job(conn, job_id)
    finally:
        conn.close()
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    if job["job_type"] != "transcribe":
        raise HTTPException(status_code=400, detail="not a transcription job")
    result = None
    if job["result_json"]:
        try:
            result = json.loads(job["result_json"])
        except json.JSONDecodeError:
            result = None
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "error": job["error"],
        "result": result,
    }
