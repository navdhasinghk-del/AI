/**
 * Summary
 * Displays the video title, summary, and transcript availability badge.
 *
 * Props:
 *   title: string
 *   summary: string
 *   hasTranscript: boolean
 */
export default function Summary({ title, summary, hasTranscript }) {
  return (
    <section
      className="summary-card"
      aria-label="Video summary"
      role="region"
    >
      <div className="summary-label">
        <span aria-hidden="true">📄</span>
        Video Summary
      </div>

      <h2 className="summary-title">{title}</h2>

      <p className="summary-text">{summary}</p>

      <div
        className="transcript-badge"
        aria-label={
          hasTranscript
            ? 'Full transcript was available for analysis'
            : 'No transcript available — analysis based on title and description'
        }
      >
        <span aria-hidden="true">{hasTranscript ? '✅' : 'ℹ️'}</span>
        {hasTranscript ? 'Analysed with full transcript' : 'Analysed from title & description'}
      </div>
    </section>
  )
}
