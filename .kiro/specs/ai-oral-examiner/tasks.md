# AI Oral Examiner — Task List

Tasks are ordered for a single developer working top-to-bottom. Each task is independently testable. Mark done with `[x]`.

---

## Phase 1 · Project Scaffold

- [ ] **T-01** Create the flat directory structure: `backend/`, `frontend/`, `.kiro/specs/ai-oral-examiner/`.
- [ ] **T-02** Write `backend/requirements.txt` listing all Python dependencies.
- [ ] **T-03** Write `backend/.env.example` with `GEMINI_API_KEY=` and `YOUTUBE_API_KEY=` placeholders.
- [ ] **T-04** Initialise the React + Vite project in `frontend/` (`npm create vite@latest frontend -- --template react`).
- [ ] **T-05** Add a root-level `README.md` with setup instructions (install, env keys, run commands).

---

## Phase 2 · Backend — YouTube Service

- [ ] **T-06** Implement `youtube_service.py`:
  - `extract_video_id(url)` — handles `watch?v=`, `youtu.be/`, and `embed/` formats; raises `ValueError` on no match.
  - `fetch_video_metadata(video_id)` — calls YouTube Data API `videos.list`; returns `{ title, description }`.
  - `fetch_transcript(video_id)` — calls `YouTubeTranscriptApi.get_transcript()`; returns joined text or `None` on any exception.
  - `build_video_content(url)` — orchestrates the above; returns a single string ready for Gemini.
- [ ] **T-07** Write a quick manual smoke test: paste a known video ID and print `build_video_content` output to verify the pipeline before wiring Gemini.

---

## Phase 3 · Backend — Gemini Service

- [ ] **T-08** Implement `gemini_service.py` with `generate_questions(video_content)`:
  - Sends the question-generation prompt to `gemini-2.5-flash`.
  - Parses the JSON response; retries once if parsing fails.
  - Returns `{ summary: str, questions: list[str] }`.
- [ ] **T-09** Implement `evaluate_answer(audio_bytes, mime_type, question)` in `gemini_service.py`:
  - Uploads audio inline to Gemini using the `google-genai` SDK's inline data approach.
  - Sends the evaluation prompt with the question text.
  - Parses the JSON response into `EvaluationResult`.
  - Returns the Pydantic model instance.
- [ ] **T-10** Define the `EvaluationResult` Pydantic model in `gemini_service.py`.

---

## Phase 4 · Backend — FastAPI App

- [ ] **T-11** Implement `backend/main.py`:
  - FastAPI app with `CORSMiddleware` allowing `http://localhost:5173`.
  - `POST /api/analyze` route — validates URL, calls `build_video_content`, calls `generate_questions`, returns title + summary + questions.
  - `POST /api/evaluate` route — reads `UploadFile` audio, reads form fields `question` and `index`, calls `evaluate_answer`, returns evaluation JSON.
  - Global exception handler maps `ValueError` → 400, unexpected errors → 500 with detail message.
- [ ] **T-12** Verify the backend starts cleanly with `uvicorn backend.main:app --reload` and the two routes appear in `/docs`.

---

## Phase 5 · Frontend — Core Components

- [ ] **T-13** Set up `frontend/src/styles/main.css` with the design tokens and base resets from the design doc.
- [ ] **T-14** Implement `frontend/src/api.js` with `analyzeVideo(url)` and `evaluateAnswer(blob, mimeType, question, index)`.
- [ ] **T-15** Implement `VideoInput.jsx` — URL text input, Analyze button, loading spinner, error display, full keyboard support.
- [ ] **T-16** Implement `Summary.jsx` — summary card showing video title and 4–5 line summary.
- [ ] **T-17** Implement `QuestionCard.jsx` — displays question text, reads it aloud on mount via `speechSynthesis`, provides **Read Again** button.
- [ ] **T-18** Implement `Recorder.jsx`:
  - Requests microphone via `getUserMedia`.
  - Starts/stops `MediaRecorder`.
  - Shows pulsing recording indicator with ARIA live region.
  - Calls `onRecordingComplete(blob, mimeType)` on stop.
  - Handles permission denial gracefully.
- [ ] **T-19** Implement `Evaluation.jsx` — displays all five evaluation fields; colour-codes the score badge.
- [ ] **T-20** Implement `FinalResult.jsx` — lists all three Q+score pairs, shows computed average, **Start Over** button.

---

## Phase 6 · Frontend — App Orchestration

- [ ] **T-21** Implement `App.jsx` with the five-state machine (IDLE → ANALYZING → QUESTIONING → EVALUATING → EVALUATED → FINISHED), wiring all components and API calls.
- [ ] **T-22** Import and apply `main.css` globally in `main.jsx`.
- [ ] **T-23** Add a `<title>` and favicon reference in `index.html`.

---

## Phase 7 · Integration & Polish

- [ ] **T-24** Run end-to-end: submit a real YouTube URL, verify summary + questions render, record an answer, verify evaluation renders, complete all 3 questions, verify final result screen.
- [ ] **T-25** Verify keyboard navigation: Tab through all buttons, activate with Enter/Space, confirm no focus traps.
- [ ] **T-26** Verify ARIA: confirm recording state announced in live region, buttons have descriptive labels, summary region is labelled.
- [ ] **T-27** Check error paths: invalid URL returns friendly message; revoked microphone permission shows guidance; network timeout shows retry prompt.
- [ ] **T-28** Final README review — ensure setup steps are accurate for a fresh clone.

---

## Dependency Map

```
T-01
 ├─ T-02, T-03, T-05
 ├─ T-04
 │    └─ T-13 → T-14 → T-15..T-20 → T-21 → T-22 → T-23
 └─ T-06 → T-07
      └─ T-08 → T-09 → T-10
           └─ T-11 → T-12
                └─ T-24..T-28
```
