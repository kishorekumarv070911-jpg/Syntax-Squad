const API_BASE = 'http://127.0.0.1:8000/api/v1'

async function request(endpoint) {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    signal: AbortSignal.timeout(5000),
    cache: 'no-store',
  })

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }

  return response.json()
}

export function getHealth() {
  return request('/health')
}

export function getSpecification() {
  return request('/specification')
}