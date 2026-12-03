const BASE_URL = import.meta.env.VITE_API_BASE_URL

function getBaseUrl() {
  if (!BASE_URL) {
    throw new Error('VITE_API_BASE_URL is not configured.')
  }
  return BASE_URL.replace(/\/+$/, '')
}

export async function analyzeVideo(url) {
  const baseUrl = getBaseUrl()
  const response = await fetch(`${baseUrl}/api/analyze`, {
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

export async function evaluateAnswer(audioBlob, mimeType, question, index) {
  const baseUrl = getBaseUrl()
  const formData = new FormData()
  formData.append('audio', audioBlob, `answer_${index}.webm`)
  formData.append('question', question)
  formData.append('index', String(index))

  const response = await fetch(`${baseUrl}/api/evaluate`, {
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