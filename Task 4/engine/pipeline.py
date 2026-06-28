"""Orchestration — wire the transcription and analysis stages together."""

from __future__ import annotations

import os

from .analyze import analyze
from .models import ContentPackage, Transcript
from .transcribe import transcribe


def run_pipeline(
    media_path: str | os.PathLike,
    *,
    topic: str = "long-form",
    num_segments: int = 5,
    language: str | None = None,
    model: str | None = None,
) -> tuple[Transcript, ContentPackage]:
    """Full workflow: media file -> transcript -> creative content package."""
    transcript = transcribe(media_path, language=language)
    package = analyze(transcript, topic=topic, num_segments=num_segments, model=model)
    return transcript, package


def run_from_transcript(
    transcript: Transcript,
    *,
    topic: str = "long-form",
    num_segments: int = 5,
    model: str | None = None,
) -> ContentPackage:
    """Run only the creative stage on an existing transcript (no Whisper call)."""
    return analyze(transcript, topic=topic, num_segments=num_segments, model=model)
