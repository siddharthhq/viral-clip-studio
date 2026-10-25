"""Path safety: every file access is confined to DATA_DIR. No shell concatenation."""
from pathlib import Path
from fastapi import HTTPException

from .config import DATA_DIR

DATA_DIR_RESOLVED = DATA_DIR.resolve()


def safe_path(*parts) -> Path:
    """Resolve *parts strictly inside DATA_DIR. Reject traversal or absolute paths."""
    target = (DATA_DIR / Path(*parts)).resolve()
    if target != DATA_DIR_RESOLVED and DATA_DIR_RESOLVED not in target.parents:
        raise HTTPException(status_code=400, detail="unsafe path requested")
    return target


def validate_filename(filename: str) -> str:
    """Return a safe basename, rejecting empty, dot segments, or separators."""
    name = Path(filename).name
    if not name or name in (".", ".."):
        raise HTTPException(status_code=400, detail="invalid filename")
    if "/" in name or "\\" in name or "\0" in name:
        raise HTTPException(status_code=400, detail="invalid filename")
    return name
