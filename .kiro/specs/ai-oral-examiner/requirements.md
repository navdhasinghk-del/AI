# AI Oral Examiner — Requirements

## Overview

A web application that turns any YouTube video into an interactive oral viva session. The user submits a YouTube URL, receives AI-generated questions based on the video content, answers them by speaking aloud, and gets structured feedback scored by Gemini.

---

## Functional Requirements

### FR-1 · Video Ingestion
- **FR-1.1** The user pastes a YouTube URL (any format: standard watch URL, short youtu.be link) into the input field and clicks **Analyze Video**.
- **FR-1.2** The backend extracts the video ID from the URL using a regex or URL parser.
- **FR-1.3** The backend fetches the video title and description via the YouTube Data API v3 (`videos.list`, `part=snippet`).
- **FR-1.4** The backend attempts to fetch the full video transcript via `youtube-transcript-api`. If captions are unavailable or fail, it falls back to the title and description only.
- **FR-1.5** The combined content (title + description + transcript if available) is sent to Gemini for analysis.

### FR-2 · AI Question Generation
- **FR-2.1** Gemini (`gemini-2.5-flash`) receives the video content and returns:
  - A **4–5 line summary** of the video's topics.
  - Exactly **3 conceptual oral viva questions** strictly derived from topics covered in the video.
- **FR-2.2** The response is parsed into a structured object: `{ summary: string, questions: string[3] }`.
- **FR-2.3** If Gemini returns malformed output the backend retries once, then returns a descriptive error.

### FR-3 · Question Presentation
- **FR-3.1** The frontend displays the video summary prominently after analysis.
- **FR-3.2** Questions are presented one at a time (Q1 → Q2 → Q3).
- **FR-3.3** Each question is read aloud automatically using `window.speechSynthesis` (Web Speech API).
- **FR-3.4** A **Record Answer** button activates the microphone via `MediaRecorder` (preferring `audio/webm;codecs=opus`).
- **FR-3.5** Recording stops when the user clicks **Stop & Submit**.

### FR-4 · Answer Evaluation
- **FR-4.1** The recorded audio blob is sent as a `multipart/form-data` POST to `/api/evaluate` along with the question text and question index.
- **FR-4.2** The backend passes the raw audio bytes directly to Gemini's file/inline API for transcription and evaluation.
- **FR-4.3** Gemini returns a structured evaluation:
  - `transcription` — what the user actually said.
  - `score` — integer 0–10.
  - `weaknesses` — specific gaps or errors.
  - `improvements` — concrete suggestions.
  - `ideal_answer` — the correct answer grounded in the video.
- **FR-4.4** The frontend displays all five fields clearly after each submission.

### FR-5 · Session Flow & Final Summary
- **FR-5.1** After each evaluation the user can click **Next Question** to advance.
- **FR-5.2** After all 3 questions are answered a **Viva Result** screen shows all questions, scores, and a computed average score.
- **FR-5.3** A **Start Over** button resets the entire session.

---

## Non-Functional Requirements

### NFR-1 · Accessibility
- All interactive elements have ARIA labels.
- Colour contrast meets WCAG AA (minimum 4.5 : 1 for normal text).
- All buttons are keyboard-navigable (focusable, activatable with Enter/Space).
- Recording state is communicated via both visual indicator and ARIA live region.

### NFR-2 · Performance
- Video analysis response time target: < 15 s for videos with transcripts up to ~10 000 words.
- Audio evaluation response time target: < 10 s.

### NFR-3 · Error Handling
- Invalid or private YouTube URLs return a user-visible error message.
- Microphone permission denial is caught and shown as a friendly message.
- Network failures surface a retry prompt, not a blank screen.

### NFR-4 · Security & Configuration
- API keys are loaded exclusively from `backend/.env` (never hard-coded).
- CORS is restricted to `http://localhost:5173` in development.
- Audio data is not persisted to disk on the backend.

---

## Constraints

- Python ≥ 3.10, Node.js ≥ 18.
- Frontend: React + Vite (no additional CSS framework required, plain CSS acceptable).
- Backend: FastAPI + Uvicorn.
- Gemini model: `gemini-2.5-flash` for both question generation and audio evaluation.
- All Gemini calls are encapsulated in `backend/gemini_service.py`.
