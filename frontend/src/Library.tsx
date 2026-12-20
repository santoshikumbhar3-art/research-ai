import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Card, ErrorBanner, fmtSize, Spinner, StatusBadge } from "./components";
import type { Doc } from "./types";

export default function Library() {
  const [docs, setDocs] = useState<Doc[] | null>(null); const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false); const [drag, setDrag] = useState(false); const input = useRef<HTMLInputElement>(null);
  const load = useCallback(() => api.documents().then(setDocs).catch((e) => setErr(e.message)), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { // poll while anything is still processing
    if (!docs?.some((d) => d.status === "processing")) return;
    const t = setInterval(load, 1500); return () => clearInterval(t);
  }, [docs, load]);

  const upload = async (files: FileList | File[]) => {
    setBusy(true); setErr(null);
    for (const f of Array.from(files)) {
      if (!f.name.toLowerCase().endsWith(".pdf")) { setErr(`${f.name}: only PDF files are supported.`); continue; }
      try { await api.upload(f); } catch (e) { setErr(`${f.name}: ${(e as Error).message}`); }
    }
    setBusy(false); load();
  };
  const remove = async (d: Doc) => { if (!confirm(`Delete ${d.filename}? Its index entries are removed too.`)) return; try { await api.deleteDoc(d.id); load(); } catch (e) { setErr((e as Error).message); } };

  return (
    <div className="space-y-4">
      <ErrorBanner message={err} onClose={() => setErr(null)} />
      <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files); }}
        className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 text-center transition ${drag ? "border-brand-500 bg-brand-50" : "border-slate-300 bg-white"}`}>
        {busy ? <Spinner className="h-6 w-6" /> : <>
          <p className="font-medium">Drag & drop PDF research papers here</p>
          <button onClick={() => input.current?.click()} className="mt-3 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700">Choose files</button>
          <input ref={input} type="file" accept="application/pdf,.pdf" multiple hidden onChange={(e) => e.target.files && upload(e.target.files)} />
          <p className="mt-2 text-xs text-slate-500">Text-based PDFs only (no OCR). Max 25 MB each.</p></>}
      </div>
      <Card className="overflow-x-auto p-0">
        {!docs ? <div className="flex justify-center p-8"><Spinner className="h-6 w-6" /></div> : docs.length === 0 ? <p className="p-6 text-sm text-slate-500">Your library is empty.</p> :
          <table className="w-full text-sm"><thead className="border-b bg-slate-50 text-left text-slate-500"><tr><th className="p-3">Name</th><th>Status</th><th>Pages</th><th>Chunks</th><th>Size</th><th /></tr></thead>
            <tbody className="divide-y">{docs.map((d) => <tr key={d.id}><td className="max-w-xs truncate p-3 font-medium">{d.filename}{d.error && <div className="text-xs font-normal text-red-600">{d.error}</div>}</td>
              <td><StatusBadge status={d.status} /></td><td>{d.pages || "—"}</td><td>{d.chunks || "—"}</td><td>{fmtSize(d.size_bytes)}</td>
              <td className="pr-3 text-right"><button onClick={() => remove(d)} className="text-red-600 hover:underline">Delete</button></td></tr>)}</tbody></table>}
      </Card>
    </div>
  );
}
