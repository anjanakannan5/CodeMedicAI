const API_BASE = (import.meta.env.VITE_API_URL || "http://127.0.0.1:5000").replace(/\/$/, "");
const TOKEN_KEY = "codemedic_auth_token";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

function authHeaders(extra = {}) {
  const token = getStoredToken();
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function safeFetch(url, options = {}) {
  try {
    return await fetch(url, options);
  } catch {
    throw new Error(
      `Unable to reach CodeMedic API at ${API_BASE}. Make sure the backend server (python api.py) is running.`
    );
  }
}

export async function fetchHealth() {
  const res = await safeFetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error("Backend health check failed.");
  return res.json();
}

export async function fetchMe() {
  const res = await safeFetch(`${API_BASE}/auth/me`, { headers: authHeaders() });
  if (!res.ok) return { authenticated: false, user: null };
  return res.json();
}

export async function loginUser(username, password) {
  const res = await safeFetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || "Sign in failed.");
  setStoredToken(data.token);
  return data;
}

export async function registerUser(username, password) {
  const res = await safeFetch(`${API_BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || "Registration failed.");
  setStoredToken(data.token);
  return data;
}

export async function fetchSamples() {
  const res = await safeFetch(`${API_BASE}/samples`);
  if (!res.ok) throw new Error("Failed to load sample snippets.");
  return res.json();
}

export async function fetchHistory(limit = 30) {
  const res = await safeFetch(`${API_BASE}/history?limit=${limit}`, {
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to load history.");
  return res.json();
}

export async function clearHistory() {
  const res = await safeFetch(`${API_BASE}/history`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to clear history.");
  return res.json();
}

export async function fetchStats() {
  const res = await safeFetch(`${API_BASE}/stats`);
  if (!res.ok) throw new Error("Failed to load stats.");
  return res.json();
}

export async function streamDiagnosis(payload, onEvent) {
  const res = await safeFetch(`${API_BASE}/diagnose/stream`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });

  const contentType = res.headers.get("content-type") || "";

  if (!res.ok || contentType.includes("application/json")) {
    const data = await res.json();
    return { statusCode: res.status, result: data };
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finalResult = null;
  let finalStatusCode = 200;

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const chunk of events) {
      const dataLines = chunk
        .split("\n")
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim());

      if (!dataLines.length) continue;

      const parsed = JSON.parse(dataLines.join("\n"));
      if (onEvent) onEvent(parsed);

      if (parsed.stage === "complete") {
        finalResult = parsed.result;
        finalStatusCode = parsed.status_code || 200;
      } else if (parsed.stage === "error") {
        throw new Error(parsed.message || "Streaming error");
      }
    }
  }

  if (!finalResult) {
    throw new Error("Execution stream ended unexpectedly.");
  }

  return { statusCode: finalStatusCode, result: finalResult };
}
