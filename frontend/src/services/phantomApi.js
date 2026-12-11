const BASE = "/phantom-api";

export async function apiRequest(
  endpoint,
  { method = "GET", body, token } = {}
) {
  const headers = {};

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${BASE}${endpoint}`, {
    method,
    headers,
    cache: "no-store",
    signal: AbortSignal.timeout(30000),
    body: body === undefined
      ? undefined
      : JSON.stringify(body),
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `Request failed: ${response.status}`
    );

    error.status = response.status;
    throw error;
  }

  if (data === null && response.status !== 204) {
    throw new Error("Backend returned a non-JSON response.");
  }
  return data;
}

export const phantomApi = {
  login: (username, password) =>
    apiRequest("/auth/login", {
      method: "POST",
      body: { username, password },
    }),

  me: (token) =>
    apiRequest("/auth/me", { token }),

  summary: (token) =>
    apiRequest("/security/summary", { token }),

  events: (token) =>
    apiRequest("/security/events", { token }),

  alerts: (token) =>
    apiRequest("/security/alerts", { token }),

  forensicSummary: (token) =>
    apiRequest("/security/forensic-summary", { token }),

  analyze: (questions, token) =>
    apiRequest("/forensics/analyze", {
      method: "POST",
      token,
      body: { submitted_questions: questions },
    }),

  auditTimeline: (token) =>
    apiRequest("/audit/timeline", { token }),

  auditVerify: (token) =>
    apiRequest("/audit/verify", { token }),

  trustees: (token) =>
    apiRequest("/trustees/status", { token }),

  releaseStatus: (token) =>
    apiRequest("/release/status", { token }),
};