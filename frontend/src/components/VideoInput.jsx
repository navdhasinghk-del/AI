import { useState } from 'react'

/**
 * VideoInput
 * URL text field + Analyze button. Shows spinner while loading,
 * and surfaces error messages inline.
 *
 * Props:
 *   onAnalyze(url: string) — called when the user submits
 *   loading: boolean        — disables controls during analysis
 *   error: string | null    — error message to display
 */
export default function VideoInput({ onAnalyze, loading, error }) {
  const [url, setUrl] = useState('')
  const [localError, setLocalError] = useState(null)

  const displayError = localError || error

  function handleSubmit(e) {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) return

    if (!trimmed.includes('youtube.com/') && !trimmed.includes('youtu.be/')) {
      setLocalError('Invalid link. Please enter a YouTube link.')
      return
    }

    setLocalError(null)
    onAnalyze(trimmed)
  }

  return (
    <div className="video-input-card" role="region" aria-label="Video URL input">
      <form onSubmit={handleSubmit} noValidate>
        <label className="video-input-label" htmlFor="youtube-url">
          YouTube Video URL
        </label>

        <div className="input-group">
          <input
            id="youtube-url"
            type="url"
            value={url}
            onChange={e => {
              setUrl(e.target.value)
              if (localError) setLocalError(null)
            }}
            placeholder="https://www.youtube.com/watch?v=..."
            aria-label="Paste a YouTube video URL"
            aria-describedby={displayError ? 'url-error' : undefined}
            aria-invalid={displayError ? 'true' : 'false'}
            disabled={loading}
            autoComplete="off"
            spellCheck="false"
          />

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading || !url.trim()}
            aria-label={loading ? 'Analysing video, please wait' : 'Analyse video'}
          >
            {loading ? (
              <>
                <span className="spinner" aria-hidden="true" />
                Analysing…
              </>
            ) : (
              <>
                <span aria-hidden="true">🔍</span>
                Analyse Video
              </>
            )}
          </button>
        </div>

        {displayError && (
          <div
            id="url-error"
            className="error-banner"
            role="alert"
            aria-live="assertive"
          >
            <span className="error-banner-icon" aria-hidden="true">⚠️</span>
            <span>{displayError}</span>
          </div>
        )}
      </form>
    </div>
  )
}