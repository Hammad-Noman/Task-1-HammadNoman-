"""Render a :class:`ContentPackage` into a human-friendly Markdown report."""

from __future__ import annotations

from .models import ContentPackage


def to_markdown(package: ContentPackage) -> str:
    lines: list[str] = [f"# Viral Content Package — {package.topic}", ""]
    lines.append(f"_{len(package.segments)} segments, ranked by viral score._\n")

    for seg in package.segments:
        lines.append(f"## Segment {seg.segment_number} — {seg.timestamp_range}  ·  Score {seg.viral_score}/10")
        lines.append(f"**Trigger:** {seg.emotional_trigger}  ·  _{seg.viral_justification}_\n")
        lines.append(f"> {seg.verbatim_hook}\n")

        lines.append("**Headlines**")
        lines.append(f"- Punchy: {seg.headlines.punchy}")
        lines.append(f"- Curiosity: {seg.headlines.curiosity}")
        lines.append(f"- Bold: {seg.headlines.bold}\n")

        lines.append("**Caption**\n")
        lines.append(seg.caption + "\n")

        lines.append("**Summary**\n")
        lines.append(seg.summary + "\n")

        lines.append("**AI-suggested B-roll**")
        for i, shot in enumerate(seg.broll, 1):
            lines.append(f"{i}. {shot}")
        lines.append("")

        lines.append("**Reel script**")
        for line in seg.reel_script:
            lines.append(f"- `[{line.time}]` **{line.label}:** {line.text}")
        lines.append("")

        tb = seg.thumbnail_brief
        lines.append("**Thumbnail brief**")
        lines.append(f"- Text overlay: {tb.text_overlay}")
        lines.append(f"- Subject: {tb.subject}")
        lines.append(f"- Mood: {tb.mood}")
        lines.append(f"- Background: {tb.background}")
        lines.append(f"- Visual style: {tb.visual_style}")
        lines.append(f"- Image prompt: {tb.image_prompt}\n")
        lines.append("---\n")

    return "\n".join(lines)
