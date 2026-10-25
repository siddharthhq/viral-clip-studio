"""Pydantic schemas for API request/response bodies."""
from pydantic import BaseModel
from typing import Optional


class VideoMeta(BaseModel):
    id: str
    original_filename: str
    stored_path: str
    preview_url: Optional[str] = None
    duration: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None
    size: Optional[int] = None
    created_at: str
