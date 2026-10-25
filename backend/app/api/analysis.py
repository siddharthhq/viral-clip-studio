"""AI analysis endpoints: configure, analyze, get candidates."""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app import crud, db
from app.core.config import MAX_CANDIDATES
from app.services import analysis_service, candidate_service
from app.services import transcript_service

router = APIRouter(prefix="/api/analysis")


class AnalyzeRequest(BaseModel):
    mode: str = "local"
    max_candidates: int = MAX_CANDIDATES


class AnalyzeResponse(BaseModel):
    job_id: str
    status: str
    mode_used: str
    hosted_available: bool


class CandidateOut(BaseModel):
    id: str
    video_id: str
    start: float
    end: float
    score: float
    hook: str | None = None
    context: str | None = None
    payoff: str | None = None
    strengths: str | None = None
    weaknesses: str | None = None
    evidence: str | None = None
    transcript_evidence: str | None = None
    source: str = "local"
    created_at: str


def _run_analysis(job_id: str, video_id: str, mode: str,
                  max_candidates: int) -> None:
    conn = db.get_conn()
    try:
        crud.update_job(conn, job_id, "processing", progress=10)
        # Get cached transcript.
        transcript = crud.get_transcript(conn, video_id)
        if not transcript:
            crud.update_job(conn, job_id, "failed",
                            error="No transcript found. Transcribe the video first.")
            return
        segments = json.loads(transcript["segments_json"])
        # Get video duration.
        video = crud.get_video(conn, video_id)
        duration = video["duration"] or 0
        crud.update_job(conn, job_id, "processing", progress=40)

        result = analysis_service.analyze_transcript(
            segments, duration, mode=mode, max_candidates=max_candidates
        )
        crud.update_job(conn, job_id, "processing", progress=80)

        # Store candidates.
        crud.clear_clip_candidates(conn, video_id)
        for cand in result["candidates"]:
            crud.create_clip_candidate(
                conn, video_id,
                cand["start"], cand["end"], cand["score"],
                cand.get("hook"), cand.get("context"), cand.get("payoff"),
                cand.get("strengths"), cand.get("weaknesses"),
                cand.get("evidence"), cand.get("transcript_evidence"),
            )

        crud.update_job(
            conn, job_id, "completed", progress=100,
            result_json=json.dumps({
                "candidates": result["candidates"],
                "mode_used": result["mode_used"],
                "hosted_available": result["hosted_available"],
                "error": result["error"],
            }),
        )
    except Exception as exc:  # noqa: BLE001
        crud.update_job(conn, job_id, "failed", error=str(exc))
    finally:
        conn.close()


import json  # noqa: E402


@router.get("/config")
def analysis_config():
    return analysis_service.analysis_config()


@router.post("/{video_id}", response_model=AnalyzeResponse)
def analyze_video(video_id: str, req: AnalyzeRequest,
                  background_tasks: BackgroundTasks):
    conn = db.get_conn()
    try:
        video = crud.get_video(conn, video_id)
        if not video:
            raise HTTPException(status_code=404, detail="video not found")
        # Prevent duplicate analysis jobs.
        existing = conn.execute(
            "SELECT id, status FROM jobs WHERE video_id = ? AND job_type = 'analyze' "
            "ORDER BY created_at DESC LIMIT 1",
            (video_id,),
        ).fetchall()
        if existing:
            row = dict(existing[0])
            if row["status"] in ("queued", "processing"):
                return AnalyzeResponse(
                    job_id=row["id"], status=row["status"],
                    mode_used=req.mode, hosted_available=False,
                )
        jid = crud.create_job(
            conn, video_id, 0, 0, job_type="analyze"
        )["id"]
    finally:
        conn.close()

    background_tasks.add_task(
        _run_analysis, jid, video_id, req.mode, req.max_candidates,
    )
    cfg = analysis_service.analysis_config()
    return AnalyzeResponse(
        job_id=jid, status="queued",
        mode_used=req.mode, hosted_available=cfg["hosted_available"],
    )


@router.get("/candidates/{video_id}", response_model=list[CandidateOut])
def get_candidates(video_id: str):
    conn = db.get_conn()
    try:
        video = crud.get_video(conn, video_id)
        if not video:
            raise HTTPException(status_code=404, detail="video not found")
        rows = crud.get_clip_candidates(conn, video_id)
    finally:
        conn.close()
    return [CandidateOut(**r) for r in rows]


@router.get("/status/{job_id}")
def analysis_status(job_id: str):
    conn = db.get_conn()
    try:
        job = crud.get_job(conn, job_id)
    finally:
        conn.close()
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    if job["job_type"] != "analyze":
        raise HTTPException(status_code=400, detail="not an analysis job")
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
