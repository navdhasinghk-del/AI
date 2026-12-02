/**
 * Evaluation
 * Renders the structured evaluation returned by the backend.
 *
 * Props:
 *   evaluation: {
 *     transcription: string
 *     score: number
 *     weaknesses: string
 *     improvements: string
 *     ideal_answer: string
 *   }
 *   questionIndex: number
 */
export default function Evaluation({ evaluation, questionIndex }) {
  const { transcription, score, weaknesses, improvements, ideal_answer } = evaluation

  const scoreClass =
    score >= 7 ? 'score-high' : score >= 4 ? 'score-mid' : 'score-low'

  const scoreLabel =
    score >= 7 ? 'Good score' : score >= 4 ? 'Average score' : 'Low score'

  return (
    <section
      className="evaluation-card"
      role="region"
      aria-label={`Evaluation for question ${questionIndex + 1}`}
    >
      <div className="eval-header">
        <h3 className="eval-title">
          <span aria-hidden="true">📊</span> Evaluation — Question {questionIndex + 1}
        </h3>

        <div
          className={`score-badge ${scoreClass}`}
          role="img"
          aria-label={`${scoreLabel}: ${score} out of 10`}
        >
          <span className="score-num">{score}</span>
          <span style={{ fontSize: '0.85rem', opacity: 0.8 }}>&thinsp;/ 10</span>
        </div>
      </div>

      <div className="eval-section">
        <div className="eval-section-label">
          <span aria-hidden="true">🗣️</span> What you said
        </div>
        <div
          className="eval-section-content transcription"
          aria-label="Transcription of your answer"
        >
          {transcription || <em style={{ opacity: 0.6 }}>No speech detected</em>}
        </div>
      </div>

      <div className="eval-section">
        <div className="eval-section-label">
          <span aria-hidden="true">⚠️</span> Weaknesses
        </div>
        <div
          className="eval-section-content weaknesses"
          aria-label="Weaknesses in your answer"
        >
          {weaknesses}
        </div>
      </div>

      <div className="eval-section">
        <div className="eval-section-label">
          <span aria-hidden="true">💡</span> How to improve
        </div>
        <div
          className="eval-section-content improvements"
          aria-label="Suggestions to improve your answer"
        >
          {improvements}
        </div>
      </div>

      <div className="eval-section">
        <div className="eval-section-label">
          <span aria-hidden="true">✅</span> Ideal answer
        </div>
        <div
          className="eval-section-content ideal"
          aria-label="The ideal correct answer"
        >
          {ideal_answer}
        </div>
      </div>
    </section>
  )
}
