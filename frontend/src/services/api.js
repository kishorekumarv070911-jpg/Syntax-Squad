
const API_BASE = 'http://127.0.0.1:8000/api'

async function request(endpoint, options = {}) {
  const {
    token,
    method = 'GET',
    body,
  } = options

  const headers = {
    Accept: 'application/json',
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    method,
    headers,
    body: body !== undefined
      ? JSON.stringify(body)
      : undefined,
    signal: AbortSignal.timeout(30000),
    cache: 'no-store',
  })

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }

  return response.json()
}

// System APIs

export function getHealth() {
  return request('/v1/health')
}

export function getSpecification() {
  return request('/v1/specification')
}

export function getDemoStatus() {
  return request('/demo/status')
}

// Authentication

export function login(username, password) {
  return request('/auth/login', {
    method: 'POST',
    body: { username, password },
  })
}

export function getCurrentUser(token) {
  return request('/auth/me', { token })
}

export function logout(token) {
  return request('/auth/logout', {
    method: 'POST',
    token,
  })
}

// Secure Release

export function getReleaseStatus(token) {
  return request('/release/status', { token })
}

export function getTrusteeStatus(token) {
  return request('/trustees/status', { token })
}

// Ghost Sentinel

export function getSecurityEvents(token) {
  return request('/security/events', { token })
}

export function getSecuritySummary(token) {
  return request('/security/summary', { token })
}

export function getSecurityAlerts(token) {
  return request('/security/alerts', { token })
}

// Forensic Intelligence

export function getForensicSummary(token) {
  return request('/forensics/summary', { token })
}

export function analyzeLeak(token, questions) {
  return request('/forensics/analyze', {
    method: 'POST',
    token,
    body: {
      submitted_questions: questions,
    },
  })
}

// Ghost Witness

export function createAuditCheckpoint(token) {
  return request('/audit/checkpoint', {
    method: 'POST',
    token,
  })
}

export function verifyAudit(token) {
  return request('/audit/verify', { token })
}

// Time Machine

export function getAuditTimeline(token) {
  return request('/audit/timeline', { token })
}


// Ghost QR issuance

export function issueCentreQR(token, centreId) {
  return request('/release/qr?include_image=true', {
    method: 'POST',
    token,
    body: {
      centre_id: centreId,
    },
  })
}

// Secure examination paper download

export async function downloadExamPaper(token, qrToken) {
  const response = await fetch(
    `${API_BASE}/release/authorize`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        qr_token: qrToken,
      }),
      cache: 'no-store',
      signal: AbortSignal.timeout(30000),
    }
  )

  if (!response.ok) {
    throw new Error(
      `Paper release rejected: HTTP ${response.status}`
    )
  }

  const paper = await response.blob()
  const url = URL.createObjectURL(paper)

  const link = document.createElement('a')
  link.href = url
  link.download = 'exam-paper.json'

  document.body.appendChild(link)
  link.click()
  link.remove()

  setTimeout(() => URL.revokeObjectURL(url), 1000)

  return {
    size_bytes: paper.size,
    status: 'DOWNLOADED',
  }
}


export function getOwnershipStatus(token) {
  return request('/ownership/status', { token });
}

export function revokeAccount(token, username) {
  return request('/ownership/revoke', {
    token,
    method: 'POST',
    body: { username }
  });
}

export function transferOwnership(token) {
  return request('/ownership/transfer', {
    token,
    method: 'POST'
  });
}
