# AI Oral Examiner

Turn any YouTube video into an interactive oral viva session. Paste a URL, receive AI-generated questions, speak your answers, and get instant feedback scored by Gemini 2.5 Flash.

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | ≥ 3.10 |
| Node.js | ≥ 18 |
| npm | ≥ 9 |

---

## 1 · Clone and set up API keys

```bash
git clone <repo-url>
cd ch
```

Copy the example env file and fill in your keys:

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env`:

```
GEMINI_API_KEY=your_actual_gemini_key
YOUTUBE_API_KEY=your_actual_youtube_data_api_v3_key
```

**Getting the keys:**
- **Gemini API key** — [Google AI Studio](https://aistudio.google.com/app/apikey)
- **YouTube Data API v3 key** — [Google Cloud Console](https://console.cloud.google.com/) → APIs & Services → Enable *YouTube Data API v3* → Credentials → Create API Key

---

## 2 · Backend setup

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the server (from the project root, not inside backend/)
cd ..
uvicorn backend.main:app --reload --port 8000
```

The API is now running at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

## 3 · Frontend setup

Open a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

The app opens at `http://localhost:5173`.

---

## Usage

1. Paste any YouTube URL (lecture, tutorial, news video, etc.) and click **Analyse Video**.
2. Read the 4–5 line summary of the video's topics.
3. Answer each of the 3 questions by clicking **Record Answer**, speaking clearly, then **Stop & Submit**.
4. Review your transcription, score (out of 10), weaknesses, improvements, and the ideal answer.
5. After all 3 questions, view your **Viva Result** with the overall average score.

---

## Project Structure

```
ch/
├── backend/
│   ├── main.py              # FastAPI routes
│   ├── gemini_service.py    # All Gemini API calls
│   ├── youtube_service.py   # YouTube data fetching & transcript
│   ├── requirements.txt
│   ├── .env                 # Your keys (gitignored)
│   └── .env.example
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       ├── components/
│       │   ├── VideoInput.jsx
│       │   ├── Summary.jsx
│       │   ├── QuestionCard.jsx
│       │   ├── Recorder.jsx
│       │   ├── Evaluation.jsx
│       │   └── FinalResult.jsx
│       └── styles/main.css
└── .kiro/specs/ai-oral-examiner/
    ├── requirements.md
    ├── design.md
    └── tasks.md
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `GEMINI_API_KEY is not set` | Ensure `backend/.env` exists with the key |
| `No video found for ID` | The video may be private; try another URL |
| Microphone not working | Allow browser microphone permissions; use Chrome or Edge |
| `TranscriptsDisabled` warning in logs | Normal — app falls back to title + description |
| CORS errors in browser | Confirm backend runs on port 8000 and frontend on 5173 |

---

## Tech Stack

- **Backend** — Python, FastAPI, Uvicorn, `google-genai`, `google-api-python-client`, `youtube-transcript-api`
- **Frontend** — React 18, Vite, Web Speech API, MediaRecorder API
- **AI** — Gemini 2.5 Flash (question generation + audio evaluation)
