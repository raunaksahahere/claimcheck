"""FastAPI app: POST /api/check, GET /api/example, UI at /."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import __version__
from .pipeline import check

MAX_CHARS = 60_000
app = FastAPI(title="claimcheck", version=__version__)
_STATIC = Path(__file__).parent / "static"

EXAMPLE = {
    "source": """Patient: 77-year-old woman
Allergies: codeine (nausea)
Hospital Course: Admitted after sudden left-sided weakness. CT of the head showed no hemorrhage. MRI confirmed an acute right MCA infarct. Telemetry revealed atrial fibrillation. BP 168/94 on arrival. Apixaban 5 mg BID was started on hospital day 4. Atorvastatin was increased from 20 mg to 80 mg daily. Aspirin was discontinued when apixaban was started. NIH stroke scale 6 on admission and 2 at discharge. Hospital stay was 7 days.
Discharge Medications:
- apixaban 5 mg BID
- atorvastatin 80 mg daily
Follow-up: neurology in 4 weeks""",
    "summary": "77-year-old woman admitted with an acute right MCA stroke. CT of the head showed no hemorrhage. She was found to have atrial fibrillation and started on apixaban 5 mg twice daily. Atorvastatin was increased to 40 mg daily. Aspirin was continued. NIH stroke scale improved from 6 to 2. BP on arrival was 168/94. She was hospitalized for 10 days. Follow-up with neurology in 4 weeks.",
}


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
