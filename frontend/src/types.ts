export type DocStatus = "processing" | "ready" | "failed";
export interface Doc { id: string; filename: string; status: DocStatus; error: string | null; pages: number; chunks: number; size_bytes: number; created_at: string }
export interface Citation { n: number; document_id: string; filename: string; page: number; snippet: string; score: number }
export interface Latency { rewrite_ms: number; retrieval_ms: number; generation_ms: number; total_ms: number }
export interface ChatResponse { conversation_id: string; answer: string; supported: boolean; citations: Citation[]; rewritten_query: string; latency: Latency }
export interface ConvSummary { id: string; title: string; updated_at: string }
export interface Msg { role: "user" | "assistant"; content: string; meta: { supported?: boolean; citations?: Citation[]; latency?: Latency }; created_at: string }
export interface Stats { documents: number; ready: number; chunks: number; conversations: number; mode: string; auth_mode: string }
