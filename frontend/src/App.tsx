import { useState } from "react";
import Chat from "./Chat";
import Dashboard from "./Dashboard";
import Library from "./Library";
import Login from "./Login";
import { AUTH_MODE, getToken, logout } from "./auth";

type Tab = "dashboard" | "library" | "chat";
const TABS: [Tab, string][] = [["dashboard", "Dashboard"], ["library", "Documents"], ["chat", "Chat"]];

export default function App() {
  const [tab, setTab] = useState<Tab>("dashboard");
  const [authed, setAuthed] = useState(AUTH_MODE === "local" || !!getToken());
  if (!authed) return <Login onDone={() => setAuthed(true)} />;
  return (
    <div className="mx-auto flex min-h-screen max-w-6xl flex-col px-4">
      <header className="flex flex-wrap items-center justify-between gap-3 py-5">
        <h1 className="text-lg font-semibold"><span className="text-brand-600">◆</span> AI Research Intelligence</h1>
        <nav className="flex gap-1 rounded-xl bg-white p-1 shadow-sm">
          {TABS.map(([t, l]) => <button key={t} onClick={() => setTab(t)} className={`rounded-lg px-4 py-1.5 text-sm font-medium ${tab === t ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-100"}`}>{l}</button>)}
        </nav>
        {AUTH_MODE === "cognito" && <button onClick={() => { logout(); setAuthed(false); }} className="text-sm text-slate-500 hover:underline">Sign out</button>}
      </header>
      <main className="flex-1 pb-8">
        {tab === "dashboard" && <Dashboard go={setTab} />}
        {tab === "library" && <Library />}
        {tab === "chat" && <Chat />}
      </main>
    </div>
  );
}
