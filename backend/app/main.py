"""FastAPI application entrypoint."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, videos, jobs, exports, uploads, transcription, analysis
from app.db import init_db
from app.core.config import CORS_ORIGINS

app = FastAPI(title="Viral Clip Studio", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(videos.router)
app.include_router(jobs.router)
app.include_router(exports.router)
app.include_router(uploads.router)
app.include_router(transcription.router)
app.include_router(analysis.router)


@app.on_event("startup")
def startup():
    init_db()
