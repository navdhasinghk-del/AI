"""
youtube_service.py
Handles all YouTube data fetching:
  - Video ID extraction from various URL formats
  - Metadata (title, description) via YouTube Data API v3
  - Transcript via youtube-transcript-api (optional, falls back gracefully)
"""

import os
import re
from urllib.parse import urlparse, parse_qs

from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound


def extract_video_id(url: str) -> str:
    """
    Extract the YouTube video ID from any common URL format.

    Supported formats:
      https://www.youtube.com/watch?v=VIDEO_ID
      https://youtu.be/VIDEO_ID
      https://www.youtube.com/embed/VIDEO_ID
      https://www.youtube.com/shorts/VIDEO_ID

    Raises:
        ValueError: if no video ID can be found in the URL.
    """
    url = url.strip()

    # Only allow valid YouTube domains
    parsed = urlparse(url)
    if parsed.netloc not in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"):
        raise ValueError("Invalid link. Only YouTube links are allowed.")

    # youtu.be short links
    if parsed.netloc in ("youtu.be", "www.youtu.be"):
        video_id = parsed.path.lstrip("/").split("?")[0].split("&")[0]
        if video_id:
            return video_id

    # Standard watch, embed, shorts
    patterns = [
        r"[?&]v=([A-Za-z0-9_-]{11})",
        r"/embed/([A-Za-z0-9_-]{11})",
        r"/shorts/([A-Za-z0-9_-]{11})",
        r"/v/([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    raise ValueError(
        f"Could not extract a YouTube video ID from the URL: {url!r}. "
        "Please use a standard YouTube link (e.g. https://www.youtube.com/watch?v=...)."
    )


def fetch_video_metadata(video_id: str) -> dict:
    """
    Fetch title and description for a video using the YouTube Data API v3.

    Returns:
        { "title": str, "description": str }

    Raises:
        ValueError: if the video is not found or the API key is missing.
        Exception:  on API errors.
    """
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise ValueError(
            "YOUTUBE_API_KEY is not set. Add it to backend/.env."
        )

    youtube = build("youtube", "v3", developerKey=api_key)
    response = (
        youtube.videos()
        .list(part="snippet", id=video_id)
        .execute()
    )

    items = response.get("items", [])
    if not items:
        raise ValueError(
            f"No video found for ID '{video_id}'. "
            "The video may be private, deleted, or the ID is incorrect."
        )

    snippet = items[0]["snippet"]
    return {
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
    }


def fetch_transcript(video_id: str) -> str | None:
    """
    Attempt to fetch the auto-generated or manual transcript for a video.

    Returns the transcript as a single string, or None if unavailable.
    Never raises — failures are swallowed so callers can fall back cleanly.
    """
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        return " ".join(entry["text"] for entry in transcript_list)
    except (TranscriptsDisabled, NoTranscriptFound):
        return None
    except Exception:
        # Network errors, unexpected API changes, etc.
        return None


def build_video_content(url: str) -> dict:
    """
    Full pipeline: URL → video ID → metadata + transcript → content string.

    Returns:
        {
            "video_id": str,
            "title": str,
            "content": str,          # assembled text sent to Gemini
            "has_transcript": bool,
        }

    Raises:
        ValueError: for invalid URLs or missing/private videos.
    """
    video_id = extract_video_id(url)
    metadata = fetch_video_metadata(video_id)

    title = metadata["title"]
    description = metadata["description"]
    transcript = fetch_transcript(video_id)

    sections = [f"Title: {title}"]

    if description.strip():
        # Truncate very long descriptions to 1000 chars to keep prompts reasonable
        desc_preview = description.strip()[:1000]
        sections.append(f"Description:\n{desc_preview}")

    if transcript:
        # Truncate transcript to ~12 000 chars (~3 000 tokens) to stay within limits
        transcript_preview = transcript[:12000]
        sections.append(f"Transcript:\n{transcript_preview}")

    content = "\n\n".join(sections)

    return {
        "video_id": video_id,
        "title": title,
        "content": content,
        "has_transcript": transcript is not None,
    }