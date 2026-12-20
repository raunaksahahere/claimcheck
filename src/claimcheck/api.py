"""FastAPI app: POST /api/check, GET /api/example, UI at /."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import __version__
from .api_example import EXAMPLE
from .pipeline import check

MAX_CHARS = 60_000
app = FastAPI(title="claimcheck", version=__version__)
_STATIC = Path(__file__).parent / "static"

class CheckRequest(BaseModel):
    source: str = Field(min_length=1, max_length=MAX_CHARS)
    summary: str = Field(min_length=1, max_length=MAX_CHARS)
    semantic: bool = False


@app.post("/api/check")
def api_check(req: CheckRequest) -> dict:
    return check(req.source, req.summary, semantic=req.semantic)


@app.get("/api/example")
def api_example() -> dict:
    return EXAMPLE


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (_STATIC / "index.html").read_text(encoding="utf-8")
