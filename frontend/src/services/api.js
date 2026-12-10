const API_BASE = 'http://127.0.0.1:8000/api/v1'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiRequest(
  endpoint,
  {
    method = 'GET',
    body,
    token,
    timeout = 30000,
    acceptedStatuses = [],
  } = {},
) {
  if (!endpoint.startsWith('/') || endpoint.startsWith('//')) {
    throw new Error('Invalid API endpoint')
  }

  const headers = {
    Accept: 'application/json',
  }

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch((endpoint === "/health" || endpoint === "/specification") ? `/api/v1${endpoint}` : `${API_BASE}${endpoint}`, {
    method,
    headers,
    body: body === undefined
      ? undefined
      : JSON.stringify(body),
    signal: AbortSignal.timeout(timeout),
    cache: 'no-store',
    redirect: 'error',
  })

  if (
    !response.ok &&
    !acceptedStatuses.includes(response.status)
  ) {
    throw new ApiError(
      `API request failed (${response.status})`,
      response.status,
    )
  }

  if (response.status === 204) {
    return null
  }

  return response.json()
}


// Existing dashboard APIs

export function getHealth() {
  return apiRequest('/health', {
    timeout: 5000,
    acceptedStatuses: [503],
  })
}

export function getSpecification() {
  return apiRequest('/specification', {
    timeout: 5000,
  })
}
