// Talks to the FastAPI backend. All agent calls stream Server-Sent Events.
import type { AgentEvent, StreamMessage } from "./types";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// True when the frontend talks to a backend on this computer (development and E2E tests).
export const IS_LOCAL_API = /localhost|127\.0\.0\.1/.test(API_URL);

export async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
  return response.json() as Promise<T>;
}

export async function postJSON<T>(path: string, body: unknown = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
  return response.json() as Promise<T>;
}

/**
 * POST to an agent endpoint and read its event stream.
 * onEvent is called for every agent step as it arrives; the promise resolves
 * with the final reply (or rejects with the error message).
 *
 * We use fetch + a stream reader instead of EventSource because EventSource
 * only supports GET requests, and our agent endpoints are POST.
 */
export async function streamAgent(
  path: string,
  body: unknown,
  onEvent: (event: AgentEvent) => void,
): Promise<string> {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok || !response.body) {
    throw new Error(`The server returned ${response.status}.`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // SSE messages are separated by a blank line. Keep any incomplete tail.
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";

    for (const part of parts) {
      if (!part.startsWith("data: ")) continue;
      const message = JSON.parse(part.slice("data: ".length)) as StreamMessage;
      if (message.type === "event") onEvent(message.event);
      else if (message.type === "done") return message.reply;
      else throw new Error(message.message);
    }
  }
  throw new Error("The stream ended without a reply.");
}
