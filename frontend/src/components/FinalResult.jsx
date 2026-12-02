/**
 * FinalResult
 * Shows the viva session summary: each question, its score, and the overall average.
 *
 * Props:
 *   questions:    string[]
 *   evaluations:  Array<{ score: number, ... }>
 *   onRestart:    () => void
 */
export default function FinalResult({ questions, evaluations, onRestart }) {
  const total = evaluations.reduce((sum, e) => sum + e.score, 0)
  const average = (total / evaluations.length).toFixed(1)

  const avgClass =
    average >= 7 ? 'score-high' : average >= 4 ? 'score-mid' : 'score-low'

  function trophyEmoji() {
    if (average >= 8) return '🏆'
    if (average >= 6) return '🎖️'
    if (average >= 4) return '📚'
    return '💪'
  }

  return (
    <main
      className="container"
      role="main"
      aria-label="Viva session complete"
    >
      {/* Summary header */}
      <div className="final-card">
        <div className="final-trophy" aria-hidden="true">{trophyEmoji()}</div>
        <h2 className="final-title">Viva Complete!</h2>
        <p className="final-avg">
          Overall Score&ensp;
          <strong
            className={avgClass}
            aria-label={`Overall score: ${average} out of 10`}
          >
            {average}
          </strong>
          &ensp;/ 10
        </p>

        {/* Per-question results */}
        <ul className="final-results-list" aria-label="Question-by-question results">
          {questions.map((q, i) => {
            const ev = evaluations[i]
            const sc = ev ? ev.score : 0
            const pillClass = sc >= 7 ? 'score-high' : sc >= 4 ? 'score-mid' : 'score-low'
            return (
              <li key={i} className="final-result-item">
                <div className="final-result-q">
                  <span>Q{i + 1}</span>
                  {q}
                </div>
                <span
                  className={`final-score-pill ${pillClass}`}
                  aria-label={`Score: ${sc} out of 10`}
                >
                  {sc} / 10
                </span>
              </li>
            )
          })}
        </ul>

        <button
          className="btn btn-primary btn-lg"
          onClick={onRestart}
          aria-label="Start a new viva session with a different video"
        >
          <span aria-hidden="true">🔁</span>
          Start Over
        </button>
      </div>
    </main>
  )
}
