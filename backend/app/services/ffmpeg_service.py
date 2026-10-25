"""Thin wrapper around ffprobe/ffmpeg using safe argument arrays (shell=False)."""
import json
import subprocess
from pathlib import Path
from ..core.config import EXPORTS_DIR, FFMPEG_BIN, FFPROBE_BIN


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    """Run a command as an argument array. Never shell=True."""
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path: Path) -> dict:
    cmd = [
        FFPROBE_BIN, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ]
    res = run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {res.stderr.strip()}")
    return json.loads(res.stdout)


def extract_meta(path: Path) -> dict:
    info = probe(path)
    fmt = info.get("format", {})
    streams = info.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    duration = float(fmt.get("duration") or 0)
    return {
        "duration": duration,
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "format": fmt.get("format_name"),
        "size": path.stat().st_size,
    }


def cut_video(video_id: str, input_path: Path, start: float, end: float,
              precise: bool = False) -> Path:
    """Cut [start, end] from input_path into data/exports/<video_id>.mp4.

    All args are passed as a list, never interpolated into a shell string.

    Modes:
      - precise=False (fast, stream copy): copies codec without re-encoding.
        Cut points snap to the nearest keyframe, so the start may be slightly
        earlier than requested and duration may exceed end - start.
      - precise=True (re-encode): decodes and re-encodes from start to end,
        so the output matches the requested interval exactly. Slower but
        frame-accurate.
    """
    output_path = EXPORTS_DIR / f"{video_id}.mp4"

    if precise:
        cmd = [
            FFMPEG_BIN, "-y",
            "-i", str(input_path),
            "-ss", str(start),
            "-to", str(end),
            "-c:v", "libx264",
            "-c:a", "aac",
            "-movflags", "+faststart",
            str(output_path),
        ]
    else:
        cmd = [
            FFMPEG_BIN, "-y",
            "-ss", str(start),
            "-to", str(end),
            "-i", str(input_path),
            "-c", "copy",
            "-avoid_negative_ts", "1",
            str(output_path),
        ]

    res = run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {res.stderr.strip()}")
    return output_path
