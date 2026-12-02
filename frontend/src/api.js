/**
 * api.js
 * Thin wrappers around the backend API endpoints.
 * Both functions throw a plain Error with a human-readable message on failure.
 */

const BASE_URL = 'https://ai-72ik.onrender.com'

/**
 * Analyse a YouTube video — returns title, summary, and 3 questions.
 *
 * @param {string} url  YouTube video URL
 * @returns {Promise<{ title: string, summary: string, questions: string[], has_transcript: boolean }>}
 */
export async function analyzeVideo(url) {
  const response = await fetch(`${BASE_URL}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })

  if (!response.ok) {
    let detail = `Server error (${response.status})`
    try {
      const json = await response.json()
      if (json.detail) detail = json.detail
    } catch (_) {}
    throw new Error(detail)
  }

  return response.json()
}

/**
 * Evaluate a recorded spoken answer.
 *
 * @param {Blob}   audioBlob  Recorded audio blob
 * @param {string} mimeType   MIME type (e.g. 'audio/webm;codecs=opus')
 * @param {string} question   The viva question being answered
 * @param {number} index      Question index (0, 1, or 2)
 * @returns {Promise<{ transcription, score, weaknesses, improvements, ideal_answer }>}
 */
export async function evaluateAnswer(audioBlob, mimeType, question, index) {
  const formData = new FormData()
  formData.append('audio', audioBlob, `answer_${index}.webm`)
  formData.append('question', question)
  formData.append('index', String(index))

  const response = await fetch(`${BASE_URL}/api/evaluate`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    let detail = `Server error (${response.status})`
    try {
      const json = await response.json()
      if (json.detail) detail = json.detail
    } catch (_) {}
    throw new Error(detail)
  }

  return response.json()
}