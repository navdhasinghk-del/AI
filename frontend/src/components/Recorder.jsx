import { useState, useRef } from 'react'

/**
 * Recorder
 * Manages microphone access and MediaRecorder lifecycle.
 *
 * Props:
 *   onRecordingComplete(blob: Blob, mimeType: string) — called when user stops
 *   disabled: boolean — locks controls while evaluation is in progress
 */
export default function Recorder({ onRecordingComplete, disabled }) {
  const [phase, setPhase] = useState('idle')   // idle | requesting | recording | done
  const [error, setError] = useState(null)
  const [audioUrl, setAudioUrl] = useState(null)

  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])
  const streamRef = useRef(null)

  // Pick the best supported MIME type
  function getSupportedMime() {
    const candidates = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/ogg;codecs=opus',
      'audio/mp4',
    ]
    for (const type of candidates) {
      if (MediaRecorder.isTypeSupported(type)) return type
    }
    return ''
  }

  async function startRecording() {
    setError(null)
    setAudioUrl(null)
    setPhase('requesting')

    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch (err) {
      const msg =
        err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError'
          ? 'Microphone access was denied. Please allow microphone permissions in your browser and try again.'
          : `Could not access microphone: ${err.message}`
      setError(msg)
      setPhase('idle')
      return
    }

    streamRef.current = stream
    chunksRef.current = []

    const mimeType = getSupportedMime()
    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)

    recorder.ondataavailable = e => {
      if (e.data && e.data.size > 0) chunksRef.current.push(e.data)
    }

    recorder.onstop = () => {
      const finalMime = mimeType || 'audio/webm'
      const blob = new Blob(chunksRef.current, { type: finalMime })
      const url = URL.createObjectURL(blob)
      setAudioUrl(url)
      setPhase('done')
      onRecordingComplete(blob, finalMime)

      // Stop all tracks to release the microphone
      stream.getTracks().forEach(t => t.stop())
    }

    mediaRecorderRef.current = recorder
    recorder.start(250) // collect chunks every 250 ms
    setPhase('recording')
  }

  function stopRecording() {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop()
    }
  }

  function resetRecorder() {
    setPhase('idle')
    setError(null)
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl)
      setAudioUrl(null)
    }
    chunksRef.current = []
  }

  return (
    <div
      className="recorder-card"
      role="region"
      aria-label="Answer recorder"
    >
      <span className="recorder-label">Your Answer</span>

      {/* Live region announces recording state to screen readers */}
      <div
        aria-live="assertive"
        aria-atomic="true"
        className="sr-only"
        role="status"
      >
        {phase === 'recording' && 'Recording started. Speak your answer now.'}
        {phase === 'done' && 'Recording stopped. Your answer has been captured.'}
      </div>

      <div className="recorder-controls">
        {phase === 'idle' && (
          <button
            className="btn btn-primary btn-lg"
            onClick={startRecording}
            disabled={disabled}
            aria-label="Start recording your spoken answer"
          >
            <span aria-hidden="true">🎙️</span>
            Record Answer
          </button>
        )}

        {phase === 'requesting' && (
          <button className="btn btn-primary btn-lg" disabled aria-label="Requesting microphone access">
            <span className="spinner" aria-hidden="true" />
            Requesting mic…
          </button>
        )}

        {phase === 'recording' && (
          <>
            <div className="record-indicator" aria-hidden="true">
              <span className="record-dot" />
              Recording
            </div>
            <button
              className="btn btn-danger btn-lg"
              onClick={stopRecording}
              aria-label="Stop recording and submit your answer"
            >
              <span aria-hidden="true">⏹</span>
              Stop & Submit
            </button>
          </>
        )}

        {phase === 'done' && (
          <button
            className="btn btn-ghost"
            onClick={resetRecorder}
            disabled={disabled}
            aria-label="Re-record your answer"
          >
            <span aria-hidden="true">🔄</span>
            Re-record
          </button>
        )}
      </div>

      {phase === 'recording' && (
        <p className="recorder-hint" role="note">
          Speak clearly. Click <strong>Stop &amp; Submit</strong> when you are done.
        </p>
      )}

      {audioUrl && phase === 'done' && (
        <div className="audio-preview">
          <audio
            controls
            src={audioUrl}
            aria-label="Playback of your recorded answer"
          />
        </div>
      )}

      {error && (
        <div className="error-banner" role="alert" aria-live="assertive">
          <span className="error-banner-icon" aria-hidden="true">⚠️</span>
          <span>{error}</span>
        </div>
      )}
    </div>
  )
}
