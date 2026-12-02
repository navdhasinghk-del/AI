import { useState, useCallback } from 'react'
import { analyzeVideo, evaluateAnswer } from './api.js'

import VideoInput   from './components/VideoInput.jsx'
import Summary      from './components/Summary.jsx'
import QuestionCard from './components/QuestionCard.jsx'
import Recorder     from './components/Recorder.jsx'
import Evaluation   from './components/Evaluation.jsx'
import FinalResult  from './components/FinalResult.jsx'

/**
 * Application state machine:
 *
 *  IDLE
 *   └─(submit URL)─► ANALYZING
 *                       ├─(error)──► IDLE
 *                       └─(ok)────► QUESTIONING  [qIndex=0]
 *                                     └─(submit audio)─► EVALUATING
 *                                                          ├─(error)─► QUESTIONING
 *                                                          └─(ok)────► EVALUATED
 *                                                                        ├─(next, qIndex<2)─► QUESTIONING [qIndex+1]
 *                                                                        └─(next, qIndex==2)─► FINISHED
 */

const PHASES = {
  IDLE:        'IDLE',
  ANALYZING:   'ANALYZING',
  QUESTIONING: 'QUESTIONING',
  EVALUATING:  'EVALUATING',
  EVALUATED:   'EVALUATED',
  FINISHED:    'FINISHED',
}

export default function App() {
  const [phase,       setPhase]       = useState(PHASES.IDLE)
  const [videoData,   setVideoData]   = useState(null)   // { title, summary, questions, has_transcript }
  const [qIndex,      setQIndex]      = useState(0)
  const [evaluations, setEvaluations] = useState([])     // array of evaluation objects
  const [analyzeErr,  setAnalyzeErr]  = useState(null)
  const [evalErr,     setEvalErr]     = useState(null)

  // ── Analyse video ──────────────────────────────────────────────────────────
  const handleAnalyze = useCallback(async (url) => {
    setAnalyzeErr(null)
    setPhase(PHASES.ANALYZING)
    setEvaluations([])
    setQIndex(0)

    try {
      const data = await analyzeVideo(url)
      setVideoData(data)
      setPhase(PHASES.QUESTIONING)
    } catch (err) {
      setAnalyzeErr(err.message)
      setPhase(PHASES.IDLE)
    }
  }, [])

  // ── Receive recording ──────────────────────────────────────────────────────
  const handleRecordingComplete = useCallback(async (blob, mimeType) => {
    if (!videoData) return
    setEvalErr(null)
    setPhase(PHASES.EVALUATING)

    try {
      const result = await evaluateAnswer(
        blob,
        mimeType,
        videoData.questions[qIndex],
        qIndex,
      )
      setEvaluations(prev => [...prev, result])
      setPhase(PHASES.EVALUATED)
    } catch (err) {
      setEvalErr(err.message)
      setPhase(PHASES.QUESTIONING)
    }
  }, [videoData, qIndex])

  // ── Advance to next question ───────────────────────────────────────────────
  const handleNext = useCallback(() => {
    const nextIndex = qIndex + 1
    if (nextIndex >= videoData.questions.length) {
      setPhase(PHASES.FINISHED)
    } else {
      setQIndex(nextIndex)
      setPhase(PHASES.QUESTIONING)
    }
  }, [qIndex, videoData])

  // ── Reset everything ───────────────────────────────────────────────────────
  const handleRestart = useCallback(() => {
    setPhase(PHASES.IDLE)
    setVideoData(null)
    setQIndex(0)
    setEvaluations([])
    setAnalyzeErr(null)
    setEvalErr(null)
    window.speechSynthesis?.cancel()
  }, [])

  // ── Render ─────────────────────────────────────────────────────────────────
  if (phase === PHASES.FINISHED && videoData) {
    return (
      <>
        <AppHeader />
        <FinalResult
          questions={videoData.questions}
          evaluations={evaluations}
          onRestart={handleRestart}
        />
      </>
    )
  }

  return (
    <>
      <AppHeader onRestart={videoData ? handleRestart : undefined} />

      <main className="app-main" role="main">
        <div className="container">

          {/* ── IDLE / ANALYZING — show hero + URL input ───────────────── */}
          {(phase === PHASES.IDLE || phase === PHASES.ANALYZING) && (
            <>
              <div className="hero">
                <h1>AI Oral Examiner</h1>
                <p>
                  Paste any YouTube video URL and answer AI‑generated viva questions
                  about it — graded instantly by Gemini.
                </p>
              </div>

              <VideoInput
                onAnalyze={handleAnalyze}
                loading={phase === PHASES.ANALYZING}
                error={analyzeErr}
              />

              {phase === PHASES.ANALYZING && (
                <div className="analyzing-state" role="status" aria-live="polite">
                  <div className="spinner" aria-hidden="true" />
                  <p>Fetching video content and generating questions…</p>
                </div>
              )}
            </>
          )}

          {/* ── QUESTIONING / EVALUATING / EVALUATED ───────────────────── */}
          {videoData && phase !== PHASES.IDLE && phase !== PHASES.ANALYZING && (
            <>
              <Summary
                title={videoData.title}
                summary={videoData.summary}
                hasTranscript={videoData.has_transcript}
              />

              <ProgressBar
                current={qIndex}
                total={videoData.questions.length}
                evaluations={evaluations}
                phase={phase}
              />

              {/* Error from evaluation */}
              {evalErr && (
                <div className="error-banner" role="alert" aria-live="assertive" style={{ marginBottom: '1rem' }}>
                  <span className="error-banner-icon" aria-hidden="true">⚠️</span>
                  <span>{evalErr}</span>
                </div>
              )}

              {/* Current question */}
              {(phase === PHASES.QUESTIONING ||
                phase === PHASES.EVALUATING ||
                phase === PHASES.EVALUATED) && (
                <QuestionCard
                  question={videoData.questions[qIndex]}
                  index={qIndex}
                  total={videoData.questions.length}
                />
              )}

              {/* Recorder — shown during QUESTIONING */}
              {phase === PHASES.QUESTIONING && (
                <Recorder
                  onRecordingComplete={handleRecordingComplete}
                  disabled={false}
                />
              )}

              {/* Evaluating spinner */}
              {phase === PHASES.EVALUATING && (
                <div className="evaluating-state" role="status" aria-live="polite">
                  <div className="spinner" aria-hidden="true" />
                  <p>Gemini is evaluating your answer…</p>
                </div>
              )}

              {/* Evaluation result */}
              {phase === PHASES.EVALUATED && evaluations[qIndex] && (
                <>
                  <Evaluation
                    evaluation={evaluations[qIndex]}
                    questionIndex={qIndex}
                  />

                  <div className="nav-row">
                    <button
                      className="btn btn-primary btn-lg"
                      onClick={handleNext}
                      aria-label={
                        qIndex < videoData.questions.length - 1
                          ? 'Go to the next question'
                          : 'View your final viva result'
                      }
                    >
                      {qIndex < videoData.questions.length - 1 ? (
                        <>Next Question <span aria-hidden="true">→</span></>
                      ) : (
                        <>View Result <span aria-hidden="true">🏆</span></>
                      )}
                    </button>
                  </div>
                </>
              )}
            </>
          )}

        </div>
      </main>
    </>
  )
}

// ── Sub-components ────────────────────────────────────────────────────────────

function AppHeader({ onRestart }) {
  return (
    <header className="app-header" role="banner">
      <div className="container">
        <span className="app-logo" aria-hidden="true">🎓</span>
        <span className="app-title">AI Oral Examiner</span>
        <span className="app-subtitle" aria-hidden="true">Powered by Gemini 2.5 Flash</span>
        {onRestart && (
          <button
            className="btn btn-ghost"
            onClick={onRestart}
            style={{ marginLeft: 'auto' }}
            aria-label="Start over with a new video"
          >
            Start Over
          </button>
        )}
      </div>
    </header>
  )
}

function ProgressBar({ current, total, evaluations, phase }) {
  return (
    <div
      className="progress-bar-wrapper"
      role="progressbar"
      aria-valuenow={evaluations.length}
      aria-valuemin={0}
      aria-valuemax={total}
      aria-label={`Question ${current + 1} of ${total}`}
    >
      <div className="progress-labels">
        <span>Question {current + 1} of {total}</span>
        <span>{evaluations.length} answered</span>
      </div>

      <div className="question-steps" aria-hidden="true">
        {Array.from({ length: total }).map((_, i) => {
          let stepClass = ''
          if (i < evaluations.length) stepClass = 'done'
          else if (i === current) stepClass = 'active'
          return (
            <div
              key={i}
              className={`question-step ${stepClass}`}
              title={`Question ${i + 1}${i < evaluations.length ? ` — Score: ${evaluations[i].score}/10` : ''}`}
            />
          )
        })}
      </div>
    </div>
  )
}
