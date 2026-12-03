import os
import re
from urllib.parse import urlparse, parse_qs

from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound


def extract_video_id(url: str) -> str:
    print(f"[YT] Extracting video ID from URL: {url!r}", flush=True)
    url = url.strip()

    parsed = urlparse(url)
    if parsed.netloc not in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"):
        print(f"[YT] Invalid YouTube domain: {parsed.netloc!r}", flush=True)
        raise ValueError("Invalid link. Only YouTube links are allowed.")

    if parsed.netloc in ("youtu.be", "www.youtu.be"):
        video_id = parsed.path.lstrip("/").split("?")[0].split("&")[0]
        if video_id:
            print(f"[YT] Extracted video_id from short URL: {video_id}", flush=True)
            return video_id

    patterns = [
        r"[?&]v=([A-Za-z0-9_-]{11})",
        r"/embed/([A-Za-z0-9_-]{11})",
        r"/shorts/([A-Za-z0-9_-]{11})",
        r"/v/([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            print(f"[YT] Extracted video_id: {video_id}", flush=True)
            return video_id

    print(f"[YT] Failed to extract video ID from URL: {url!r}", flush=True)
    raise ValueError(
        f"Could not extract a YouTube video ID from the URL: {url!r}. "
        "Please use a standard YouTube link (e.g. https://www.youtube.com/watch?v=...)."
    )


def fetch_video_metadata(video_id: str) -> dict:
    print(f"[YT] Fetching metadata for video_id: {video_id}", flush=True)
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        print("[YT] YOUTUBE_API_KEY missing", flush=True)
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
    print(f"[YT] Metadata response items count: {len(items)}", flush=True)
    if not items:
        raise ValueError(
            f"No video found for ID '{video_id}'. "
            "The video may be private, deleted, or the ID is incorrect."
        )

    snippet = items[0]["snippet"]
    title = snippet.get("title", "")
    description = snippet.get("description", "")
    print(f"[YT] Metadata fetched: title={title!r}, desc_len={len(description)}", flush=True)
    return {
        "title": title,
        "description": description,
    }


def fetch_transcript(video_id: str) -> str | None:
    print(f"[YT] Fetching transcript for video_id: {video_id}", flush=True)
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        print(f"[YT] Transcript fetched: entries={len(transcript_list)}", flush=True)
        return " ".join(entry["text"] for entry in transcript_list)
    except (TranscriptsDisabled, NoTranscriptFound) as exc:
        print(f"[YT] Transcript disabled/not found for {video_id}: {exc}", flush=True)
        return None
    except Exception as exc:
        print(f"[YT] Transcript error for {video_id} ({type(exc).__name__}): {exc}", flush=True)
        return None


def build_video_content(url: str) -> dict:
    print(f"[YT] Building video content for URL: {url}", flush=True)
    video_id = extract_video_id(url)
    metadata = fetch_video_metadata(video_id)

    title = metadata["title"]
    description = metadata["description"]
    transcript = fetch_transcript(video_id)

    sections = [f"Title: {title}"]

    if description.strip():
        desc_preview = description.strip()[:1000]
        sections.append(f"Description:\n{desc_preview}")

    if transcript:
        transcript_preview = transcript[:12000]
        sections.append(f"Transcript:\n{transcript_preview}")

    content = "\n\n".join(sections)
    print(
        f"[YT] Built content: video_id={video_id}, has_transcript={transcript is not None}, "
        f"content_len={len(content)}",
        flush=True,
    )

    return {
        "video_id": video_id,
        "title": title,
        "content": content,
        "has_transcript": transcript is not None,
    }