import { useState } from "react";
import { login } from "./auth";
import { ErrorBanner, Spinner } from "./components";

export default function Login({ onDone }: { onDone: () => void }) {
  const [u, setU] = useState(""); const [p, setP] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await login(u, p); onDone(); } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  };
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-50 to-slate-100 p-4">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-2xl bg-white p-8 shadow-lg">
        <h1 className="text-xl font-semibold">AI Research Intelligence</h1>
        <p className="text-sm text-slate-500">Sign in with the account your administrator created.</p>
        <ErrorBanner message={err} />
        <label className="block text-sm font-medium">Email
          <input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={u} onChange={(e) => setU(e.target.value)} autoComplete="username" required />
        </label>
        <label className="block text-sm font-medium">Password
          <input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" type="password" value={p} onChange={(e) => setP(e.target.value)} autoComplete="current-password" required />
        </label>
        <button disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 py-2 font-medium text-white hover:bg-brand-700 disabled:opacity-60">{busy && <Spinner className="h-4 w-4 border-white border-t-transparent" />}Sign in</button>
      </form>
    </div>
  );
}
