"""Multimodal Content Engine.

A workflow that turns a video/audio file into ready-to-publish short-form assets:

    media file  ->  Whisper transcript  ->  Claude analysis  ->  creative assets

Stages:
    1. transcribe.py  - OpenAI Whisper API turns audio/video into a timestamped transcript.
    2. analyze.py     - Claude (Opus 4.8) selects the most viral segments and writes
                        captions, headlines, summaries, B-roll descriptions, reel scripts
                        and thumbnail briefs.
    3. pipeline.py    - orchestrates the two stages into a single ContentPackage.
"""

from .models import ContentPackage, Segment, TranscriptSegment

__all__ = ["ContentPackage", "Segment", "TranscriptSegment", "__version__"]

__version__ = "1.0.0"
