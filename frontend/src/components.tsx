import type { DocStatus } from "./types";

export function Spinner({ className = "h-4 w-4" }: { className?: string }) {
  return <span role="status" aria-label="Loading" className={`inline-block animate-spin rounded-full border-2 border-brand-500 border-t-transparent ${className}`} />;
}

const BADGE: Record<DocStatus, string> = {
  processing: "bg-amber-100 text-amber-800", ready: "bg-emerald-100 text-emerald-800", failed: "bg-red-100 text-red-800",
};
export function StatusBadge({ status }: { status: DocStatus }) {
  return <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${BADGE[status]}`}>{status === "processing" && <Spinner className="h-3 w-3" />}{status}</span>;
}

export function ErrorBanner({ message, onClose }: { message: string | null; onClose?: () => void }) {
  if (!message) return null;
  return (
    <div role="alert" className="flex items-start justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      <span>{message}</span>{onClose && <button onClick={onClose} className="font-medium underline">Dismiss</button>}
    </div>
  );
}

export const Card = ({ children, className = "" }: { children: React.ReactNode; className?: string }) =>
  <div className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>{children}</div>;

export const fmtSize = (b: number) => (b > 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);
