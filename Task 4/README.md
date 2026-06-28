# Multimodal Content Engine

Turn a video/audio file into publish-ready short-form assets:

```
media file  →  Whisper transcript  →  Claude analysis  →  captions + B-roll briefs
```

Whisper (OpenAI) transcribes, **Claude Opus 4.8** picks the most "viral" segments and writes captions, headlines, summaries, AI-suggested B-roll descriptions, reel scripts, and thumbnail briefs.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add ANTHROPIC_API_KEY + OPENAI_API_KEY
```

`ffmpeg` recommended (compresses video/large audio under Whisper's 25 MB limit).

## Run

```bash
# CLI — full pipeline from a media file
python -m engine.cli video.mp4 --topic "personal branding" --out output

# Web UI — drag-and-drop upload at http://127.0.0.1:8000
uvicorn engine.web:app --reload
```

Use `--transcript samples/sample_transcript.json` to run the Claude stage on an existing transcript (no OpenAI cost).
