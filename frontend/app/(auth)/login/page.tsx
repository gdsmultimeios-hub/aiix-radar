"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useState } from "react";
import { api, ApiError, auth } from "@/lib/api";
import { Notice } from "@/components/ui";

function LoginForm() {
  const router = useRouter();
  const sp = useSearchParams();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [codigo, setCodigo] = useState("");
  const [mfa, setMfa] = useState(false);
  const [erro, setErro] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setErro(""); setLoading(true);
    try {
      const r = await api<{ access_token: string }>("/auth/login", { body: { email, senha, codigo_mfa: mfa ? codigo : undefined } });
      auth.set(r.access_token);
      router.replace("/app");
    } catch (err) {
      const e2 = err as ApiError;
      if ((e2.data as any)?.detail?.mfa_required) { setMfa(true); setErro(""); }
      else setErro(e2.message);
    } finally { setLoading(false); }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <div><h2 className="text-2xl font-extrabold">Entrar</h2><p className="text-sm text-slate-500">Acesse sua conta AIIX RADAR.</p></div>
      {sp.get("expirada") && <Notice tone="warn">Sua sessão expirou. Entre novamente.</Notice>}
      {erro && <Notice tone="error">{erro}</Notice>}
      <div><label className="label" htmlFor="email">E-mail</label><input id="email" type="email" required autoComplete="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
      <div><label className="label" htmlFor="senha">Senha</label><input id="senha" type="password" required autoComplete="current-password" className="input" value={senha} onChange={(e) => setSenha(e.target.value)} /></div>
      {mfa && <div><label className="label" htmlFor="codigo">Código do aplicativo autenticador</label><input id="codigo" inputMode="numeric" autoFocus className="input" value={codigo} onChange={(e) => setCodigo(e.target.value)} /></div>}
      <button className="btn-primary w-full" disabled={loading}>{loading ? "Entrando…" : "Entrar"}</button>
      <div className="flex justify-between text-sm"><Link className="text-electric hover:underline" href="/recuperar-senha">Esqueci minha senha</Link><Link className="text-electric hover:underline" href="/cadastro">Criar conta</Link></div>
    </form>
  );
}

export default function LoginPage() {
  return <Suspense><LoginForm /></Suspense>;
}
