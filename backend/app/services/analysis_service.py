"""AI candidate discovery: local heuristic scoring + optional OpenRouter hosted mode.

Local heuristic is always available and needs no API key. Hosted mode sends only
transcript text (not video/audio) to a user-configured OpenRouter-compatible
endpoint. Credentials live server-side in environment variables.
"""
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from ..core.config import (
    OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL,
    ANALYSIS_MODE, MAX_CANDIDATES, MIN_CLIP_DURATION, MAX_CLIP_DURATION,
    CHUNK_DURATION, CHUNK_OVERLAP,
)
from ..services import candidate_service


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hosted_available() -> bool:
    """Return True if hosted analysis is configured (API key present)."""
    return bool(OPENROUTER_API_KEY)


def analysis_config() -> dict:
    """Return safe, non-secret configuration for the frontend."""
    return {
        "mode": ANALYSIS_MODE,
        "hosted_available": hosted_available(),
        "model": OPENROUTER_MODEL or "(none configured)",
        "max_candidates": MAX_CANDIDATES,
        "min_clip_duration": MIN_CLIP_DURATION,
        "max_clip_duration": MAX_CLIP_DURATION,
    }


def _segment_text(segments: list[dict], start: float, end: float) -> str:
    """Concatenate transcript text within [start, end] seconds."""
    parts = []
    for seg in segments:
        s = seg["start"]
        e = seg["end"]
        if e <= start or s >= end:
            continue
        parts.append(seg["text"])
    return " ".join(p for p in parts if p).strip()


def _heuristic_score(segments: list[dict], start: float, end: float,
                     duration: float) -> float:
    """Score a candidate window using local heuristics (no API key).

    Factors: word density, question/exclamation punctuation, sentence completeness,
    avoidance of very short or very long windows, position in video.
    """
    text = _segment_text(segments, start, end)
    words = len(text.split())
    length = end - start

    if length < MIN_CLIP_DURATION or length > MAX_CLIP_DURATION:
        return 0.0

    # Word density (words per second) - sweet spot ~2-4 words/sec.
    density = words / length if length > 0 else 0
    density_score = min(density / 3.0, 1.0) * 30

    # Punctuation signals (questions, exclamations) suggest engagement.
    punct_score = min((text.count("?") + text.count("!")) * 5, 15)

    # Sentence completeness: starts/ends near sentence boundaries.
    boundary_score = 0.0
    trimmed = text.strip()
    if trimmed:
        if trimmed[0].isupper() or trimmed[0] in '"\'' :
            boundary_score += 5
        if trimmed[-1] in ".!?":
            boundary_score += 5

    # Length score: prefer 15-45s clips.
    if 15 <= length <= 45:
        length_score = 20
    elif 8 <= length < 15 or 45 < length <= 60:
        length_score = 10
    else:
        length_score = 2

    # Position: slight preference for content not at the very start/end.
    pos_score = 5 if 5 < start < duration - 5 else 2

    return density_score + punct_score + boundary_score + length_score + pos_score


def _window_from_segment(segments: list[dict], idx: int,
                         duration: float) -> tuple[float, float]:
    """Build a candidate window centered on segment idx with overlap."""
    seg = segments[idx]
    center = (seg["start"] + seg["end"]) / 2
    half = MIN_CLIP_DURATION / 2
    start = max(0.0, center - half)
    end = min(duration, center + half)
    # Expand to include neighboring segments for context.
    if idx > 0:
        start = min(start, segments[idx - 1]["start"])
    if idx < len(segments) - 1:
        end = max(end, segments[idx + 1]["end"])
    start = max(0.0, start)
    end = min(duration, end)
    if end - start < MIN_CLIP_DURATION:
        end = min(duration, start + MIN_CLIP_DURATION)
    if end - start > MAX_CLIP_DURATION:
        start = max(0.0, end - MAX_CLIP_DURATION)
    return start, end


def local_analyze(segments: list[dict], duration: float,
                  max_candidates: int = MAX_CANDIDATES) -> list[dict]:
    """Run local heuristic analysis. Returns ranked candidate dicts."""
    if not segments or duration <= 0:
        return []

    candidates = []
    seen_windows = []

    for i, seg in enumerate(segments):
        start, end = _window_from_segment(segments, i, duration)
        # Skip near-duplicate windows.
        if any(abs(s - start) < 2.0 and abs(e - end) < 2.0 for s, e in seen_windows):
            continue
        seen_windows.append((start, end))

        score = _heuristic_score(segments, start, end, duration)
        if score <= 0:
            continue

        text = _segment_text(segments, start, end)
        candidates.append({
            "start": round(start, 2),
            "end": round(end, 2),
            "score": round(score, 1),
            "hook": text[:80] + ("…" if len(text) > 80 else ""),
            "context": "Local heuristic: segment-based scoring.",
            "payoff": text[-80:] + ("…" if len(text) > 80 else ""),
            "strengths": "Uses local transcript only; no external API.",
            "weaknesses": "No semantic understanding; keyword-based scoring.",
            "evidence": f"Transcript words: {len(text.split())}",
            "transcript_evidence": text[:200],
            "source": "local",
        })

    # Global ranking: sort by score descending.
    candidates.sort(key=lambda c: c["score"], reverse=True)
    # De-duplicate overlapping candidates.
    final = candidate_service.remove_overlaps(candidates)
    return final[:max_candidates]


def hosted_analyze(segments: list[dict], duration: float,
                   max_candidates: int = MAX_CANDIDATES) -> list[dict] | None:
    """Send transcript to OpenRouter-compatible endpoint for semantic ranking.

    Returns None if not configured or on error.
    """
    if not hosted_available():
        return None

    if not OPENROUTER_MODEL:
        return None

    full_text = " ".join(s["text"] for s in segments if s["text"].strip())
    if not full_text:
        return None

    prompt = (
        "You are a video clip discovery assistant. Given the following timestamped "
        "transcript, identify up to " + str(max_candidates) + " distinct, compelling "
        "short-form clip candidates. Each candidate must make sense standalone "
        "(hook + context + payoff). Return ONLY valid JSON with key \"candidates\": "
        "a list of objects with keys: start (float seconds), end (float seconds), "
        "score (0-100), hook (string), context (string), payoff (string), "
        "strengths (string), weaknesses (string), evidence (string), "
        "transcript_evidence (string). Clamps timestamps to [0, " +
        str(duration) + "]. Do not include explanations outside the JSON.\n\n"
        "TRANSCRIPT:\n" + full_text
    )

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 2000,
        "response_format": {"type": "json_object"},
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OPENROUTER_BASE_URL.rstrip("/") + "/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Hosted analysis HTTP error {e.code}: {e.read().decode()[:200]}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Hosted analysis connection error: {e}")
    except Exception as e:
        raise RuntimeError(f"Hosted analysis failed: {e}")

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        raise RuntimeError("Hosted analysis returned invalid JSON")

    choices = parsed.get("choices", [])
    if not choices:
        raise RuntimeError("Hosted analysis returned no choices")

    content = choices[0].get("message", {}).get("content", "")
    if not content:
        raise RuntimeError("Hosted analysis returned empty content")

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        # Try to extract JSON from markdown code fences.
        m = re.search(r"```(?:json)?\n(.*?)\n```", content, re.DOTALL)
        if m:
            result = json.loads(m.group(1))
        else:
            raise RuntimeError("Hosted analysis returned unparseable content")

    raw_candidates = result.get("candidates", [])
    if not isinstance(raw_candidates, list):
        raise RuntimeError("Hosted analysis 'candidates' is not a list")

    validated = []
    for c in raw_candidates:
        try:
            start = float(c.get("start", 0))
            end = float(c.get("end", 0))
            score = float(c.get("score", 50))
        except (TypeError, ValueError):
            continue

        # Clamp and validate.
        start = max(0.0, min(start, duration))
        end = max(start + 0.5, min(end, duration))
        if end - start < MIN_CLIP_DURATION or end - start > MAX_CLIP_DURATION:
            continue

        validated.append({
            "start": round(start, 2),
            "end": round(end, 2),
            "score": round(min(max(score, 0), 100), 1),
            "hook": str(c.get("hook", ""))[:200],
            "context": str(c.get("context", ""))[:500],
            "payoff": str(c.get("payoff", ""))[:500],
            "strengths": str(c.get("strengths", ""))[:300],
            "weaknesses": str(c.get("weaknesses", ""))[:300],
            "evidence": str(c.get("evidence", ""))[:300],
            "transcript_evidence": str(c.get("transcript_evidence", ""))[:500],
            "source": "hosted",
        })

    if not validated:
        return None

    validated.sort(key=lambda c: c["score"], reverse=True)
    return candidate_service.remove_overlaps(validated)[:max_candidates]


def analyze_transcript(segments: list[dict], duration: float,
                       mode: str = ANALYSIS_MODE,
                       max_candidates: int = MAX_CANDIDATES) -> dict:
    """Run analysis with fallback: hosted if configured & requested, else local.

    Returns {candidates, mode_used, hosted_available, error}.
    """
    config = {
        "mode": mode,
        "hosted_available": hosted_available(),
    }

    if mode == "hosted" and hosted_available():
        try:
            candidates = hosted_analyze(segments, duration, max_candidates)
            if candidates is not None:
                return {
                    "candidates": candidates,
                    "mode_used": "hosted",
                    "hosted_available": True,
                    "error": None,
                }
            # Fall through to local if hosted returned None.
        except Exception as e:  # noqa: BLE001
            return {
                "candidates": [],
                "mode_used": "local",
                "hosted_available": True,
                "error": f"Hosted analysis unavailable ({e}); using local heuristic.",
            }

    candidates = local_analyze(segments, duration, max_candidates)
    return {
        "candidates": candidates,
        "mode_used": "local",
        "hosted_available": hosted_available(),
        "error": None,
    }
