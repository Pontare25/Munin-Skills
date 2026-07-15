---
name: frame-extractor
version: 4
description: Use when visual analysis of a video is needed — extracts screenshots as a timestamped storyboard grid and optionally transcribes audio via Groq Whisper. Can be invoked by a video-summarizer workflow after the user confirms frame analysis, or used standalone to analyze any video, screen recording, or Loom for on-screen content (code, UI, diagrams, graphs). Trigger phrases "extract frames", "analyze what's on screen", "storyboard this video", "I can't get a transcript", "frame analysis".
---

# Frame Extractor

Extracts video frames as a single storyboard image so Claude can see what appears on screen. Combines with transcript analysis or works standalone for visual-only inspection.

## Dependencies

Check before running:

```bash
which yt-dlp   # brew install yt-dlp
which ffmpeg   # brew install ffmpeg
```

Groq/Whisper (optional — only needed if no YouTube captions exist and transcript is wanted):
- Set `GROQ_API_KEY` environment variable
- `pip install groq`

## Step 1: Determine input and flags

The script accepts any YouTube URL, video ID, or any URL supported by yt-dlp (1,000+ sites). Local file paths also work.

Decide which flags to pass:

| Situation | Flags |
|-----------|-------|
| Caller already has the transcript (e.g. from a video-summarizer workflow) | `--no-transcript` |
| No transcript available, want Whisper fallback | *(no flags — script tries captions then Whisper)* |
| Only a specific time window matters | `--start HH:MM:SS --end HH:MM:SS` |

## Step 2: Run fetch_frames.py

Script lives at `scripts/fetch_frames.py` inside this skill's folder. Resolve the path relative to this SKILL.md file.

```bash
# Frames only — transcript already provided by caller
python "<skill-folder>/scripts/fetch_frames.py" "VIDEO_ID_OR_URL" --no-transcript

# Frames + transcript (Whisper fallback if no captions)
python "<skill-folder>/scripts/fetch_frames.py" "VIDEO_ID_OR_URL"

# Windowed — specific segment of a long video
python "<skill-folder>/scripts/fetch_frames.py" "VIDEO_ID_OR_URL" --no-transcript --start 00:10:00 --end 00:20:00
```

Output is JSON. Key fields:

| Field | Description |
|-------|-------------|
| `storyboard_path` | Absolute path to the storyboard .jpg — read this with the Read tool |
| `frame_count` | Number of frames in the grid |
| `frame_interval_seconds` | Seconds between each frame |
| `transcript_available` | Whether a transcript was obtained |
| `transcript_source` | `"youtube_captions"`, `"whisper_groq"`, or `"none"` |
| `transcript` | `[{text, start}]` entries — empty if `--no-transcript` or unavailable |
| `frames_dir` | Temp directory — **delete this after reading the storyboard** |

**Error handling:**

| Error code | Action |
|------------|--------|
| `MISSING_DEPENDENCY` | Tell the user which tool is missing and the install command. Stop. |
| `METADATA_FAILED` | Video may be private, geo-restricted, or URL is unsupported. Show message. |
| `DOWNLOAD_FAILED` | yt-dlp could not download. Show message. Try a different URL format. |
| `FRAME_EXTRACTION_FAILED` | FFmpeg error. Show the message field. |
| `STORYBOARD_FAILED` | Tiling failed. Show message. |
| `transcript_source: none` + Whisper wanted | GROQ_API_KEY is not set. Tell the user: "Set GROQ_API_KEY to enable Whisper transcription." |

## Step 3: Read the storyboard

Use the Read tool on `storyboard_path`. The storyboard is a grid of ~30–40 screenshots with timestamps overlaid in the corner of each frame.

```
Read(storyboard_path)
```

## Step 4: Return visual observations

Before describing the storyboard, prime your analysis: approach this as a precise visual observer with a strong eye for detail. Scan the grid row by row, frame by frame. For dense frames (code snippets, small UI text, data tables, terminal output), analyze each frame individually rather than forming a gestalt impression of the whole grid -- specificity matters more than speed.

Think step by step through what you actually see before writing each observation. Resist the temptation to infer or paraphrase -- especially for on-screen text, quote verbatim.

**Zooming in on dense frames:** If a frame contains code, small UI text, a data table, or terminal output that is too small to read accurately at storyboard scale, crop it for a closer look:

```bash
python "<skill-folder>/scripts/crop_storyboard.py" \
  STORYBOARD_PATH X1 Y1 X2 Y2 /tmp/frame_crop.jpg
```

Coordinates are normalized 0-1: `(0,0)` = top-left, `(1,1)` = bottom-right. Estimate the frame's position in the grid -- e.g. frame 3 of 8 columns, row 2 of 5 rows = `x1=0.25 x2=0.375 y1=0.2 y2=0.4`. Then `Read /tmp/frame_crop.jpg` and delete the temp file immediately after. Use this selectively -- only for frames where verbatim accuracy matters.

Describe what you see in structured form. Focus on content that adds context beyond what audio/transcript captures:

- **On-screen text, code, or commands** — quote verbatim if legible
- **Diagrams, architecture charts, flowcharts** — describe structure and key labels
- **UI states, demos, product walkthroughs** — note what's visible at key moments
- **Graphs or data visualisations** — describe axes, trends, highlighted values
- **Slide content or presentations** — note headings and key bullets

Format as a brief section that the caller can incorporate:

```
## Visual Observations

- [0:12] Title slide: "Requirement Gathering Techniques — Elicitation Methods"
- [0:48] Diagram: stakeholder interview funnel with 4 stages labelled: Identify, Prepare, Conduct, Analyse
- [2:30] Screen recording of a Jira board — sprint backlog view with "Requirements" epic highlighted
- [4:15] Slide: "Top 3 Recommended Techniques" — Interview, Observation, Prototyping
```

If called from a video-summarizer workflow, return these observations so the caller can weave them into Key Points, Summary, and Highlights.

## Step 5: Clean up

Always delete the temp directory immediately after reading the storyboard:

```bash
rm -rf FRAMES_DIR
```

Never leave temp video/frame files on disk.

## Rules

- **Never run automatically.** This skill is invoked by the caller (e.g. a video-summarizer workflow) only after the user has confirmed they want frame analysis. Do not self-invoke.
- **Always clean up** `frames_dir` with `rm -rf` after the storyboard is read.
- **Quote on-screen text verbatim** where legible — do not paraphrase code or commands.
- **If transcript is also returned** (transcript_source: whisper_groq), pass both the transcript entries and the visual observations back to the caller. The caller decides how to use them.
- **No em dashes** in any output.
