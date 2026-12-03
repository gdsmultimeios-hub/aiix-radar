"use client";
import { AlertTriangle, CheckCircle2, Info, Loader2, X } from "lucide-react";
import { createContext, ReactNode, useCallback, useContext, useState } from "react";

// ---------- Indicador de confiabilidade (cores do item 27 do escopo) ----------
const CONF: Record<string, { cls: string; label: string }> = {
  confirmado: { cls: "bg-ok/15 text-green-700 dark:text-green-300", label: "Confirmado" },
  confirmada: { cls: "bg-ok/15 text-green-700 dark:text-green-300", label: "Confirmada" },
  fonte_identificada: { cls: "bg-electric/15 text-blue-700 dark:text-blue-300", label: "Fonte identificada" },
  receita_federal: { cls: "bg-electric/15 text-blue-700 dark:text-blue-300", label: "Receita Federal" },
  estimado: { cls: "bg-estimate/20 text-amber-700 dark:text-amber-300", label: "Estimado" },
  aproximada: { cls: "bg-estimate/20 text-amber-700 dark:text-amber-300", label: "Aproximada" },
  nao_identificado: { cls: "bg-slate-200 text-slate-600 dark:bg-white/10 dark:text-slate-300", label: "Não identificado" },
  pendente: { cls: "bg-slate-200 text-slate-600 dark:bg-white/10 dark:text-slate-300", label: "Pendente" },
  conflitante: { cls: "bg-alert/15 text-red-700 dark:text-red-300", label: "Conflitante" },
  demo: { cls: "bg-fuchsia-500/15 text-fuchsia-700 dark:text-fuchsia-300", label: "DEMONSTRATIVO (fictício)" },
};

export function Badge({ kind, label, title }: { kind: string; label?: string; title?: string }) {
  const c = CONF[kind] || CONF.pendente;
  return <span title={title} className={`chip ${c.cls}`}>{label || c.label}</span>;
}

export function Spinner({ label = "Carregando…" }: { label?: string }) {
  return <div role="status" className="flex items-center gap-2 p-6 text-sm text-slate-500"><Loader2 className="h-4 w-4 animate-spin" />{label}</div>;
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "error" | "ok"; children: ReactNode }) {
  const map = {
    info: ["border-electric/30 bg-electric/5 text-blue-900 dark:text-blue-100", Info],
    warn: ["border-estimate/40 bg-estimate/10 text-amber-900 dark:text-amber-100", AlertTriangle],
    error: ["border-alert/40 bg-alert/10 text-red-900 dark:text-red-100", AlertTriangle],
    ok: ["border-ok/40 bg-ok/10 text-green-900 dark:text-green-100", CheckCircle2],
  } as const;
  const [cls, Icon] = map[tone];
  return <div role={tone === "error" ? "alert" : undefined} className={`flex gap-2 rounded-xl border px-3 py-2 text-sm ${cls}`}><Icon className="mt-0.5 h-4 w-4 shrink-0" /><div>{children}</div></div>;
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="p-10 text-center"><div className="font-semibold">{title}</div><div className="mt-1 text-sm text-slate-500">{children}</div></div>;
}

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" role="dialog" aria-modal="true" aria-label={title} onClick={onClose}>
      <div className="card w-full max-w-lg p-5" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between"><h2 className="text-lg font-bold">{title}</h2>
          <button className="rounded-lg p-1 hover:bg-slate-100 dark:hover:bg-white/10" onClick={onClose} aria-label="Fechar"><X className="h-5 w-5" /></button></div>
        {children}
      </div>
    </div>
  );
}

// ---------- Toasts ----------
type Toast = { id: number; tone: "ok" | "error" | "info"; text: string };
const ToastCtx = createContext<(t: Omit<Toast, "id">) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((t: Omit<Toast, "id">) => {
    const id = Date.now() + Math.random();
    setItems((x) => [...x, { ...t, id }]);
    setTimeout(() => setItems((x) => x.filter((i) => i.id !== id)), 5000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="fixed bottom-4 right-4 z-[60] flex w-80 flex-col gap-2" aria-live="polite">
        {items.map((t) => <Notice key={t.id} tone={t.tone === "info" ? "info" : t.tone}>{t.text}</Notice>)}
      </div>
    </ToastCtx.Provider>
  );
}

export function Stat({ label, value, hint, pending }: { label: string; value: ReactNode; hint?: string; pending?: string }) {
  return (
    <div className="card p-4">
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div>
      {pending ? <div className="mt-2 flex items-center gap-2"><span className="text-2xl font-bold text-slate-300 dark:text-slate-600">—</span><Badge kind="pendente" label={pending} /></div>
        : <div className="mt-1 text-2xl font-extrabold text-navy dark:text-white">{value}</div>}
      {hint && <div className="mt-1 text-xs text-slate-500">{hint}</div>}
    </div>
  );
}
