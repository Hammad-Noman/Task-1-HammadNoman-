"""Data models for the multimodal content engine.

The Pydantic models below validate Claude's output after generation. The
hand-written JSON Schema (`ANALYSIS_SCHEMA`) is what we hand to Claude via
`output_config.format` — kept within the structured-outputs supported subset
(every object has `additionalProperties: false` and a `required` list; no
min/maxLength or array length constraints, which structured outputs reject).
"""

from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field

EMOTIONAL_TRIGGERS = [
    "surprise",
    "validation",
    "curiosity",
    "aspiration",
    "humor",
    "shock",
]


# --------------------------------------------------------------------------- #
# Transcript (Whisper output)
# --------------------------------------------------------------------------- #
class TranscriptSegment(BaseModel):
    start: float = Field(description="Segment start time in seconds")
    end: float = Field(description="Segment end time in seconds")
    text: str


class Transcript(BaseModel):
    language: str | None = None
    duration: float | None = None
    full_text: str
    segments: List[TranscriptSegment]


# --------------------------------------------------------------------------- #
# Claude analysis output
# --------------------------------------------------------------------------- #
class Headlines(BaseModel):
    punchy: str
    curiosity: str
    bold: str


class ReelScriptLine(BaseModel):
    time: str = Field(description="Timecode within the reel, e.g. 00:05")
    label: str = Field(description="HOOK / POINT 1 / CTA, etc.")
    text: str


class ThumbnailBrief(BaseModel):
    text_overlay: str = Field(description="Max 5 words")
    subject: str
    mood: str
    background: str
    visual_style: str
    image_prompt: str = Field(description="Ready-to-use Midjourney/DALL-E prompt")


class Segment(BaseModel):
    segment_number: int
    timestamp_range: str = Field(description="e.g. 02:14 - 03:47")
    start_seconds: float
    end_seconds: float
    verbatim_hook: str = Field(description="Opening 1-2 sentences, word-for-word from transcript")
    viral_score: int = Field(ge=1, le=10)
    viral_justification: str
    emotional_trigger: Literal[
        "surprise", "validation", "curiosity", "aspiration", "humor", "shock"
    ]
    headlines: Headlines
    caption: str = Field(description="Platform-native caption, ~150-200 words")
    summary: str = Field(description="Factual 2-3 sentence summary")
    broll: List[str] = Field(description="3 Runway-ready B-roll shot descriptions")
    reel_script: List[ReelScriptLine]
    thumbnail_brief: ThumbnailBrief


class ContentPackage(BaseModel):
    topic: str
    segments: List[Segment]


# --------------------------------------------------------------------------- #
# JSON Schema handed to Claude (structured outputs)
# --------------------------------------------------------------------------- #
def _obj(properties: dict) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties.keys()),
        "additionalProperties": False,
    }


ANALYSIS_SCHEMA: dict = _obj(
    {
        "topic": {"type": "string"},
        "segments": {
            "type": "array",
            "items": _obj(
                {
                    "segment_number": {"type": "integer"},
                    "timestamp_range": {"type": "string"},
                    "start_seconds": {"type": "number"},
                    "end_seconds": {"type": "number"},
                    "verbatim_hook": {"type": "string"},
                    "viral_score": {"type": "integer"},
                    "viral_justification": {"type": "string"},
                    "emotional_trigger": {"type": "string", "enum": EMOTIONAL_TRIGGERS},
                    "headlines": _obj(
                        {
                            "punchy": {"type": "string"},
                            "curiosity": {"type": "string"},
                            "bold": {"type": "string"},
                        }
                    ),
                    "caption": {"type": "string"},
                    "summary": {"type": "string"},
                    "broll": {"type": "array", "items": {"type": "string"}},
                    "reel_script": {
                        "type": "array",
                        "items": _obj(
                            {
                                "time": {"type": "string"},
                                "label": {"type": "string"},
                                "text": {"type": "string"},
                            }
                        ),
                    },
                    "thumbnail_brief": _obj(
                        {
                            "text_overlay": {"type": "string"},
                            "subject": {"type": "string"},
                            "mood": {"type": "string"},
                            "background": {"type": "string"},
                            "visual_style": {"type": "string"},
                            "image_prompt": {"type": "string"},
                        }
                    ),
                }
            ),
        },
    }
)
