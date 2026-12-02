import { useEffect, useRef, useState } from 'react'

/**
 * QuestionCard
 * Displays the current question and reads it aloud on mount.
 *
 * Props:
 *   question: string
 *   index: number      (0-based)
 *   total: number
 *   autoSpeak: boolean — trigger re-read when this flips to true
 */
export default function QuestionCard({ question, index, total, autoSpeak }) {
  const [speaking, setSpeaking] = useState(false)
  const utteranceRef = useRef(null)

  function speak() {
    if (!window.speechSynthesis) return

    // Cancel any in-progress speech
    window.speechSynthesis.cancel()

    const utter = new SpeechSynthesisUtterance(question)
    utter.rate = 0.95
    utter.pitch = 1
    utter.onstart = () => setSpeaking(true)
    utter.onend   = () => setSpeaking(false)
    utter.onerror = () => setSpeaking(false)

    utteranceRef.current = utter
    window.speechSynthesis.speak(utter)
  }

  // Speak automatically when component mounts or autoSpeak fires
  useEffect(() => {
    // Small delay so the browser has time to render before speaking
    const timer = setTimeout(speak, 400)
    return () => {
      clearTimeout(timer)
      window.speechSynthesis?.cancel()
      setSpeaking(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question])

  return (
    <section
      className="question-card"
      aria-label={`Question ${index + 1} of ${total}`}
      role="region"
    >
      <div className="question-number" aria-hidden="true">
        Question {index + 1} / {total}
      </div>

      <p className="question-text" id={`question-text-${index}`}>
        {question}
      </p>

      <div className="tts-row">
        <button
          className="btn btn-ghost"
          onClick={speak}
          disabled={speaking}
          aria-label={speaking ? 'Currently reading question aloud' : 'Read question aloud again'}
        >
          <span aria-hidden="true">{speaking ? '🔊' : '🔈'}</span>
          {speaking ? 'Reading…' : 'Read Again'}
        </button>

        {speaking && (
          <span className="tts-status" aria-live="polite" role="status">
            Speaking…
          </span>
        )}
      </div>
    </section>
  )
}
