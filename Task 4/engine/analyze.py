"""Stage 2 — The creative brain (Claude Opus 4.8).

Given a timestamped transcript, Claude selects the most viral segments and
produces a full content package per segment: headlines, a platform-native
caption, a summary, AI-suggested B-roll descriptions, a reel script, and a
thumbnail brief. Output is constrained to a JSON schema via structured outputs
and validated with Pydantic.
"""

from __future__ import annotations

import json
import os

from .models import ANALYSIS_SCHEMA, ContentPackage, Transcript

DEFAULT_MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """\
You are an expert social media strategist and short-form video editor with deep \
knowledge of what makes content go viral on Instagram Reels, TikTok, and YouTube Shorts.

You understand:
- Hook psychology: the first 3 seconds must create an open loop or promise a reward.
- Pacing: viral clips are 30-90 seconds, dense with value, no filler.
- Emotional triggers: surprise, validation, curiosity, aspiration, humor, shock.
- Platform-native language: casual, direct, punchy - never corporate.

You receive a timestamped transcript of a long-form video and extract the most \
viral segments, producing a complete content package for each.

NON-NEGOTIABLE RULES:
1. Never fabricate content. Every verbatim_hook must appear word-for-word in the transcript.
2. Segments must be 30-90 seconds long; derive start/end from the transcript timestamps.
3. Each segment must open with a genuine hook in its first sentence.
4. Captions must feel native to the platform - not like a press release.
5. Headlines must create curiosity or make a bold claim. No clickbait the video cannot deliver.
6. B-roll descriptions must be cinematic, specific, and achievable by a text-to-video model.
   Each follows: "[Shot type], [subject], [action], [lighting/mood], [visual style]".
"""

USER_TEMPLATE = """\
Here is the full timestamped transcript of a {topic} video. Each line is \
"[start -> end] text" with times in mm:ss.

<transcript>
{transcript}
</transcript>

Select exactly {n} segments with the highest viral potential. For EACH segment, produce:

- timestamp_range: the clip's range, e.g. "02:14 - 03:47".
- start_seconds / end_seconds: numeric clip bounds taken from the transcript.
- verbatim_hook: the opening 1-2 sentences, copied word-for-word from the transcript.
- viral_score (1-10) and a one-sentence viral_justification.
- emotional_trigger: one of surprise / validation / curiosity / aspiration / humor / shock.
- headlines: three options - "punchy", "curiosity", "bold". Each under 10 words, each
  containing a number, bold claim, or pattern interrupt; usable as a thumbnail title.
- caption: a platform-native Instagram/TikTok caption, ~150-200 words, structured as
  hook line, 2-4 value bullets on their own lines, one call to action, then 5 hashtags.
- summary: a factual, jargon-free 2-3 sentence description of what the segment teaches.
- broll: three Runway-ready shot descriptions following the format in the rules.
- reel_script: a ready-to-read script as ordered lines, each with a time (e.g. "00:05"),
  a label (HOOK / POINT 1 / POINT 2 / POINT 3 / CTA), and the spoken text. Use only
  content from the segment.
- thumbnail_brief: text_overlay (<=5 words from a headline), subject, mood, background,
  visual_style, and a ready-to-use image_prompt for Midjourney/DALL-E.

Order the segments by descending viral_score. Set "topic" to a short label for the video.
"""


def _format_transcript(transcript: Transcript) -> str:
    def ts(seconds: float) -> str:
        m, s = divmod(int(round(seconds)), 60)
        return f"{m:02d}:{s:02d}"

    if not transcript.segments:
        return transcript.full_text
    return "\n".join(
        f"[{ts(seg.start)} -> {ts(seg.end)}] {seg.text}" for seg in transcript.segments
    )


def analyze(
    transcript: Transcript,
    *,
    topic: str = "long-form",
    num_segments: int = 5,
    model: str | None = None,
) -> ContentPackage:
    """Run Claude over the transcript and return a validated :class:`ContentPackage`."""
    import anthropic  # imported lazily so the package loads without the dep

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    model = model or os.environ.get("CLAUDE_MODEL", DEFAULT_MODEL)

    user_prompt = USER_TEMPLATE.format(
        topic=topic, n=num_segments, transcript=_format_transcript(transcript)
    )

    # Stream to stay well under HTTP timeouts on long, structured output.
    with client.messages.stream(
        model=model,
        max_tokens=32000,
        thinking={"type": "adaptive"},
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": ANALYSIS_SCHEMA}},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        raise RuntimeError("Claude declined to generate this content (safety refusal).")

    raw = next((b.text for b in message.content if b.type == "text"), None)
    if not raw:
        raise RuntimeError("Claude returned no JSON content to parse.")

    return ContentPackage.model_validate(json.loads(raw))
