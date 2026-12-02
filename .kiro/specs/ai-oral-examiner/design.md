# AI Oral Examiner — Design

## Project Structure

```
ch/
├── backend/
│   ├── main.py                  # FastAPI app, routes, CORS
│   ├── gemini_service.py        # All Gemini API calls (isolated)
│   ├── youtube_service.py       # YouTube Data API + transcript fetch
│   ├── requirements.txt
│   ├── .env                     # GEMINI_API_KEY, YOUTUBE_API_KEY (gitignored)
│   └── .env.example
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── main.jsx
│       ├── App.jsx              # Root — routes between views
│       ├── api.js               # Axios/fetch wrappers for backend calls
│       ├── components/
│       │   ├── VideoInput.jsx   # URL input + Analyze button
│       │   ├── Summary.jsx      # Video summary card
│       │   ├── QuestionCard.jsx # Single question + TTS trigger
│       │   ├── Recorder.jsx     # MediaRecorder UI
│       │   ├── Evaluation.jsx   # Score, transcript, feedback display
│       │   └── FinalResult.jsx  # Viva Result summary screen
│       └── styles/
│           └── main.css         # Global styles, design tokens
└── .kiro/
    └── specs/ai-oral-examiner/
        ├── requirements.md
        ├── design.md
        └── tasks.md
```

---

## Backend Architecture

### `main.py`
Owns the FastAPI app instance, CORS config, and two routes:

| Route | Method | Purpose |
|---|---|---|
| `/api/analyze` | POST | Accepts `{ url: string }`, returns `{ summary, questions }` |
| `/api/evaluate` | POST | Accepts `multipart/form-data` (audio file + question + index), returns evaluation object |

Both routes are thin: they call into `youtube_service.py` and `gemini_service.py` and do no business logic themselves.

### `youtube_service.py`
```
extract_video_id(url) -> str
fetch_video_metadata(video_id) -> { title, description }
fetch_transcript(video_id) -> str | None
build_video_content(url) -> str   # assembles title + desc + transcript
```

### `gemini_service.py`
```
generate_questions(video_content: str) -> { summary: str, questions: list[str] }
evaluate_answer(audio_bytes: bytes, mime_type: str, question: str) -> EvaluationResult
```

`EvaluationResult` is a Pydantic model:
```python
class EvaluationResult(BaseModel):
    transcription: str
    score: int          # 0–10
    weaknesses: str
    improvements: str
    ideal_answer: str
```

Gemini prompts use explicit JSON output instructions so responses can be parsed with `json.loads` without regex hacks.

---

## Frontend Architecture

### State Machine (in `App.jsx`)

```
IDLE
  └─(submit URL)─► ANALYZING
                      ├─(error)─► IDLE (error banner)
                      └─(success)─► QUESTIONING  [questionIndex=0]
                                      └─(submit audio)─► EVALUATING
                                                           ├─(error)─► QUESTIONING (error banner)
                                                           └─(success)─► EVALUATED
                                                                           ├─(next, index<3)─► QUESTIONING [questionIndex++]
                                                                           └─(next, index==3)─► FINISHED
```

### Component Responsibilities

**`VideoInput`** — controlled input for the URL, calls `onAnalyze(url)` prop, shows spinner during ANALYZING.

**`Summary`** — receives `summary` string, renders it in a styled card with the video title.

**`QuestionCard`** — receives `question` string and `index`. On mount (or when `autoSpeak` prop changes) it calls `window.speechSynthesis.speak()`. Exposes a **Read Again** button.

**`Recorder`** — manages `MediaRecorder` lifecycle:
1. `getUserMedia({ audio: true })`
2. Collect `Blob` chunks on `ondataavailable`
3. On stop, assemble `Blob` and call `onRecordingComplete(blob, mimeType)` prop
- Renders a pulsing red dot while recording, keyboard accessible.

**`Evaluation`** — renders five fields from the evaluation response in a clear grid. Score rendered as `X / 10` with colour coding (≥7 green, 4–6 amber, <4 red).

**`FinalResult`** — iterates `evaluations[]`, shows each Q+score, then average. **Start Over** resets to IDLE.

### `api.js`
```js
export async function analyzeVideo(url) { ... }         // POST /api/analyze
export async function evaluateAnswer(blob, mimeType, question, index) { ... }  // POST /api/evaluate
```
Both functions throw a typed error on non-2xx so the caller can display it.

---

## Gemini Prompt Design

### Question Generation Prompt
```
You are an expert examiner. Below is content from a YouTube video.

---
{video_content}
---

Tasks:
1. Write a concise 4–5 line summary of the main topics covered.
2. Generate exactly 3 conceptual oral viva questions based strictly on these topics.
   Questions must test understanding, not recall of trivial facts.

Respond ONLY with valid JSON in this exact format:
{
  "summary": "...",
  "questions": ["...", "...", "..."]
}
```

### Answer Evaluation Prompt
```
You are an oral examiner evaluating a student's spoken answer.

Question: {question}

The audio recording of the student's answer is attached.

Evaluate strictly and return ONLY valid JSON:
{
  "transcription": "exact words the student said",
  "score": <integer 0-10>,
  "weaknesses": "specific gaps or errors in the answer",
  "improvements": "concrete suggestions to improve",
  "ideal_answer": "the correct comprehensive answer to this question"
}
```

---

## Styling

A single `main.css` with CSS custom properties defines the design tokens:

```css
:root {
  --bg-primary:    #0f1117;
  --bg-surface:    #1a1d27;
  --bg-elevated:   #252836;
  --accent:        #6366f1;      /* indigo */
  --accent-hover:  #4f52d9;
  --success:       #22c55e;
  --warning:       #f59e0b;
  --danger:        #ef4444;
  --text-primary:  #f1f5f9;
  --text-secondary:#94a3b8;
  --radius:        12px;
  --shadow:        0 4px 24px rgba(0,0,0,0.4);
}
```

High contrast dark theme satisfies WCAG AA. No external CSS framework dependency.

---

## API Contract

### `POST /api/analyze`
Request body:
```json
{ "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ" }
```
Success response `200`:
```json
{
  "title": "Video Title",
  "summary": "4–5 line summary...",
  "questions": ["Q1", "Q2", "Q3"]
}
```
Error response `4xx/5xx`:
```json
{ "detail": "Human-readable error message" }
```

### `POST /api/evaluate`
Request: `multipart/form-data`
- `audio` — audio file (webm/opus or fallback)
- `question` — the question text
- `index` — question index (0, 1, or 2)

Success response `200`:
```json
{
  "transcription": "...",
  "score": 7,
  "weaknesses": "...",
  "improvements": "...",
  "ideal_answer": "..."
}
```
