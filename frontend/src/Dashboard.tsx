import { useEffect, useState } from "react";
import { api } from "./api";
import { Card, ErrorBanner, Spinner, StatusBadge } from "./components";
import type { Doc, Stats } from "./types";

export default function Dashboard({ go }: { go: (t: "library" | "chat") => void }) {
  const [stats, setStats] = useState<Stats | null>(null); const [docs, setDocs] = useState<Doc[]>([]); const [err, setErr] = useState<string | null>(null);
  useEffect(() => { Promise.all([api.stats(), api.documents()]).then(([s, d]) => { setStats(s); setDocs(d.slice(0, 5)); }).catch((e) => setErr(e.message)); }, []);
  if (err) return <ErrorBanner message={err} />;
  if (!stats) return <div className="flex justify-center p-10"><Spinner className="h-6 w-6" /></div>;
  const tiles: [string, number][] = [["Documents", stats.documents], ["Ready to query", stats.ready], ["Indexed chunks", stats.chunks], ["Conversations", stats.conversations]];
  return (
    <div className="space-y-6">
      {stats.mode === "local" && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Running in <b>local development mode</b>: a lexical embedder and an extractive answerer stand in for Amazon Bedrock. Answers are sentence extracts, not generated text.
        </div>
      )}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">{tiles.map(([l, v]) => <Card key={l}><div className="text-3xl font-semibold">{v}</div><div className="text-sm text-slate-500">{l}</div></Card>)}</div>
      <Card>
        <div className="mb-3 flex items-center justify-between"><h2 className="font-semibold">Recent documents</h2><button onClick={() => go("library")} className="text-sm text-brand-600 hover:underline">Manage</button></div>
        {docs.length === 0 ? <p className="text-sm text-slate-500">No documents yet. Upload a PDF to get started.</p> :
          <ul className="divide-y">{docs.map((d) => <li key={d.id} className="flex items-center justify-between py-2 text-sm"><span className="truncate">{d.filename}</span><StatusBadge status={d.status} /></li>)}</ul>}
        <button onClick={() => go("chat")} disabled={stats.ready === 0} className="mt-4 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50">Ask a question</button>
      </Card>
    </div>
  );
}
