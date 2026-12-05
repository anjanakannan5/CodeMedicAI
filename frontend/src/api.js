const API_BASE = (import.meta.env.VITE_API_URL || "http://127.0.0.1:5000").replace(/\/$/, "");

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error("Backend unreachable");
  return res.json();
}

export async function fetchSamples() {
  const res = await fetch(`${API_BASE}/samples`);
  if (!res.ok) throw new Error("Failed to load samples");
  return res.json();
}

export async function fetchHistory(limit = 30) {
  const res = await fetch(`${API_BASE}/history?limit=${limit}`);
  if (!res.ok) throw new Error("Failed to load history");
  return res.json();
}

export async function clearHistory() {
  const res = await fetch(`${API_BASE}/history`, { method: "DELETE" });
  if (!res.ok) throw new Error("Failed to clear history");
  return res.json();
}

export async function fetchStats() {
  const res = await fetch(`${API_BASE}/stats`);
  if (!res.ok) throw new Error("Failed to load stats");
  return res.json();
}

export async function streamDiagnosis(payload, onEvent) {
  const res = await fetch(`${API_BASE}/diagnose/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const contentType = res.headers.get("content-type") || "";

  // Validation / rate-limit JSON responses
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
    throw new Error("Diagnosis stream ended unexpectedly.");
  }

  return { statusCode: finalStatusCode, result: finalResult };
}
