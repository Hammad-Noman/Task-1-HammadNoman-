# Task 4 — Multimodal Content Engine: Prompt Guide

## Which tool does what (and which are required)

| Tool | Role in workflow | Free? | Required? |
|---|---|---|---|
| **Whisper** | Converts your video/audio to a timestamped transcript | Yes (local) or cheap API | YES — nothing works without text |
| **GPT-4o** | Scores segments for virality, writes captions, headlines, summaries, B-roll descriptions | API (~$0.01/1K tokens) | YES — the creative brain of the workflow |
| **Runway** | Generates B-roll video clips from your descriptions, overlays captions | Paid ($12+/mo) | OPTIONAL — text outputs alone are deliverable |

Runway is only needed if you want to *render* the B-roll descriptions into actual video clips. For this task, the text outputs (captions, headlines, summaries, B-roll descriptions) are the core deliverable and can be produced with just Whisper + GPT-4o.

---

## STAGE 1 — Whisper: Transcription Prompt

### Option A — OpenAI API (Python, cheapest)

```python
import openai

client = openai.OpenAI(api_key="YOUR_API_KEY")

with open("your_video.mp4", "rb") as f:
    transcript = client.audio.transcriptions.create(
        model="whisper-1",
        file=f,
        response_format="verbose_json",   # gives timestamps per segment
        timestamp_granularities=["segment"]
    )

# Print each segment with start/end time
for seg in transcript.segments:
    print(f"[{seg.start:.1f}s → {seg.end:.1f}s] {seg.text}")
```

### Option B — Whisper locally (free, no API key)

```bash
pip install openai-whisper
whisper your_video.mp4 --model medium --output_format json --language en
```

This produces a `.json` file with every sentence and its `start` / `end` timestamps.

### What good Whisper output looks like

```json
{
  "segments": [
    { "start": 0.0,   "end": 8.4,  "text": "Most people think building a brand takes years..." },
    { "start": 8.4,   "end": 21.2, "text": "But I grew from zero to 100,000 followers in 90 days using one framework..." },
    { "start": 21.2,  "end": 39.0, "text": "The secret is not posting more. It is posting smarter..." }
  ]
}
```

Copy this entire JSON output — you'll paste it into the GPT-4o prompt below.

---

## STAGE 2 — GPT-4o: Viral Segment Extraction & Content Generation

This is the most important prompt in the workflow. Paste your full Whisper transcript into `[PASTE_TRANSCRIPT_HERE]`.

### Master system prompt (paste into GPT-4o system role)

```
You are an expert social media strategist and short-form video editor with deep knowledge 
of what makes content go viral on Instagram Reels, TikTok, and YouTube Shorts.

You understand:
- Hook psychology: the first 3 seconds must create an open loop or promise a reward
- Pacing: viral clips are 30–60 seconds, dense with value, no filler
- Emotional triggers: surprise, validation, curiosity, aspiration, humor
- Platform-native language: casual, direct, punchy — never corporate

You will receive a timestamped transcript of a long-form video. Your job is to 
extract exactly 5 viral segments and produce a complete content package for each.

RULES:
1. Never fabricate content. Every quote must exist word-for-word in the transcript.
2. Segments must be 30–90 seconds long (check timestamps).
3. Each segment must have a clear hook in the first sentence.
4. Captions must feel native to the platform — not like a press release.
5. Headlines must create curiosity or make a bold claim. No clickbait that 
   the video cannot deliver.
6. B-roll descriptions must be cinematic, specific, and achievable by Runway Gen-4.
```

### User prompt (paste after the transcript)

```
Here is the full timestamped transcript of a [TOPIC] YouTube video:

[PASTE_TRANSCRIPT_HERE]

Your task has 4 parts:

---

PART 1 — VIRAL SEGMENT SELECTION
Identify exactly 5 segments that have the highest viral potential.
For each segment, output:
- Segment number (1–5)
- Timestamp range (e.g. 02:14 – 03:47)
- Exact verbatim quote that opens the segment (first 1–2 sentences)
- Viral score (1–10) with a one-sentence justification
- Which emotional trigger it uses: [surprise / validation / curiosity / aspiration / humor / shock]

---

PART 2 — CONTENT PACKAGE (produce this for all 5 segments)
For each segment produce:

A) HEADLINE OPTIONS (3 variants per segment)
Write 3 headline options for each segment. Each headline must:
- Be under 10 words
- Contain a number, bold claim, or pattern interrupt
- Work as a YouTube thumbnail title AND a Reel cover text
Format: Label them Punchy, Curiosity, and Bold.

B) SOCIAL MEDIA CAPTION (one per segment, 150–200 words)
Write a platform-native caption for Instagram/TikTok. Structure:
- Line 1: Hook (open loop or bold claim — makes them tap "more")
- Lines 2–4: Core value bullets (use line breaks, not paragraphs)
- Line 5: Call to action (save, share, or follow — pick one)
- Line 6: 5 hashtags (mix of niche and broad, no spaces)

C) AUTO-SUMMARY (one per segment, 2–3 sentences)
A factual, jargon-free summary of what this segment teaches. 
Used as the Reel description on YouTube.

D) B-ROLL DESCRIPTIONS (3 shots per segment for Runway)
Describe 3 B-roll shots that would visually illustrate this segment.
Each description must follow this Runway-ready format:
"[Shot type], [subject], [action], [lighting/mood], [visual style]"
Example: "Close-up, hands typing on a glowing laptop keyboard, 
fast cut rhythm, warm amber desk lamp, cinematic shallow depth of field"

---

PART 3 — COMPLETE REEL SCRIPT (for all 5 reels)
Write a ready-to-read script for each Reel using ONLY content from the segment.
Format:
[00:00] HOOK: [opening line — verbatim from transcript or tightened version]
[00:05] POINT 1: [key idea in one sentence]
[00:20] POINT 2: [key idea in one sentence]  
[00:35] POINT 3: [key idea in one sentence]
[00:50] CTA: [call to action — follow/save/comment]

---

PART 4 — THUMBNAIL BRIEF
For each Reel, write a brief for a thumbnail designer or AI image generator:
- Text overlay (max 5 words, from the headline options above)
- Subject: what or who is shown
- Expression/mood: if a face is shown
- Background color or scene
- Visual style: bold, minimal, cinematic, etc.
Format this as a Midjourney/DALL-E prompt.

---
Output all 4 parts for all 5 segments in order. Do not summarize or compress. 
Give the full output for every segment.
```

---

## STAGE 2B — GPT-4o (vision): If you have a video file, not just audio

If you can upload a video frame or screenshot directly to GPT-4o, use this addition to the prompt:

```
I am also providing a screenshot from [TIMESTAMP] of the video. 
Use this to:
1. Describe the visual context of this segment (what is visible on screen)
2. Suggest whether this segment benefits from talking-head B-roll (keep the creator 
   on screen) or cutaway B-roll (replace with illustrative footage)
3. Adjust the B-roll descriptions in Part 2D accordingly
```

---

## STAGE 3 — Runway: B-Roll Generation Prompts

Once GPT-4o gives you the B-roll descriptions from Part 2D, paste each one into Runway Gen-4 using this enhanced template:

### Runway prompt template

```
[PASTE GPT-4o B-ROLL DESCRIPTION HERE]

Camera motion: [dolly in / slow zoom / static / handheld drift / overhead pan]
Duration: 4 seconds
Aspect ratio: 9:16 (vertical for Reels)
Color grade: [cinematic warm / cool blue tone / high contrast / soft natural]
Speed: [real-time / 20% slow motion]
No text overlays. No logos. No watermarks. Photorealistic.
```

### Example (filled in from a hypothetical GPT-4o output)

```
Close-up shot, hands confidently typing on a mechanical keyboard at a clean 
modern desk, rhythmic fast-cut pacing, warm amber light from a desk lamp on 
the left side, cinematic shallow depth of field with soft bokeh background.

Camera motion: slow zoom in
Duration: 4 seconds
Aspect ratio: 9:16
Color grade: cinematic warm
Speed: real-time
No text overlays. No logos. No watermarks. Photorealistic.
```

### Runway negative prompt (add this to every generation)

```
No watermarks, no text, no subtitles, no logos, no blurry faces, 
no distorted hands, no cartoons, no animation, no stock photo feel, 
no green screen artifacts
```

---

## Caption overlay prompt (for Runway's text feature or CapCut)

Once your B-roll clips are generated, use this prompt in Runway's text overlay or paste into CapCut's auto-caption:

```
Add captions in this style:
- Font: Bold sans-serif, white text with black 2px stroke
- Position: Lower third (bottom 30% of frame)
- Animation: Word-by-word pop (each word appears on beat)
- Capitalization: ALL CAPS for emphasis words, mixed case otherwise
- Max 6 words per line
- Timing: Sync exactly to the GPT-4o Reel script timestamps
```

---

## Complete workflow summary (copy-paste order of operations)

1. Run Whisper on your video → get timestamped JSON transcript
2. Paste transcript into GPT-4o with the Master System Prompt + User Prompt → get your 5-segment content package
3. Take the 15 B-roll descriptions (3 per Reel × 5 Reels) → paste into Runway with the template above → generate B-roll clips
4. Combine original video segments + Runway B-roll + GPT-4o captions in CapCut or DaVinci Resolve
5. Export 5 × vertical (9:16) Reels at 1080×1920, 30fps

Total estimated time per video once prompts are set up: 20–35 minutes.
Total estimated cost (API only): ~$0.50–$2.00 per full video depending on length.
