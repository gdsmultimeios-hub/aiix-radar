"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api, auth } from "@/lib/api";
import { Notice } from "@/components/ui";

export default function Cadastro() {
  const router = useRouter();
  const [f, setF] = useState({ nome: "", email: "", empresa: "", senha: "", aceite_termos: false });
  const [erro, setErro] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k: string, v: any) => setF((x) => ({ ...x, [k]: v }));
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErro(""); setLoading(true);
    try {
      const r = await api<{ access_token: string }>("/auth/register", { body: f });
      auth.set(r.access_token);
      router.replace("/app");
    } catch (err: any) { setErro(err.message); } finally { setLoading(false); }
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      <div><h2 className="text-2xl font-extrabold">Criar conta</h2><p className="text-sm text-slate-500">Comece o período de demonstração. Sem cartão de crédito.</p></div>
      {erro && <Notice tone="error">{erro}</Notice>}
      <div><label className="label" htmlFor="nome">Seu nome</label><input id="nome" required className="input" value={f.nome} onChange={(e) => set("nome", e.target.value)} /></div>
      <div><label className="label" htmlFor="empresa">Empresa</label><input id="empresa" required className="input" value={f.empresa} onChange={(e) => set("empresa", e.target.value)} /></div>
      <div><label className="label" htmlFor="email">E-mail corporativo</label><input id="email" type="email" required className="input" value={f.email} onChange={(e) => set("email", e.target.value)} /></div>
      <div><label className="label" htmlFor="senha">Senha</label><input id="senha" type="password" required minLength={10} autoComplete="new-password" className="input" value={f.senha} onChange={(e) => set("senha", e.target.value)} />
        <p className="mt-1 text-xs text-slate-500">Mínimo de 10 caracteres, com letras e números.</p></div>
      <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={f.aceite_termos} onChange={(e) => set("aceite_termos", e.target.checked)} />
        <span>Li e aceito os <Link href="/termos" target="_blank" className="text-electric underline">Termos de Uso</Link> e a <Link href="/privacidade" target="_blank" className="text-electric underline">Política de Privacidade</Link>.</span></label>
      <button className="btn-primary w-full" disabled={loading || !f.aceite_termos}>{loading ? "Criando conta…" : "Criar conta"}</button>
      <p className="text-center text-sm">Já tem conta? <Link className="text-electric hover:underline" href="/login">Entrar</Link></p>
    </form>
  );
}
