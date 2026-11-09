import type { LiveAnswer } from "../types";

const BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");
const ASK_TIMEOUT_MS = 120_000;

export type LiveErrorKind = "timeout" | "network" | "database" | "search" | "model" | "service" | "response";

export class LiveRequestError extends Error {
  readonly kind: LiveErrorKind;

  constructor(kind: LiveErrorKind, message: string) {
    super(message);
    this.name = "LiveRequestError";
    this.kind = kind;
  }
}

function responseError(status: number, body: unknown): LiveRequestError {
  const detail = body && typeof body === "object" && "detail" in body && typeof body.detail === "string"
    ? body.detail : "";
  if (status === 408 || status === 504) {
    return new LiveRequestError("timeout", "The answer service timed out. It may still be processing the request.");
  }
  if (status === 503 && /neo4j/i.test(detail)) {
    return new LiveRequestError("database", "The graph database is unavailable. Start Neo4j and try again.");
  }
  if (status === 503 && /qdrant|embedding corpus/i.test(detail)) {
    return new LiveRequestError("search", "Text search is unavailable. Check Qdrant and the local embedding corpus, then try again.");
  }
  if (status === 502) {
    return new LiveRequestError("model", "The answer model is unavailable. Check its connection and try again.");
  }
  if (status === 429) {
    return new LiveRequestError("service", detail || "The demo request limit was reached. Wait briefly before trying again.");
  }
  if (status === 503) {
    return new LiveRequestError("service", detail || "The local answer service is not ready. Check its configuration and try again.");
  }
  return new LiveRequestError("response", status === 422
    ? detail || "The question could not be accepted. Edit it and try again."
    : `The answer service returned HTTP ${status}. Try again after checking the API.`);
}

async function requestLive(endpoint: "ask" | "explore", question: string, signal: AbortSignal, timeoutMs = ASK_TIMEOUT_MS): Promise<LiveAnswer> {
  const request = new AbortController();
  const cancel = () => request.abort();
  if (signal.aborted) request.abort();
  else signal.addEventListener("abort", cancel, { once: true });
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    request.abort();
  }, timeoutMs);
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(`${BASE}/${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal: request.signal,
    });
    body = await response.json().catch(() => null);
  } catch (error) {
    if (signal.aborted) throw error;
    if (timedOut) throw new LiveRequestError("timeout", "This question took more than two minutes. The server may still be processing it; check the local API before retrying.");
    throw new LiveRequestError("network", "The local API could not be reached. Start it and try again.");
  } finally {
    clearTimeout(timer);
    signal.removeEventListener("abort", cancel);
  }

  if (!response.ok) {
    throw responseError(response.status, body);
  }
  if (
    !body || typeof body !== "object" || !("schema_version" in body) || body.schema_version !== "1.0" ||
    !("question" in body) || body.question !== question || !("Answer" in body) ||
    !body.Answer || typeof body.Answer !== "object" || !("status" in body.Answer) ||
    !("text" in body.Answer) || !("statements" in body.Answer) || !Array.isArray(body.Answer.statements) ||
    !("Sources" in body) || !Array.isArray(body.Sources) || !("Entities" in body) || !Array.isArray(body.Entities) ||
    !("Relationships" in body) || !Array.isArray(body.Relationships) ||
    !("Conflicts" in body) || !Array.isArray(body.Conflicts) ||
    !("Retrieval" in body) || !body.Retrieval || typeof body.Retrieval !== "object" ||
    !("Generation" in body) || !body.Generation || typeof body.Generation !== "object"
  ) {
    throw new LiveRequestError("response", "The API returned an unexpected answer format.");
  }
  return body as LiveAnswer;
}

export function askLive(question: string, signal: AbortSignal, timeoutMs = ASK_TIMEOUT_MS): Promise<LiveAnswer> {
  return requestLive("ask", question, signal, timeoutMs);
}

export function exploreLive(question: string, signal: AbortSignal, timeoutMs = ASK_TIMEOUT_MS): Promise<LiveAnswer> {
  return requestLive("explore", question, signal, timeoutMs);
}
