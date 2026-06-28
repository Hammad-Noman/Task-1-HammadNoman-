"""Stage 1 — Transcription via the OpenAI Whisper API.

Claude cannot ingest raw audio, so we use Whisper to produce a timestamped
transcript first. Large or video files are compressed to a small mono MP3 with
ffmpeg to stay under Whisper's 25 MB upload limit.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .models import Transcript, TranscriptSegment

# Whisper's hard upload cap is 25 MB; leave headroom.
MAX_DIRECT_UPLOAD_BYTES = 24 * 1024 * 1024
AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".flac", ".ogg", ".oga", ".mpga", ".webm"}


def _ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _extract_audio(src: Path) -> Path:
    """Down-mix to a compact mono 16 kHz MP3 that comfortably fits the upload cap."""
    if not _ffmpeg_available():
        raise RuntimeError(
            f"'{src.name}' needs audio extraction/compression (it is a video or exceeds "
            f"{MAX_DIRECT_UPLOAD_BYTES // (1024 * 1024)} MB), but ffmpeg was not found on PATH. "
            "Install ffmpeg, or provide a smaller audio file."
        )
    tmp = Path(tempfile.mkdtemp(prefix="mce_")) / "audio.mp3"
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vn", "-ac", "1", "-ar", "16000", "-b:a", "64k",
        str(tmp),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed to extract audio:\n{proc.stderr[-2000:]}")
    return tmp


def _prepare_upload(path: Path) -> tuple[Path, Path | None]:
    """Return (file_to_upload, temp_to_cleanup). Extracts audio when needed."""
    is_small_audio = (
        path.suffix.lower() in AUDIO_EXTENSIONS
        and path.stat().st_size <= MAX_DIRECT_UPLOAD_BYTES
    )
    if is_small_audio:
        return path, None
    extracted = _extract_audio(path)
    return extracted, extracted


def transcribe(media_path: str | os.PathLike, *, language: str | None = None) -> Transcript:
    """Transcribe an audio/video file into a timestamped :class:`Transcript`."""
    from openai import OpenAI  # imported lazily so the package loads without the dep

    path = Path(media_path)
    if not path.is_file():
        raise FileNotFoundError(f"Media file not found: {path}")

    model = os.environ.get("WHISPER_MODEL", "whisper-1")
    client = OpenAI()  # reads OPENAI_API_KEY from the environment

    upload_path, cleanup = _prepare_upload(path)
    try:
        with open(upload_path, "rb") as fh:
            result = client.audio.transcriptions.create(
                model=model,
                file=fh,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
                language=language,  # None lets Whisper auto-detect
            )
    finally:
        if cleanup is not None:
            shutil.rmtree(cleanup.parent, ignore_errors=True)

    segments = [
        TranscriptSegment(start=float(s.start), end=float(s.end), text=s.text.strip())
        for s in (getattr(result, "segments", None) or [])
    ]
    return Transcript(
        language=getattr(result, "language", None),
        duration=getattr(result, "duration", None),
        full_text=result.text.strip(),
        segments=segments,
    )


def transcript_from_dict(data: dict) -> Transcript:
    """Build a Transcript from an existing Whisper/whisper.cpp JSON payload.

    Lets you re-run the creative stage without paying for transcription again,
    or bring a transcript produced by local Whisper (`--output_format json`).
    """
    segments = [
        TranscriptSegment(
            start=float(s["start"]), end=float(s["end"]), text=str(s["text"]).strip()
        )
        for s in data.get("segments", [])
    ]
    full_text = data.get("text") or " ".join(s.text for s in segments)
    return Transcript(
        language=data.get("language"),
        duration=data.get("duration"),
        full_text=full_text.strip(),
        segments=segments,
    )
