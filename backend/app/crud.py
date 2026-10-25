"""CRUD helpers over the sqlite database."""
import uuid
from datetime import datetime, timezone
from .db import get_conn


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_video(conn, original_filename: str, stored_path: str, meta: dict, size: int) -> dict:
    vid = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO videos
        (id, original_filename, stored_path, duration, width, height, format, size, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            vid,
            original_filename,
            stored_path,
            meta.get("duration"),
            meta.get("width"),
            meta.get("height"),
            meta.get("format"),
            size,
            now(),
        ),
    )
    conn.commit()
    return get_video(conn, vid)


def get_video(conn, video_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()
    return dict(row) if row else None


def create_job(conn, video_id: str, start: float, end: float, precise: bool = False,
               job_type: str = "cut") -> dict:
    jid = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO jobs (id, video_id, start, end, precise, job_type, progress, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 0, 'queued', ?)
        """,
        (jid, video_id, start, end, 1 if precise else 0, job_type, now()),
    )
    conn.commit()
    return get_job(conn, jid)


def get_job(conn, job_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return dict(row) if row else None


def update_job(conn, job_id: str, status: str, output_path: str | None = None,
               error: str | None = None, progress: int | None = None,
               result_json: str | None = None) -> None:
    fields = ["status = ?", "completed_at = ?"]
    params: list = [status, now() if status in ("completed", "failed") else None]
    if output_path is not None:
        fields.append("output_path = ?")
        params.append(output_path)
    if error is not None:
        fields.append("error = ?")
        params.append(error)
    if progress is not None:
        fields.append("progress = ?")
        params.append(progress)
    if result_json is not None:
        fields.append("result_json = ?")
        params.append(result_json)
    params.append(job_id)
    conn.execute(f"UPDATE jobs SET {', '.join(fields)} WHERE id = ?", params)
    conn.commit()


def get_transcript(conn, video_id: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM transcripts WHERE video_id = ? ORDER BY created_at DESC LIMIT 1",
        (video_id,),
    ).fetchone()
    return dict(row) if row else None


def create_transcript(conn, video_id: str, model: str, language: str,
                      segments_json: str) -> dict:
    tid = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO transcripts (id, video_id, model, language, segments_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (tid, video_id, model, language, segments_json, now()),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM transcripts WHERE id = ?", (tid,)).fetchone()
    return dict(row)


def create_clip_candidate(conn, video_id: str, start: float, end: float, score: float,
                          hook: str | None, context: str | None, payoff: str | None,
                          strengths: str | None, weaknesses: str | None,
                          evidence: str | None, transcript_evidence: str | None) -> dict:
    cid = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO clip_candidates
        (id, video_id, start, end, score, hook, context, payoff, strengths,
         weaknesses, evidence, transcript_evidence, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (cid, video_id, start, end, score, hook, context, payoff, strengths,
         weaknesses, evidence, transcript_evidence, now()),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM clip_candidates WHERE id = ?", (cid,)).fetchone()
    return dict(row)


def get_clip_candidates(conn, video_id: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT * FROM clip_candidates
        WHERE video_id = ?
        ORDER BY score DESC, created_at ASC
        """,
        (video_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def clear_clip_candidates(conn, video_id: str) -> None:
    conn.execute("DELETE FROM clip_candidates WHERE video_id = ?", (video_id,))
    conn.commit()
