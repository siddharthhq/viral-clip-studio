"""Transcript caching and retrieval. Stores segments locally to avoid re-transcription."""
import json
import uuid
from pathlib import Path
from ..core.config import TRANSCRIPTS_DIR
from .. import crud, db
from ..services import whisper_service


def transcribe_video(video_id: str, stored_path: str, language: str = "auto",
                     model: str | None = None, threads: int = 4) -> dict:
    """Transcribe a video's audio. Returns {segments, model, language, from_cache}.

    If a transcript already exists for this video, returns the cached copy.
    Otherwise extracts audio, runs whisper-cli, and caches the result.
    """
    conn = db.get_conn()
    try:
        cached = crud.get_transcript(conn, video_id)
        if cached:
            return {
                "segments": json.loads(cached["segments_json"]),
                "model": cached["model"],
                "language": cached["language"],
                "from_cache": True,
            }
    finally:
        conn.close()

    video_path = Path(stored_path)
    if not video_path.exists():
        raise RuntimeError(f"Source video not found: {stored_path}")

    # Extract audio to a temp WAV in the transcripts dir.
    audio_path = TRANSCRIPTS_DIR / f"{video_id}.wav"
    try:
        whisper_service.extract_audio(video_path, audio_path)
        data = whisper_service.transcribe(audio_path, language=language, threads=threads)
        segments = whisper_service.extract_segments(data)
        detected_lang = data.get("result", {}).get("language", language)

        model_name = model or whisper_service.WHISPER_MODEL
        segments_json = json.dumps(segments)

        conn = db.get_conn()
        try:
            crud.create_transcript(conn, video_id, model_name, detected_lang, segments_json)
        finally:
            conn.close()

        return {
            "segments": segments,
            "model": model_name,
            "language": detected_lang,
            "from_cache": False,
        }
    finally:
        # Clean up temp WAV.
        try:
            audio_path.unlink(missing_ok=True)
        except OSError:
            pass


def get_cached_transcript(video_id: str) -> dict | None:
    """Return cached transcript segments for a video, or None."""
    conn = db.get_conn()
    try:
        cached = crud.get_transcript(conn, video_id)
    finally:
        conn.close()
    if not cached:
        return None
    return {
        "segments": json.loads(cached["segments_json"]),
        "model": cached["model"],
        "language": cached["language"],
        "from_cache": True,
    }


def get_transcript_segments(video_id: str) -> list[dict] | None:
    """Return just the segment list, or None if not cached."""
    t = get_cached_transcript(video_id)
    return t["segments"] if t else None
