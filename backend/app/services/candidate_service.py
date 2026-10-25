"""Candidate validation, de-duplication, overlap removal, and global ranking."""
from typing import Any


def clamp_to_duration(start: float, end: float, duration: float,
                      min_dur: float = 1.0) -> tuple[float, float]:
    """Clamp [start, end] to [0, duration]. Enforce minimum duration."""
    start = max(0.0, min(start, duration))
    end = max(start + min_dur, min(end, duration))
    if end > duration:
        start = max(0.0, duration - (end - start))
        end = duration
    if end - start < min_dur:
        end = min(duration, start + min_dur)
    return round(start, 2), round(end, 2)


def validate_candidate(cand: dict, duration: float,
                       min_dur: float = 1.0,
                       max_dur: float = 300.0) -> dict | None:
    """Validate and clamp a single candidate. Returns None if invalid."""
    try:
        start = float(cand.get("start", 0))
        end = float(cand.get("end", 0))
        score = float(cand.get("score", 0))
    except (TypeError, ValueError):
        return None

    if not (0 <= start < duration):
        return None
    if end <= start:
        return None
    if end - start < min_dur or end - start > max_dur:
        return None
    if end > duration:
        return None

    start, end = clamp_to_duration(start, end, duration, min_dur)
    if end - start < min_dur:
        return None

    return {
        "start": start,
        "end": end,
        "score": round(min(max(score, 0.0), 100.0), 1),
        "hook": str(cand.get("hook", ""))[:200],
        "context": str(cand.get("context", ""))[:500],
        "payoff": str(cand.get("payoff", ""))[:500],
        "strengths": str(cand.get("strengths", ""))[:300],
        "weaknesses": str(cand.get("weaknesses", ""))[:300],
        "evidence": str(cand.get("evidence", ""))[:300],
        "transcript_evidence": str(cand.get("transcript_evidence", ""))[:500],
        "source": str(cand.get("source", "local")),
    }


def _overlap(a: dict, b: dict) -> float:
    """Return overlap duration between two candidates."""
    s = max(a["start"], b["start"])
    e = min(a["end"], b["end"])
    return max(0.0, e - s)


def remove_overlaps(candidates: list[dict],
                    max_overlap: float = 5.0) -> list[dict]:
    """Remove candidates that overlap excessively with higher-scored ones.

    Sorts by score descending; skips any candidate that overlaps > max_overlap
    seconds with an already-selected candidate.
    """
    sorted_cands = sorted(candidates, key=lambda c: c["score"], reverse=True)
    selected: list[dict] = []
    for cand in sorted_cands:
        keep = True
        for sel in selected:
            ov = _overlap(cand, sel)
            min_len = min(cand["end"] - cand["start"], sel["end"] - sel["start"])
            if min_len > 0 and ov / min_len > 0.4:
                keep = False
                break
            if ov > max_overlap:
                keep = False
                break
        if keep:
            selected.append(cand)
    return selected


def rank_globally(candidates: list[dict]) -> list[dict]:
    """Sort candidates by score descending (stable)."""
    return sorted(candidates, key=lambda c: c["score"], reverse=True)


def select_top(candidates: list[dict], max_n: int = 8) -> list[dict]:
    """Select up to max_n distinct, non-overlapping candidates."""
    return rank_globally(remove_overlaps(candidates))[:max_n]
