"""Command-line interface for the multimodal content engine.

Examples:
    python -m engine.cli video.mp4 --topic "personal branding" --out ./out
    python -m engine.cli --transcript whisper.json --topic marketing
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # dotenv is optional
    pass

from .models import ContentPackage
from .pipeline import run_from_transcript, run_pipeline
from .render import to_markdown
from .transcribe import transcript_from_dict


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="engine.cli",
        description="Turn a video/audio file into viral short-form content assets.",
    )
    p.add_argument("media", nargs="?", help="Path to the video/audio file to process")
    p.add_argument(
        "--transcript",
        help="Path to an existing Whisper JSON transcript (skips transcription)",
    )
    p.add_argument("--topic", default="long-form", help="Short topic label for the video")
    p.add_argument("--segments", type=int, default=5, help="Number of segments to extract")
    p.add_argument("--language", help="Transcription language hint, e.g. 'en'")
    p.add_argument("--model", help="Claude model id (default: claude-opus-4-8)")
    p.add_argument("--out", default="output", help="Output directory")
    return p


def _write_outputs(package: ContentPackage, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "content_package.json").write_text(
        json.dumps(package.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / "content_package.md").write_text(to_markdown(package), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if not args.media and not args.transcript:
        print("error: provide a media file or --transcript", file=sys.stderr)
        return 2

    try:
        if args.transcript:
            data = json.loads(Path(args.transcript).read_text(encoding="utf-8"))
            transcript = transcript_from_dict(data)
            print(f"Loaded transcript: {len(transcript.segments)} segments", file=sys.stderr)
            package = run_from_transcript(
                transcript, topic=args.topic, num_segments=args.segments, model=args.model
            )
        else:
            print(f"Transcribing {args.media} ...", file=sys.stderr)
            transcript, package = run_pipeline(
                args.media,
                topic=args.topic,
                num_segments=args.segments,
                language=args.language,
                model=args.model,
            )
            print(f"Transcript: {len(transcript.segments)} segments", file=sys.stderr)
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / "transcript.json").write_text(
                json.dumps(transcript.model_dump(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

        print(f"Analyzing with Claude -> {len(package.segments)} segments", file=sys.stderr)
        _write_outputs(package, Path(args.out))
    except Exception as exc:  # surface a clean message, not a traceback
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(to_markdown(package))
    print(f"\nSaved JSON + Markdown to {Path(args.out).resolve()}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
