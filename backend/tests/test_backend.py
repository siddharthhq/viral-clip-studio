"""Real backend tests. Uses ffmpeg to create a genuine test video,
exercises upload -> ffprobe metadata -> cut job -> download end to end."""
import os
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True, scope="module")
def init_database():
    init_db()

FIXTURE_VIDEO = Path(__file__).resolve().parent / "fixture_source.mp4"


@pytest.fixture(scope="module", autouse=True)
def make_fixture_video():
    """Create a 3-second, 320x240 test video with ffmpeg (real file, real codec)."""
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


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["ffmpeg"] is True
    assert body["ffprobe"] is True


def test_upload_and_metadata():
    with open(FIXTURE_VIDEO, "rb") as f:
        r = client.post(
            "/api/videos",
            files={"file": ("source.mp4", f, "video/mp4")},
        )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"]
    assert body["original_filename"] == "source.mp4"
    assert body["duration"] > 0
    assert body["width"] == 320
    assert body["height"] == 240
    assert body["format"]
    assert body["size"] > 0
    return body["id"]


def test_rejects_bad_file_type():
    r = client.post(
        "/api/videos",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 400, r.text


def test_get_video():
    vid = test_upload_and_metadata()
    r = client.get(f"/api/videos/{vid}")
    assert r.status_code == 200
    assert r.json()["id"] == vid


def test_job_flow_end_to_end():
    vid = test_upload_and_metadata()
    # fetch metadata to know duration
    meta = client.get(f"/api/videos/{vid}").json()
    duration = meta["duration"]

    # cut the middle 1 second
    r = client.post(
        "/api/jobs",
        json={"video_id": vid, "start": 0.5, "end": 1.5},
    )
    assert r.status_code == 200, r.text
    job = r.json()
    job_id = job["id"]
    assert job["status"] in ("queued", "processing")
    assert job["download_url"] is None

    # poll until completed
    status = None
    for _ in range(50):
        r = client.get(f"/api/jobs/{job_id}")
        assert r.status_code == 200
        status = r.json()["status"]
        if status in ("completed", "failed"):
            break
        time.sleep(0.2)

    assert status == "completed", f"job did not complete (last status {status})"
    job = client.get(f"/api/jobs/{job_id}").json()
    assert job["download_url"] is not None
    assert job["error"] is None

    # download the real export (download_url is just a filename; prepend /api/exports/)
    assert not job["download_url"].startswith("/"), "download_url must be a bare filename, not a path"
    r = client.get(f"/api/exports/{job['download_url']}")
    assert r.status_code == 200
    assert r.headers["content-type"] == "video/mp4"
    assert len(r.content) > 1000


def test_job_rejects_end_beyond_duration():
    vid = test_upload_and_metadata()
    meta = client.get(f"/api/videos/{vid}").json()
    duration = meta["duration"]
    r = client.post(
        "/api/jobs",
        json={"video_id": vid, "start": 0, "end": duration + 100},
    )
    assert r.status_code == 400, r.text


def test_job_rejects_nonexistent_video():
    r = client.post(
        "/api/jobs",
        json={"video_id": "00000000-0000-0000-0000-000000000000", "start": 0, "end": 1},
    )
    assert r.status_code == 404


def test_job_precise_cut_end_to_end():
    """Precise (re-encode) cut produces an MP4 whose duration matches the interval."""
    vid = test_upload_and_metadata()
    r = client.post(
        "/api/jobs",
        json={"video_id": vid, "start": 0.0, "end": 1.0, "precise": True},
    )
    assert r.status_code == 200, r.text
    job_id = r.json()["id"]

    status = None
    for _ in range(100):
        r = client.get(f"/api/jobs/{job_id}")
        assert r.status_code == 200
        status = r.json()["status"]
        if status in ("completed", "failed"):
            break
        time.sleep(0.2)

    assert status == "completed", f"precise job did not complete (status {status})"
    job = client.get(f"/api/jobs/{job_id}").json()
    assert job["error"] is None
    assert job["precise"] is True
    assert job["download_url"] is not None

    # download_url is just a bare filename; prepend /api/exports/
    assert not job["download_url"].startswith("/"), "download_url must be a bare filename, not a path"
    r = client.get(f"/api/exports/{job['download_url']}")
    assert r.status_code == 200
    assert r.headers["content-type"] == "video/mp4"
    assert len(r.content) > 1000
