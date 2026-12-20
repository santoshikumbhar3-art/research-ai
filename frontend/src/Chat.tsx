import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Card, ErrorBanner, Spinner } from "./components";
import type { Citation, ConvSummary, Doc, Msg } from "./types";

function CitationChip({ c }: { c: Citation }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="text-xs">
      <button onClick={() => setOpen(!open)} className="rounded-full bg-brand-100 px-2 py-1 font-medium text-brand-700 hover:bg-brand-500 hover:text-white">[{c.n}] {c.filename} · p.{c.page}</button>
      {open && <p className="mt-1 rounded-lg bg-slate-100 p-2 text-slate-700">“{c.snippet}…”</p>}
    </div>
  );
}

function Bubble({ m }: { m: Msg }) {
  const user = m.role === "user"; const cites = m.meta.citations ?? [];
  return (
    <div className={`flex ${user ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[85%] space-y-2 rounded-2xl px-4 py-3 text-sm ${user ? "bg-brand-600 text-white" : "border border-slate-200 bg-white"}`}>
        <p className="whitespace-pre-wrap">{m.content}</p>
        {!user && m.meta.supported === false && <span className="inline-block rounded bg-amber-100 px-2 py-0.5 text-xs text-amber-800">No supporting passage found</span>}
        {cites.length > 0 && <div className="flex flex-wrap gap-2">{cites.map((c) => <CitationChip key={c.n} c={c} />)}</div>}
        {m.meta.latency && <p className="text-[11px] text-slate-400">{Math.round(m.meta.latency.total_ms)} ms (retrieval {Math.round(m.meta.latency.retrieval_ms)} ms)</p>}
      </div>
    </div>
  );
}

export default function Chat() {
  const [convs, setConvs] = useState<ConvSummary[]>([]); const [cid, setCid] = useState<string | undefined>();
  const [msgs, setMsgs] = useState<Msg[]>([]); const [docs, setDocs] = useState<Doc[]>([]); const [sel, setSel] = useState<string[]>([]);
  const [q, setQ] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const end = useRef<HTMLDivElement>(null);
  const refresh = () => api.conversations().then(setConvs).catch((e) => setErr(e.message));
  useEffect(() => { refresh(); api.documents().then((d) => setDocs(d.filter((x) => x.status === "ready"))).catch((e) => setErr(e.message)); }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, busy]);

  const open = async (id: string) => { try { const c = await api.conversation(id); setCid(id); setMsgs(c.messages); } catch (e) { setErr((e as Error).message); } };
  const fresh = () => { setCid(undefined); setMsgs([]); };
  const remove = async (id: string) => { await api.deleteConversation(id).catch((e) => setErr(e.message)); if (id === cid) fresh(); refresh(); };
  const send = async (e: React.FormEvent) => {
    e.preventDefault(); const question = q.trim(); if (!question || busy) return;
    setQ(""); setErr(null); setBusy(true);
    setMsgs((m) => [...m, { role: "user", content: question, meta: {}, created_at: "" }]);
    try {
      const r = await api.chat(question, cid, sel.length ? sel : undefined);
      setCid(r.conversation_id);
      setMsgs((m) => [...m, { role: "assistant", content: r.answer, meta: { supported: r.supported, citations: r.citations, latency: r.latency }, created_at: "" }]);
      refresh();
    } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  };
  const toggle = (id: string) => setSel((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  return (
    <div className="grid h-[calc(100vh-9rem)] gap-4 lg:grid-cols-[16rem_1fr]">
      <Card className="hidden space-y-4 overflow-y-auto lg:block">
        <button onClick={fresh} className="w-full rounded-lg bg-brand-600 py-2 text-sm font-medium text-white hover:bg-brand-700">New chat</button>
        <div><h3 className="mb-1 text-xs font-semibold uppercase text-slate-500">History</h3>
          <ul className="space-y-1">{convs.map((c) => <li key={c.id} className={`group flex items-center justify-between rounded px-2 py-1 text-sm ${c.id === cid ? "bg-brand-50" : "hover:bg-slate-100"}`}>
            <button className="truncate text-left" onClick={() => open(c.id)}>{c.title}</button><button aria-label="Delete conversation" onClick={() => remove(c.id)} className="hidden text-slate-400 hover:text-red-600 group-hover:block">✕</button></li>)}
            {convs.length === 0 && <li className="text-xs text-slate-400">No conversations yet</li>}</ul></div>
        <div><h3 className="mb-1 text-xs font-semibold uppercase text-slate-500">Limit to documents</h3>
          {docs.map((d) => <label key={d.id} className="flex items-center gap-2 py-0.5 text-sm"><input type="checkbox" checked={sel.includes(d.id)} onChange={() => toggle(d.id)} /><span className="truncate">{d.filename}</span></label>)}
          {docs.length === 0 && <p className="text-xs text-slate-400">No ready documents</p>}<p className="mt-1 text-[11px] text-slate-400">None selected = search all.</p></div>
      </Card>
      <div className="flex min-h-0 flex-col rounded-xl border border-slate-200 bg-slate-50">
        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {msgs.length === 0 && <p className="mt-10 text-center text-sm text-slate-400">Ask a question about your uploaded documents. Answers include citations with page numbers.</p>}
          {msgs.map((m, i) => <Bubble key={i} m={m} />)}
          {busy && <div className="flex items-center gap-2 text-sm text-slate-500"><Spinner /> Searching your documents…</div>}
          <div ref={end} />
        </div>
        <div className="space-y-2 border-t bg-white p-3"><ErrorBanner message={err} onClose={() => setErr(null)} />
          <form onSubmit={send} className="flex gap-2"><input value={q} onChange={(e) => setQ(e.target.value)} maxLength={2000} placeholder="Ask about your papers…" className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <button disabled={busy || !q.trim()} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50">Send</button></form></div>
      </div>
    </div>
  );
}
