import type { GeneratedDocResponse, TurnResponse } from "./types";

const API_BASE =
  (import.meta as unknown as { env?: { VITE_API_BASE_URL?: string } }).env?.VITE_API_BASE_URL ||
  "http://localhost:8000";

export function fullDocUrl(relativePath: string): string {
  return `${API_BASE}${relativePath}`;
}

export async function createSession(): Promise<{
  session_id: string;
  state: TurnResponse["state"];
  prompt_hi: string;
  prompt_en: string;
  audio_base64: string;
}> {
  const res = await fetch(`${API_BASE}/api/v1/session`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to start session");
  return res.json();
}

export async function deleteSession(sessionId: string): Promise<void> {
  await fetch(`${API_BASE}/api/v1/session/${sessionId}`, { method: "DELETE" });
}

export async function sendVoiceTurn(params: {
  sessionId: string;
  inputMode: "standard" | "long_narrative" | "helper_dictation";
  audioBlob?: Blob;
  textOverride?: string;
}): Promise<TurnResponse> {
  const form = new FormData();
  form.append("session_id", params.sessionId);
  form.append("input_mode", params.inputMode);
  if (params.textOverride) {
    form.append("text_override", params.textOverride);
  }
  if (params.audioBlob) {
    form.append("audio", params.audioBlob, "utterance.wav");
  }
  const res = await fetch(`${API_BASE}/api/v1/voice-turn`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || "Voice turn failed");
  }
  return res.json();
}

export async function editField(
  sessionId: string,
  fieldName: string,
  newValue: string
): Promise<Partial<TurnResponse>> {
  const res = await fetch(`${API_BASE}/api/v1/edit-field`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, field_name: fieldName, new_value: newValue }),
  });
  if (!res.ok) throw new Error("Failed to edit field");
  return res.json();
}

export async function confirmReadback(sessionId: string): Promise<Partial<TurnResponse>> {
  const res = await fetch(`${API_BASE}/api/v1/confirm-readback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, confirmed: true }),
  });
  if (!res.ok) throw new Error("Failed to confirm read-back");
  return res.json();
}

export async function generateDocument(sessionId: string): Promise<GeneratedDocResponse> {
  const res = await fetch(`${API_BASE}/api/v1/generate-document`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || "Document generation blocked");
  }
  return res.json();
}
