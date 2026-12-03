import json
import os

from google import genai
from google.genai import types
from pydantic import BaseModel, Field


class EvaluationResult(BaseModel):
    transcription: str = Field(description="Exact words the student said")
    score: int = Field(ge=0, le=10, description="Score out of 10")
    weaknesses: str = Field(description="Specific gaps or errors in the answer")
    improvements: str = Field(description="Concrete suggestions to improve")
    ideal_answer: str = Field(description="The correct comprehensive answer")


def _get_client() -> genai.Client:
    print("[GEMINI] Creating genai.Client", flush=True)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[GEMINI] GEMINI_API_KEY missing", flush=True)
        raise ValueError("GEMINI_API_KEY is not set. Add it to backend/.env.")
    return genai.Client(api_key=api_key)


def _parse_json_response(text: str) -> dict:
    print(f"[GEMINI] Parsing JSON response of length {len(text or '')}", flush=True)
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]

    return json.loads(text)


def generate_questions(video_content: str) -> dict:
    print(f"[GEMINI] generate_questions called: content_len={len(video_content)}", flush=True)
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
        print(
            f"[GEMINI] generate_questions attempt {attempt + 1}/2 calling model gemini-3.5-flash-lite",
            flush=True,
        )
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        raw_text = response.text
        print(
            f"[GEMINI] generate_questions raw response len={len(raw_text or '')}",
            flush=True,
        )

        try:
            data = _parse_json_response(raw_text)
            if "summary" not in data or "questions" not in data:
                raise ValueError("Missing 'summary' or 'questions' keys")
            if len(data["questions"]) != 3:
                raise ValueError(
                    f"Expected 3 questions, got {len(data['questions'])}"
                )
            print("[GEMINI] generate_questions succeeded with 3 questions", flush=True)
            return {
                "summary": str(data["summary"]),
                "questions": [str(q) for q in data["questions"]],
            }
        except (json.JSONDecodeError, ValueError, KeyError) as exc:
            print(
                f"[GEMINI] generate_questions parse/validation error on attempt {attempt + 1}: "
                f"{type(exc).__name__}: {exc}",
                flush=True,
            )
            if attempt == 1:
                raise ValueError(
                    f"Gemini returned unexpected output after 2 attempts. "
                    f"Last error: {exc}. Raw response: {raw_text[:500]}"
                ) from exc


def evaluate_answer(
    audio_bytes: bytes,
    mime_type: str,
    question: str,
) -> EvaluationResult:
    print(
        f"[GEMINI] evaluate_answer called: mime_type={mime_type!r}, audio_bytes={len(audio_bytes)}",
        flush=True,
    )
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

    clean_mime = mime_type.split(";")[0].strip() if mime_type else "audio/webm"
    print(f"[GEMINI] evaluate_answer clean_mime={clean_mime!r}", flush=True)

    print("[GEMINI] evaluate_answer calling model gemini-3.5-flash-lite", flush=True)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type=clean_mime),
            prompt,
        ],
    )
    raw_text = response.text
    print(f"[GEMINI] evaluate_answer raw response len={len(raw_text or '')}", flush=True)

    try:
        data = _parse_json_response(raw_text)
        print("[GEMINI] evaluate_answer succeeded", flush=True)
        return EvaluationResult(
            transcription=str(data.get("transcription", "")),
            score=int(data.get("score", 0)),
            weaknesses=str(data.get("weaknesses", "")),
            improvements=str(data.get("improvements", "")),
            ideal_answer=str(data.get("ideal_answer", "")),
        )
    except (json.JSONDecodeError, ValueError, KeyError) as exc:
        print(
            f"[GEMINI] evaluate_answer parse error: {type(exc).__name__}: {exc}",
            flush=True,
        )
        raise ValueError(
            f"Gemini returned unexpected evaluation output. "
            f"Error: {exc}. Raw response: {raw_text[:500]}"
        ) from exc