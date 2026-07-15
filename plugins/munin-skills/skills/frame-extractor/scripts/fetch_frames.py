#!/usr/bin/env python3
"""
Fetch video frames as a storyboard image, with optional Whisper transcription.

Dependencies (all free):
    yt-dlp  — brew install yt-dlp
    ffmpeg  — brew install ffmpeg  (already installed)
    groq    — pip install groq     (optional, for Whisper fallback only)

Usage:
    python fetch_frames.py <youtube_url_or_video_id> [--no-transcript] [--start HH:MM:SS] [--end HH:MM:SS]

Flags:
    --no-transcript   Skip transcript fetching entirely (frames only; use when caller already has transcript)
    --start HH:MM:SS  Only extract frames from this time onward
    --end HH:MM:SS    Only extract frames up to this time

Output (JSON to stdout):
    {
      "video_id": str,
      "title": str,
      "channel": str,
      "url": str,
      "duration_seconds": int,
      "storyboard_path": str,          # absolute path to storyboard .jpg — caller must delete frames_dir when done
      "frame_count": int,
      "frame_interval_seconds": int,
      "transcript": [{text, start}],   # empty if --no-transcript or unavailable
      "transcript_available": bool,
      "transcript_source": "youtube_captions" | "whisper_groq" | "none",
      "frames_dir": str                # temp dir — delete after Claude has read the storyboard
    }

Error output:
    {"error": "ERROR_CODE", "message": str}
    Exit code 1 on error.
"""

import sys
import os
import json
import re
import glob
import subprocess
import tempfile
import shutil
import argparse


# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------

def require(tool, install_hint):
    if shutil.which(tool) is None:
        print(json.dumps({"error": "MISSING_DEPENDENCY",
                          "message": f"{tool} not installed. Run: {install_hint}"}))
        sys.exit(1)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def extract_video_id(s):
    patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/live/)([A-Za-z0-9_-]{11})',
        r'^([A-Za-z0-9_-]{11})$',
    ]
    for p in patterns:
        m = re.search(p, s)
        if m:
            return m.group(1)
    return None


def time_to_seconds(t):
    parts = t.split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return int(t)


# ---------------------------------------------------------------------------
# yt-dlp: metadata + download
# ---------------------------------------------------------------------------

def fetch_yt_metadata(url):
    """Get title, channel, duration without downloading the video."""
    r = subprocess.run(
        ["yt-dlp", "--print", "%(title)s\n%(channel)s\n%(duration)s", "--no-download", url],
        capture_output=True, text=True, timeout=30
    )
    if r.returncode != 0:
        raise RuntimeError(f"yt-dlp metadata failed: {r.stderr.strip()[-300:]}")
    lines = r.stdout.strip().split("\n")
    title = lines[0] if len(lines) > 0 else "Unknown Title"
    channel = lines[1] if len(lines) > 1 else "Unknown Channel"
    duration = int(lines[2]) if len(lines) > 2 and lines[2].strip().isdigit() else 0
    return title, channel, duration


def download_video(url, work_dir):
    """Download best mp4 to work_dir. Returns path to downloaded file."""
    tpl = os.path.join(work_dir, "video.%(ext)s")
    r = subprocess.run(
        ["yt-dlp",
         "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
         "--merge-output-format", "mp4",
         "-o", tpl,
         "--no-playlist", url],
        capture_output=True, text=True, timeout=600
    )
    if r.returncode != 0:
        raise RuntimeError(f"yt-dlp download failed: {r.stderr.strip()[-500:]}")
    for f in os.listdir(work_dir):
        if f.startswith("video."):
            return os.path.join(work_dir, f)
    raise RuntimeError("Downloaded video file not found after yt-dlp run")


# ---------------------------------------------------------------------------
# Transcript: YouTube captions
# ---------------------------------------------------------------------------

def fetch_youtube_captions(video_id):
    """Try YouTube captions. Returns (entries, duration, source) or ([], 0, None) on failure."""
    try:
        from youtube_transcript_api import (
            YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled
        )
        api = YouTubeTranscriptApi()
        try:
            raw = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
        except NoTranscriptFound:
            tl = api.list(video_id)
            t = tl.find_transcript(["en", "en-US", "en-GB", "en-AU"])
            raw = t.fetch()
        snippets = list(raw)
        if not snippets:
            return [], 0, None
        entries = [{"text": s.text, "start": int(s.start)} for s in snippets]
        duration = int(snippets[-1].start + getattr(snippets[-1], "duration", 0))
        return entries, duration, "youtube_captions"
    except Exception:
        return [], 0, None


# ---------------------------------------------------------------------------
# Transcript: Whisper via Groq
# ---------------------------------------------------------------------------

def extract_audio(video_path, audio_path):
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-q:a", "0", "-map", "a", audio_path],
        capture_output=True, text=True, timeout=180
    )
    if r.returncode != 0:
        raise RuntimeError(f"Audio extraction failed: {r.stderr.strip()[-300:]}")


def transcribe_with_groq(audio_path):
    """Transcribe audio with Groq Whisper. Returns (entries, source) or ([], 'none')."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return [], "none"
    try:
        import groq as groq_lib
        client = groq_lib.Groq(api_key=api_key)
        with open(audio_path, "rb") as f:
            resp = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=f,
                response_format="verbose_json",
                timestamp_granularities=["segment"]
            )
        entries = [
            {"text": seg.text.strip(), "start": int(seg.start)}
            for seg in resp.segments
            if seg.text.strip()
        ]
        return entries, "whisper_groq"
    except Exception as e:
        return [], "none"


# ---------------------------------------------------------------------------
# Frames: extract + storyboard
# ---------------------------------------------------------------------------

def extract_frames(video_path, frames_dir, duration_seconds, start_time=None, end_time=None, forced_interval=None):
    """
    Extract frames at calculated intervals with timestamp overlay.
    Returns (frame_count, interval_seconds).
    """
    if forced_interval is not None:
        interval = max(5, forced_interval)
    else:
        MAX_FRAMES = 40
        window = duration_seconds
        if start_time and end_time:
            window = time_to_seconds(end_time) - time_to_seconds(start_time)
        interval = max(5, window // MAX_FRAMES)

    # FFmpeg command — seek flags before -i for fast seeking
    cmd = ["ffmpeg", "-y"]
    if start_time:
        cmd += ["-ss", start_time]
    cmd += ["-i", video_path]
    if end_time:
        cmd += ["-to", end_time]

    vf = (
        f"fps=1/{interval},"
        "scale=320:180,"
        "drawtext=fontsize=10:fontcolor=white:box=1:boxcolor=black@0.6:"
        "text='%{pts\\:hms}':x=4:y=h-14"
    )
    cmd += [
        "-vf", vf,
        "-q:v", "3",
        os.path.join(frames_dir, "frame_%04d.jpg")
    ]

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"Frame extraction failed: {r.stderr.strip()[-500:]}")

    frames = sorted(glob.glob(os.path.join(frames_dir, "frame_*.jpg")))
    return len(frames), interval


def create_storyboard(frames_dir, storyboard_path):
    """Tile all extracted frames into one storyboard image. Returns frame_count."""
    frames = sorted(glob.glob(os.path.join(frames_dir, "frame_*.jpg")))
    frame_count = len(frames)
    if frame_count == 0:
        raise RuntimeError("No frames extracted — check video path and FFmpeg")

    cols = 5
    rows = (frame_count + cols - 1) // cols

    r = subprocess.run(
        ["ffmpeg", "-y",
         "-i", os.path.join(frames_dir, "frame_%04d.jpg"),
         "-vf", f"tile={cols}x{rows}:margin=2:padding=2",
         "-frames:v", "1",
         "-q:v", "3",
         storyboard_path],
        capture_output=True, text=True, timeout=60
    )
    if r.returncode != 0:
        raise RuntimeError(f"Storyboard tiling failed: {r.stderr.strip()[-300:]}")
    return frame_count


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Fetch video frames and optional transcript")
    parser.add_argument("url", help="YouTube URL or video ID")
    parser.add_argument("--no-transcript", action="store_true",
                        help="Skip transcript (use when caller already has it)")
    parser.add_argument("--start", default=None, metavar="HH:MM:SS",
                        help="Start time for frame window")
    parser.add_argument("--end", default=None, metavar="HH:MM:SS",
                        help="End time for frame window")
    parser.add_argument("--interval", type=int, default=None, metavar="SECONDS",
                        help="Force a fixed frame interval in seconds (overrides auto-calculation)")
    args = parser.parse_args()

    require("yt-dlp", "brew install yt-dlp")
    require("ffmpeg", "brew install ffmpeg")

    video_id = extract_video_id(args.url)
    if not video_id:
        print(json.dumps({"error": "INVALID_INPUT",
                          "message": f"Cannot extract video ID from: {args.url}"}))
        sys.exit(1)

    url = f"https://www.youtube.com/watch?v={video_id}"
    work_dir = tempfile.mkdtemp(prefix=f"yt_frames_{video_id}_")
    frames_dir = os.path.join(work_dir, "frames")
    os.makedirs(frames_dir)

    try:
        # Metadata
        try:
            title, channel, duration = fetch_yt_metadata(url)
        except Exception as e:
            print(json.dumps({"error": "METADATA_FAILED", "message": str(e)}))
            sys.exit(1)

        # Transcript
        transcript, transcript_available, transcript_source = [], False, "none"
        if not args.no_transcript:
            entries, cap_dur, source = fetch_youtube_captions(video_id)
            if source and entries:
                transcript, transcript_available, transcript_source = entries, True, source
                if cap_dur and not duration:
                    duration = cap_dur

        # Download video
        try:
            video_path = download_video(url, work_dir)
        except Exception as e:
            print(json.dumps({"error": "DOWNLOAD_FAILED", "message": str(e)}))
            sys.exit(1)

        # Whisper fallback — only if no captions and GROQ_API_KEY set
        if not transcript_available and not args.no_transcript:
            if os.environ.get("GROQ_API_KEY"):
                audio_path = os.path.join(work_dir, "audio.mp3")
                try:
                    extract_audio(video_path, audio_path)
                    whisper_entries, whisper_source = transcribe_with_groq(audio_path)
                    if whisper_entries:
                        transcript = whisper_entries
                        transcript_available = True
                        transcript_source = whisper_source
                except Exception:
                    pass  # Whisper failed — continue with frames only

        # Extract frames
        try:
            frame_count, interval = extract_frames(
                video_path, frames_dir, duration, args.start, args.end,
                forced_interval=args.interval
            )
        except Exception as e:
            print(json.dumps({"error": "FRAME_EXTRACTION_FAILED", "message": str(e)}))
            sys.exit(1)

        # Storyboard
        storyboard_path = os.path.join(work_dir, "storyboard.jpg")
        try:
            frame_count = create_storyboard(frames_dir, storyboard_path)
        except Exception as e:
            print(json.dumps({"error": "STORYBOARD_FAILED", "message": str(e)}))
            sys.exit(1)

        # Remove the large video file — storyboard and transcript are what we need
        try:
            os.remove(video_path)
        except Exception:
            pass

        print(json.dumps({
            "video_id": video_id,
            "title": title,
            "channel": channel,
            "url": url,
            "duration_seconds": duration,
            "storyboard_path": storyboard_path,
            "frame_count": frame_count,
            "frame_interval_seconds": interval,
            "transcript": transcript,
            "transcript_available": transcript_available,
            "transcript_source": transcript_source,
            "frames_dir": work_dir,
        }))

    except Exception as e:
        shutil.rmtree(work_dir, ignore_errors=True)
        print(json.dumps({"error": "UNKNOWN", "message": str(e)}))
        sys.exit(1)


if __name__ == "__main__":
    main()
