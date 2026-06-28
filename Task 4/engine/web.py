"""Minimal FastAPI web service + UI for the multimodal content engine.

Run:
    uvicorn engine.web:app --reload
Then open http://127.0.0.1:8000
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from .pipeline import run_from_transcript, run_pipeline
from .transcribe import transcript_from_dict

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Multimodal Content Engine")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/process")
async def process(
    file: UploadFile,
    topic: str = Form("long-form"),
    segments: int = Form(5),
    language: str = Form(""),
) -> JSONResponse:
    """Accept an upload (media file or Whisper JSON) and return the content package."""
    suffix = Path(file.filename or "upload").suffix.lower()
    tmp_dir = Path(tempfile.mkdtemp(prefix="mce_web_"))
    tmp_path = tmp_dir / (file.filename or "upload")
    try:
        with open(tmp_path, "wb") as out:
            shutil.copyfileobj(file.file, out)

        if suffix == ".json":
            data = json.loads(tmp_path.read_text(encoding="utf-8"))
            transcript = transcript_from_dict(data)
            package = await run_in_threadpool(
                run_from_transcript, transcript, topic=topic, num_segments=segments
            )
            transcript_info = {"segments": len(transcript.segments), "source": "uploaded"}
        else:
            transcript, package = await run_in_threadpool(
                run_pipeline,
                tmp_path,
                topic=topic,
                num_segments=segments,
                language=language or None,
            )
            transcript_info = {
                "segments": len(transcript.segments),
                "duration": transcript.duration,
                "language": transcript.language,
            }

        return JSONResponse(
            {"transcript": transcript_info, "package": package.model_dump()}
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        file.file.close()
        shutil.rmtree(tmp_dir, ignore_errors=True)


# Serve any additional static assets (the UI is a single index.html for now).
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
