"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { dateBR } from "@/lib/format";
import { useSession } from "@/components/Session";
import { Notice, Spinner, useToast } from "@/components/ui";

export default function Config() {
  const { me, refresh } = useSession();
  const [setup, setSetup] = useState<any>(null);
  const [codigo, setCodigo] = useState("");
  const [sess, setSess] = useState<any[]>([]);
  const toast = useToast();
  const loadSess = () => api("/auth/sessions").then(setSess).catch(() => {});
  useEffect(() => { loadSess(); }, []);
  if (!me) return <Spinner />;
  const ativar = async () => {
    try { await api("/auth/mfa/enable", { body: { codigo } }); toast({ tone: "ok", text: "Autenticação em dois fatores ativada." }); setSetup(null); setCodigo(""); refresh(); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  const desativar = async () => {
    try { await api("/auth/mfa/disable", { body: { codigo } }); toast({ tone: "ok", text: "Verificação em duas etapas desativada." }); setCodigo(""); refresh(); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  return (
    <div className="max-w-3xl space-y-4">
      <h1 className="text-2xl font-extrabold">Configurações</h1>
      <div className="card p-5"><div className="font-bold">Perfil</div><div className="mt-2 text-sm">{me.user.nome} · {me.user.email} · papel: {me.user.papel}</div><div className="text-sm text-slate-500">Organização: {me.organizacao.nome}</div></div>
      <div className="card space-y-3 p-5">
        <div className="font-bold">Verificação em duas etapas</div>
        {me.user.mfa_ativo ? <>
          <Notice tone="ok">Verificação em duas etapas ativa. Para desativar, informe um código atual do aplicativo autenticador.</Notice>
          <div className="flex gap-2"><input className="input !w-40" inputMode="numeric" placeholder="Código" value={codigo} onChange={(e) => setCodigo(e.target.value)} /><button className="btn-danger" onClick={desativar}>Desativar</button></div>
        </> : setup ? <>
          <p className="text-sm">Adicione esta chave no seu aplicativo autenticador (Google Authenticator, Microsoft Authenticator, 1Password…) e informe o código gerado.</p>
          <code className="block break-all rounded-lg bg-slate-100 p-2 text-sm dark:bg-white/10">{setup.secret}</code>
          <a className="text-xs text-electric underline" href={setup.otpauth_uri}>Abrir no aplicativo autenticador (celular)</a>
          <div className="flex gap-2"><input className="input !w-40" inputMode="numeric" placeholder="Código" value={codigo} onChange={(e) => setCodigo(e.target.value)} /><button className="btn-primary" onClick={ativar}>Confirmar</button></div>
        </> : <button className="btn-primary" onClick={async () => setSetup(await api("/auth/mfa/setup", { method: "POST" }))}>Ativar verificação em duas etapas</button>}
      </div>
      <div className="card p-5"><div className="mb-2 font-bold">Sessões</div>
        <ul className="divide-y divide-slate-100 text-sm dark:divide-white/5">{sess.map((s) => <li key={s.id} className="flex items-center justify-between gap-2 py-2">
          <span className="min-w-0"><span className="block truncate">{s.user_agent || "Navegador"}</span><span className="text-xs text-slate-500">{s.ip || "—"} · {dateBR(s.criado_em)}{s.atual && " · sessão atual"}{s.revogado_em && " · encerrada"}</span></span>
          {!s.atual && !s.revogado_em && <button className="btn-ghost !py-1" onClick={async () => { await api(`/auth/sessions/${s.id}/revoke`, { method: "POST" }); loadSess(); }}>Encerrar</button>}</li>)}</ul></div>
    </div>
  );
}
