"""Local transcription via whisper.cpp (whisper-cli), invoked with safe arg arrays."""
import json
import os
import subprocess
from pathlib import Path
from ..core.config import (
    WHISPER_BIN, WHISPER_MODEL, WHISPER_MODEL_PATH, WHISPER_LANGUAGE,
    WHISPER_THREADS, TRANSCRIPTS_DIR, MODELS_DIR,
)


def whisper_available() -> bool:
    """Return True if whisper-cli is on PATH or resolvable."""
    return subprocess.run(
        ["which", WHISPER_BIN], capture_output=True, text=True
    ).returncode == 0 or Path(WHISPER_BIN).exists()


def model_path() -> str | None:
    """Resolve the whisper model file path. Returns None if not configured/found."""
    if WHISPER_MODEL_PATH and Path(WHISPER_MODEL_PATH).exists():
        return WHISPER_MODEL_PATH
    # Homebrew installs a tiny test model; check common locations.
    candidates = [
        Path(MODELS_DIR) / f"ggml-{WHISPER_MODEL}.bin",
        Path(MODELS_DIR) / f"ggml-{WHISPER_MODEL}.en.bin",
        Path.home() / ".cache" / "whisper" / f"ggml-{WHISPER_MODEL}.bin",
        Path.home() / ".cache" / "whisper" / f"ggml-{WHISPER_MODEL}.en.bin",
    ]
    # Homebrew whisper.cpp share dir.
    try:
        import whispercpp  # type: ignore
    except Exception:
        whispercpp = None
    if whispercpp:
        candidates.append(Path(whispercpp.__file__).parent / "models" / f"ggml-{WHISPER_MODEL}.bin")
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def model_size_mb() -> float:
    """Approximate model size in MB for display."""
    p = model_path()
    if p and Path(p).exists():
        return Path(p).stat().st_size / (1024 * 1024)
    # Fallback estimates.
    estimates = {"tiny": 39, "base": 143, "small": 489, "medium": 1538, "large": 3038}
    return estimates.get(WHISPER_MODEL, 39)


def extract_audio(video_path: Path, output_wav: Path) -> None:
    """Extract 16 kHz mono WAV from video using ffmpeg (safe arg array)."""
    cmd = [
        os.getenv("VCS_FFMPEG_BIN", "ffmpeg"), "-y",
        "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000",
        str(output_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg audio extraction failed: {res.stderr.strip()}")


def transcribe(audio_path: Path, language: str = "auto",
               threads: int = 4) -> dict:
    """Run whisper-cli on an audio file. Returns parsed JSON with segments.

    All arguments are passed as a list (shell=False). Never interpolates
    user input into a shell string.
    """
    mp = model_path()
    if not mp:
        raise RuntimeError(
            f"Whisper model '{WHISPER_MODEL}' not found. "
            f"Set VCS_WHISPER_MODEL_PATH or place a ggml model in {MODELS_DIR}."
        )

    lang_arg = language if language and language != "auto" else "auto"

    cmd = [
        WHISPER_BIN,
        "-m", mp,
        "-l", lang_arg,
        "-t", str(threads),
        "-oj",          # output JSON
        "-of", str(audio_path.with_suffix("")),
        str(audio_path),
    ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"whisper-cli failed: {res.stderr.strip()}")

    # whisper-cli writes JSON to <output_file>.json when -oj is used.
    json_path = Path(str(audio_path.with_suffix("")) + ".json")
    if not json_path.exists():
        # Fallback: parse stdout if file wasn't written.
        try:
            return json.loads(res.stdout)
        except json.JSONDecodeError:
            raise RuntimeError(f"whisper-cli produced no parseable output: {res.stdout[:500]}")

    with open(json_path, "r") as fh:
        data = json.load(fh)

    # Clean up the intermediate JSON sidecar next to the wav (we keep our own copy).
    try:
        json_path.unlink()
    except OSError:
        pass

    return data


def extract_segments(data: dict) -> list[dict]:
    """Normalize whisper-cli JSON output into a list of timestamped segments.

    Each segment: {start, end, text, words}
    Times are in seconds, relative to the start of the audio file.
    """
    segments = []
    for seg in data.get("transcription", []):
        segments.append({
            "start": float(seg.get("start", 0)),
            "end": float(seg.get("end", 0)),
            "text": seg.get("text", "").strip(),
            "words": seg.get("words", []),
        })
    return segments
