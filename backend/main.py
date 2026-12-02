"""
main.py
FastAPI application entry point.

Routes:
  POST /api/analyze   — analyse a YouTube video and return summary + questions
  POST /api/evaluate  — evaluate a student's spoken answer audio

Run with:
  uvicorn backend.main:app --reload --port 8000
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Load environment variables from backend/.env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

# Support both `uvicorn backend.main:app` (from project root)
# and `uvicorn main:app` (from inside the backend/ folder)
try:
    from backend.youtube_service import build_video_content
    from backend.gemini_service import generate_questions, evaluate_answer
except ModuleNotFoundError:
    from youtube_service import build_video_content  # type: ignore
    from gemini_service import generate_questions, evaluate_answer  # type: ignore

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Oral Examiner",
    description="Turn any YouTube video into an interactive oral viva session.",
    version="1.0.0",
)

allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
allowed_origins = [
    origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    url: str


class AnalyzeResponse(BaseModel):
    title: str
    summary: str
    questions: list[str]
    has_transcript: bool


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_video(request: AnalyzeRequest):
    """
    Accept a YouTube URL, fetch video content, and generate a summary + 3 questions.
    """
    if not request.url or not request.url.strip():
        raise HTTPException(status_code=400, detail="A YouTube URL is required.")

    try:
        video_data = build_video_content(request.url.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch video data from YouTube: {exc}",
        )

    try:
        result = generate_questions(video_data["content"])
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini question generation failed: {exc}",
        )

    return AnalyzeResponse(
        title=video_data["title"],
        summary=result["summary"],
        questions=result["questions"],
        has_transcript=video_data["has_transcript"],
    )


@app.post("/api/evaluate")
async def evaluate_student_answer(
    audio: UploadFile = File(..., description="Recorded audio file"),
    question: str = Form(..., description="The viva question being answered"),
    index: int = Form(..., description="Question index (0, 1, or 2)"),
):
    """
    Accept a recorded audio answer, transcribe and evaluate it with Gemini.
    """
    if not question.strip():
        raise HTTPException(status_code=400, detail="Question text is required.")

    if index not in (0, 1, 2):
        raise HTTPException(
            status_code=400, detail="Question index must be 0, 1, or 2."
        )

    try:
        audio_bytes = await audio.read()
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Failed to read uploaded audio: {exc}"
        )

    if not audio_bytes:
        raise HTTPException(
            status_code=400, detail="Audio file is empty. Please record your answer."
        )

    mime_type = audio.content_type or "audio/webm"

    try:
        evaluation = evaluate_answer(audio_bytes, mime_type, question)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini audio evaluation failed: {exc}",
        )

    return evaluation.model_dump()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "AI Oral Examiner"}