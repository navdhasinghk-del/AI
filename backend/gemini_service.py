"""
gemini_service.py
All Google Gemini API calls are isolated here so the evaluation logic
can be customised or swapped without touching the rest of the backend.

Uses: google-genai SDK  (google.genai)
Model: gemini-3.5-flash-lite
"""

import json
import os

from google import genai
from google.genai import types
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Pydantic model for structured evaluation responses
# ---------------------------------------------------------------------------

class EvaluationResult(BaseModel):
    transcription: str = Field(description="Exact words the student said")
    score: int = Field(ge=0, le=10, description="Score out of 10")
    weaknesses: str = Field(description="Specific gaps or errors in the answer")
    improvements: str = Field(description="Concrete suggestions to improve")
    ideal_answer: str = Field(description="The correct comprehensive answer")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_client() -> genai.Client:
    """Create and return a configured Gemini client."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set. Add it to backend/.env.")
    return genai.Client(api_key=api_key)


def _parse_json_response(text: str) -> dict:
    """
    Extract and parse a JSON object from a Gemini text response.
    Handles markdown code fences that the model sometimes adds.
    """
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]

    return json.loads(text)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_questions(video_content: str) -> dict:
    """
    Send video content to Gemini and receive a summary + 3 viva questions.

    Args:
        video_content: assembled text (title + description + transcript).

    Returns:
        { "summary": str, "questions": list[str] }  — always 3 questions.

    Raises:
        ValueError:   if Gemini returns unparseable JSON after one retry.
        Exception:    on API or network failures.
    """
    client = _get_client()

    prompt = f"""You are an expert examiner preparing an oral viva session.
Below is content from a YouTube video.

---
{video_content}
---

Your tasks:
1. Write a concise 4-5 line summary of the main topics covered in the video.
2. Generate exactly 3 conceptual oral viva questions strictly based on the topics \
covered in this video. Questions must test deep understanding, not trivial recall.

Respond ONLY with valid JSON in this exact format (no extra text, no markdown):
{{
  "summary": "4-5 line summary here...",
  "questions": [
    "First question here?",
    "Second question here?",
    "Third question here?"
  ]
}}"""

    for attempt in range(2):
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        raw_text = response.text

        try:
            data = _parse_json_response(raw_text)
            # Validate structure
            if "summary" not in data or "questions" not in data:
                raise ValueError("Missing 'summary' or 'questions' keys")
            if len(data["questions"]) != 3:
                raise ValueError(
                    f"Expected 3 questions, got {len(data['questions'])}"
                )
            return {
                "summary": str(data["summary"]),
                "questions": [str(q) for q in data["questions"]],
            }
        except (json.JSONDecodeError, ValueError, KeyError) as exc:
            if attempt == 1:
                raise ValueError(
                    f"Gemini returned unexpected output after 2 attempts. "
                    f"Last error: {exc}. Raw response: {raw_text[:500]}"
                ) from exc
            # else retry once more


def evaluate_answer(
    audio_bytes: bytes,
    mime_type: str,
    question: str,
) -> EvaluationResult:
    """
    Send audio recording + question to Gemini for transcription and evaluation.

    Args:
        audio_bytes: raw audio file bytes (webm/opus or fallback format).
        mime_type:   MIME type reported by the browser (e.g. 'audio/webm').
        question:    the viva question the student was answering.

    Returns:
        EvaluationResult with all five evaluation fields populated.

    Raises:
        ValueError:  if Gemini returns unparseable JSON.
        Exception:   on API or network failures.
    """
    client = _get_client()

    prompt = f"""You are an oral examiner evaluating a student's spoken answer.

The student was asked this question:
"{question}"

The audio recording of their answer is attached. Listen carefully and evaluate it.

Respond ONLY with valid JSON in this exact format (no extra text, no markdown):
{{
  "transcription": "exact words the student said",
  "score": <integer between 0 and 10>,
  "weaknesses": "specific gaps, errors, or missing points in the answer",
  "improvements": "concrete, actionable suggestions to improve the answer",
  "ideal_answer": "the correct and comprehensive answer to this question based on the video topic"
}}

Scoring guide:
  9-10: Complete, accurate, well-articulated answer covering all key points.
  7-8:  Good answer with minor omissions.
  5-6:  Partial answer; key concepts present but incomplete.
  3-4:  Some relevant points but significant gaps or misconceptions.
  0-2:  Off-topic, incoherent, or no meaningful content."""

    # Normalise mime type — Gemini accepts audio/webm, audio/mp4, audio/ogg, etc.
    # If the browser sends 'audio/webm;codecs=opus', strip the codecs parameter.
    clean_mime = mime_type.split(";")[0].strip() if mime_type else "audio/webm"

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type=clean_mime),
            prompt,
        ],
    )
    raw_text = response.text

    try:
        data = _parse_json_response(raw_text)
        return EvaluationResult(
            transcription=str(data.get("transcription", "")),
            score=int(data.get("score", 0)),
            weaknesses=str(data.get("weaknesses", "")),
            improvements=str(data.get("improvements", "")),
            ideal_answer=str(data.get("ideal_answer", "")),
        )
    except (json.JSONDecodeError, ValueError, KeyError) as exc:
        raise ValueError(
            f"Gemini returned unexpected evaluation output. "
            f"Error: {exc}. Raw response: {raw_text[:500]}"
        ) from exc