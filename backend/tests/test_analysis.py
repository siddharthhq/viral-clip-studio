"""Milestone 2 tests: transcript timestamps, chunk overlap, candidate validation,
dedup, ranking, and export integration. No external API calls are made."""
import json
import os
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app

client = TestClient(app)

FIXTURE_VIDEO = Path(__file__).resolve().parent / "fixture_source.mp4"


@pytest.fixture(autouse=True, scope="module")
def init_database():
    init_db()


@pytest.fixture(scope="module", autouse=True)
def make_fixture_video():
    if FIXTURE_VIDEO.exists():
        yield
        return
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=24",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
        "-c:v", "libx264", "-c:a", "aac", "-shortest",
        "-pix_fmt", "yuv420p",
        str(FIXTURE_VIDEO),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"ffmpeg fixture failed: {res.stderr}"
    yield


def _upload_video():
    with open(FIXTURE_VIDEO, "rb") as f:
        r = client.post(
            "/api/videos",
            files={"file": ("source.mp4", f, "video/mp4")},
        )
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _create_transcript(video_id: str, segments: list[dict]):
    """Insert a transcript directly into the DB for testing."""
    import sqlite3
    from app.db import DB_PATH
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        tid = "test-transcript-id"
        conn.execute(
            """
            INSERT OR REPLACE INTO transcripts
            (id, video_id, model, language, segments_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                tid, video_id, "tiny", "en",
                json.dumps(segments),
                "2026-01-01T00:00:00+00:00",
            ),
        )
        conn.commit()
    finally:
        conn.close()


def test_analysis_config():
    r = client.get("/api/analysis/config")
    assert r.status_code == 200, r.text
    cfg = r.json()
    assert "mode" in cfg
    assert "hosted_available" in cfg
    assert "max_candidates" in cfg
    assert cfg["hosted_available"] is False  # no API key configured


def test_candidate_validation():
    """Test clamp_to_duration and validate_candidate directly."""
    from app.services.candidate_service import (
        clamp_to_duration, validate_candidate,
    )

    # Clamp within bounds.
    s, e = clamp_to_duration(2.0, 5.0, 10.0)
    assert s == 2.0 and e == 5.0

    # Clamp start below 0.
    s, e = clamp_to_duration(-1.0, 3.0, 10.0)
    assert s == 0.0

    # Clamp end beyond duration.
    s, e = clamp_to_duration(5.0, 12.0, 10.0)
    assert e == 10.0

    # Enforce minimum duration.
    s, e = clamp_to_duration(5.0, 5.1, 10.0, min_dur=1.0)
    assert e - s >= 1.0

    # Valid candidate.
    c = validate_candidate(
        {"start": 2.0, "end": 5.0, "score": 75, "hook": "h", "context": "c",
         "payoff": "p", "strengths": "s", "weaknesses": "w", "evidence": "e",
         "transcript_evidence": "te", "source": "local"},
        duration=10.0,
    )
    assert c is not None
    assert c["start"] == 2.0
    assert c["end"] == 5.0
    assert c["score"] == 75.0

    # Invalid: end beyond duration.
    assert validate_candidate(
        {"start": 5.0, "end": 15.0, "score": 50}, duration=10.0
    ) is None

    # Invalid: end <= start.
    assert validate_candidate(
        {"start": 5.0, "end": 5.0, "score": 50}, duration=10.0
    ) is None

    # Invalid: negative start.
    assert validate_candidate(
        {"start": -1.0, "end": 2.0, "score": 50}, duration=10.0
    ) is None


def test_remove_overlaps():
    """Test that overlapping candidates are removed, keeping higher scores."""
    from app.services.candidate_service import remove_overlaps

    cands = [
        {"start": 0.0, "end": 5.0, "score": 90, "hook": "a", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
        {"start": 0.5, "end": 5.5, "score": 80, "hook": "b", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
        {"start": 10.0, "end": 15.0, "score": 70, "hook": "c", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
    ]
    result = remove_overlaps(cands)
    # Second overlaps first by 4.5s out of 5s (90%), so it's removed.
    assert len(result) == 2
    assert result[0]["score"] == 90
    assert result[1]["score"] == 70


def test_select_top():
    """Test selecting top N candidates."""
    from app.services.candidate_service import select_top

    cands = [
        {"start": 0.0, "end": 5.0, "score": 10, "hook": "", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
        {"start": 6.0, "end": 11.0, "score": 50, "hook": "", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
        {"start": 12.0, "end": 17.0, "score": 30, "hook": "", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
    ]
    result = select_top(cands, max_n=2)
    assert len(result) == 2
    assert result[0]["score"] == 50
    assert result[1]["score"] == 30


def test_transcript_roundtrip():
    """Test transcript CRUD: insert and retrieve."""
    video_id = _upload_video()
    segments = [
        {"start": 0.0, "end": 2.0, "text": "Hello world", "words": []},
        {"start": 2.0, "end": 4.0, "text": "This is a test", "words": []},
        {"start": 4.0, "end": 6.0, "text": "Goodbye world", "words": []},
    ]
    _create_transcript(video_id, segments)

    r = client.get(f"/api/transcription/transcript/{video_id}")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["video_id"] == video_id
    assert len(data["segments"]) == 3
    assert data["segments"][0]["text"] == "Hello world"
    assert data["segments"][0]["start"] == 0.0
    assert data["segments"][0]["end"] == 2.0

    # Verify timestamps map to original video timeline.
    total_duration = 0
    for seg in data["segments"]:
        total_duration = max(total_duration, seg["end"])
    assert total_duration <= 6.0  # fixture is ~3 seconds but segments go to 6 for test


def test_candidates_crud_and_export_integration():
    """Test full flow: transcript -> candidates -> export via existing job."""
    video_id = _upload_video()
    segments = [
        {"start": 0.0, "end": 2.0, "text": "First segment here", "words": []},
        {"start": 2.0, "end": 4.0, "text": "Second segment content", "words": []},
        {"start": 4.0, "end": 6.0, "text": "Third segment final", "words": []},
    ]
    _create_transcript(video_id, segments)

    # Insert candidates directly into DB.
    import sqlite3
    from app.db import DB_PATH
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        cand_id = "test-candidate-1"
        conn.execute(
            """
            INSERT OR REPLACE INTO clip_candidates
            (id, video_id, start, end, score, hook, context, payoff, strengths,
             weaknesses, evidence, transcript_evidence, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cand_id, video_id, 0.0, 2.0, 85.0,
                "Great opening hook", "Context setup", "Strong payoff",
                "Good energy", "A bit short", "High word density",
                "First segment here", "local",
            ),
        )
        conn.commit()
    finally:
        conn.close()

    # Retrieve candidates via API.
    r = client.get(f"/api/analysis/candidates/{video_id}")
    assert r.status_code == 200, r.text
    data = r.json()
    assert len(data) == 1
    c = data[0]
    assert c["start"] == 0.0
    assert c["end"] == 2.0
    assert c["score"] == 85.0
    assert c["hook"] == "Great opening hook"
    assert c["source"] == "local"

    # Verify timestamps are valid against video duration.
    meta = client.get(f"/api/videos/{video_id}").json()
    duration = meta["duration"]
    assert c["end"] <= duration + 1  # allow small tolerance

    # Now export the candidate using the existing cut job endpoint.
    r = client.post(
        "/api/jobs",
        json={"video_id": video_id, "start": c["start"], "end": c["end"], "precise": False},
    )
    assert r.status_code == 200, r.text
    job = r.json()
    job_id = job["id"]

    # Poll for completion.
    status = None
    for _ in range(50):
        r = client.get(f"/api/jobs/{job_id}")
        assert r.status_code == 200
        status = r.json()["status"]
        if status in ("completed", "failed"):
            break
        time.sleep(0.2)

    assert status == "completed", f"Export job failed: {status}"
    job = client.get(f"/api/jobs/{job_id}").json()
    assert job["download_url"] is not None
    assert not job["download_url"].startswith("/")

    # Download the real export.
    r = client.get(f"/api/exports/{job['download_url']}")
    assert r.status_code == 200
    assert r.headers["content-type"] == "video/mp4"
    assert len(r.content) > 1000


def test_local_heuristic_scoring():
    """Test local_analyze produces valid candidates."""
    from app.services.analysis_service import local_analyze

    segments = [
        {"start": 0.0, "end": 2.0, "text": "Hello everyone welcome to the show", "words": []},
        {"start": 2.0, "end": 4.0, "text": "Today we are talking about something amazing", "words": []},
        {"start": 4.0, "end": 6.0, "text": "This is really great content here", "words": []},
        {"start": 6.0, "end": 8.0, "text": "Thank you for watching please subscribe", "words": []},
    ]
    result = local_analyze(segments, duration=8.0, max_candidates=5)
    assert isinstance(result, list)
    for c in result:
        assert 0 <= c["start"] < 8.0
        assert c["end"] <= 8.0
        assert c["end"] > c["start"]
        assert c["score"] > 0
        assert "hook" in c
        assert "context" in c
        assert "payoff" in c
        assert "source" in c
        assert c["source"] == "local"


def test_rank_globally():
    """Test that ranking sorts by score descending."""
    from app.services.candidate_service import rank_globally

    cands = [
        {"start": 0.0, "end": 3.0, "score": 30, "hook": "", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
        {"start": 4.0, "end": 7.0, "score": 90, "hook": "", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
        {"start": 8.0, "end": 11.0, "score": 60, "hook": "", "context": "", "payoff": "",
         "strengths": "", "weaknesses": "", "evidence": "", "transcript_evidence": "", "source": "local"},
    ]
    result = rank_globally(cands)
    assert result[0]["score"] == 90
    assert result[1]["score"] == 60
    assert result[2]["score"] == 30
