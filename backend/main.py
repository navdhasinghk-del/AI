import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

print("[MAIN] Starting main.py import", flush=True)

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))
print(
    f"[MAIN] GEMINI_API_KEY present: {bool(os.getenv('GEMINI_API_KEY'))}, "
    f"YOUTUBE_API_KEY present: {bool(os.getenv('YOUTUBE_API_KEY'))}",
    flush=True,
)

try:
    from backend.youtube_service import build_video_content
    from backend.gemini_service import generate_questions, evaluate_answer
    print("[MAIN] Imported services from backend package", flush=True)
except ModuleNotFoundError:
    from youtube_service import build_video_content
    from gemini_service import generate_questions, evaluate_answer
    print("[MAIN] Imported services from local module path", flush=True)

app = FastAPI(
    title="AI Oral Examiner",
    description="Turn any YouTube video into an interactive oral viva session.",
    version="1.0.0",
)

allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
allowed_origins = [
    origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()
]
print(f"[MAIN] ALLOWED_ORIGINS: {allowed_origins}", flush=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    url: str


class AnalyzeResponse(BaseModel):
    title: str
    summary: str
    questions: list[str]
    has_transcript: bool


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_video(request: AnalyzeRequest):
    print(f"[ANALYZE] Received request for URL: {request.url}", flush=True)

    if not request.url or not request.url.strip():
        print("[ANALYZE] Empty URL received", flush=True)
        raise HTTPException(status_code=400, detail="A YouTube URL is required.")

    clean_url = request.url.strip()
    print(f"[ANALYZE] Step 1: Calling build_video_content for {clean_url}", flush=True)
    try:
        video_data = build_video_content(clean_url)
        print(
            f"[ANALYZE] Step 1 success: video_id={video_data.get('video_id')}, "
            f"title={video_data.get('title')!r}, has_transcript={video_data.get('has_transcript')}, "
            f"content_len={len(video_data.get('content', ''))}",
            flush=True,
        )
    except ValueError as exc:
        print(f"[ANALYZE] Step 1 ValueError: {exc}", flush=True)
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        print(f"[ANALYZE] Step 1 Exception ({type(exc).__name__}): {exc}", flush=True)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch video data from YouTube: {exc}",
        )

    print("[ANALYZE] Step 2: Calling generate_questions", flush=True)
    try:
        result = generate_questions(video_data["content"])
        print(
            f"[ANALYZE] Step 2 success: questions_count={len(result.get('questions', []))}",
            flush=True,
        )
    except ValueError as exc:
        print(f"[ANALYZE] Step 2 ValueError: {exc}", flush=True)
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        print(f"[ANALYZE] Step 2 Exception ({type(exc).__name__}): {exc}", flush=True)
        raise HTTPException(
            status_code=502,
            detail=f"Gemini question generation failed: {exc}",
        )

    print("[ANALYZE] Returning AnalyzeResponse", flush=True)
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
    print(
        f"[EVALUATE] Received request for question index={index}, content_type={audio.content_type}",
        flush=True,
    )

    if not question.strip():
        print("[EVALUATE] Empty question text", flush=True)
        raise HTTPException(status_code=400, detail="Question text is required.")

    if index not in (0, 1, 2):
        print(f"[EVALUATE] Invalid index: {index}", flush=True)
        raise HTTPException(
            status_code=400, detail="Question index must be 0, 1, or 2."
        )

    print("[EVALUATE] Reading uploaded audio bytes", flush=True)
    try:
        audio_bytes = await audio.read()
        print(f"[EVALUATE] Read {len(audio_bytes)} audio bytes", flush=True)
    except Exception as exc:
        print(f"[EVALUATE] Failed to read audio ({type(exc).__name__}): {exc}", flush=True)
        raise HTTPException(
            status_code=400, detail=f"Failed to read uploaded audio: {exc}"
        )

    if not audio_bytes:
        print("[EVALUATE] Audio file is empty", flush=True)
        raise HTTPException(
            status_code=400, detail="Audio file is empty. Please record your answer."
        )

    mime_type = audio.content_type or "audio/webm"
    print(f"[EVALUATE] Calling evaluate_answer with mime_type={mime_type}", flush=True)

    try:
        evaluation = evaluate_answer(audio_bytes, mime_type, question)
        print(f"[EVALUATE] evaluate_answer success: score={evaluation.score}", flush=True)
    except ValueError as exc:
        print(f"[EVALUATE] evaluate_answer ValueError: {exc}", flush=True)
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        print(f"[EVALUATE] evaluate_answer Exception ({type(exc).__name__}): {exc}", flush=True)
        raise HTTPException(
            status_code=502,
            detail=f"Gemini audio evaluation failed: {exc}",
        )

    print("[EVALUATE] Returning evaluation response", flush=True)
    return evaluation.model_dump()


@app.get("/api/health")
async def health_check():
    print("[HEALTH] Health check hit", flush=True)
    return {"status": "ok", "service": "AI Oral Examiner"}