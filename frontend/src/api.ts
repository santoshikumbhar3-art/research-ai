import { AUTH_MODE, getToken, logout } from "./auth";
import type { ChatResponse, ConvSummary, Doc, Msg, Stats } from "./types";

const BASE = (import.meta.env.VITE_API_URL as string) || "";

export class ApiError extends Error { constructor(public status: number, message: string) { super(message); } }

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData) && init.body) headers.set("Content-Type", "application/json");
  let res: Response;
  try { res = await fetch(`${BASE}${path}`, { ...init, headers }); }
  catch { throw new ApiError(0, "Cannot reach the server. Is the backend running?"); }
  if (res.status === 401 && AUTH_MODE === "cognito") { logout(); window.location.reload(); }
  if (!res.ok) {
    let detail = res.statusText;
    try { const b = await res.json(); detail = typeof b.detail === "string" ? b.detail : JSON.stringify(b.detail); } catch { /* ignore */ }
    throw new ApiError(res.status, detail);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const api = {
  stats: () => req<Stats>("/api/stats"),
  documents: () => req<Doc[]>("/api/documents"),
  upload: (file: File) => { const f = new FormData(); f.append("file", file); return req<Doc>("/api/documents", { method: "POST", body: f }); },
  deleteDoc: (id: string) => req<void>(`/api/documents/${id}`, { method: "DELETE" }),
  chat: (question: string, conversation_id?: string, document_ids?: string[]) =>
    req<ChatResponse>("/api/chat", { method: "POST", body: JSON.stringify({ question, conversation_id, document_ids }) }),
  conversations: () => req<ConvSummary[]>("/api/conversations"),
  conversation: (id: string) => req<{ id: string; title: string; messages: Msg[] }>(`/api/conversations/${id}`),
  deleteConversation: (id: string) => req<void>(`/api/conversations/${id}`, { method: "DELETE" }),
};
