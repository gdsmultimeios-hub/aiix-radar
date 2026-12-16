"use client";
import Link from "next/link";
import { FormEvent, useState } from "react";
import { api } from "@/lib/api";
import { Notice } from "@/components/ui";

export default function Recuperar() {
  const [email, setEmail] = useState("");
  const [etapa, setEtapa] = useState<"pedir" | "redefinir" | "ok">("pedir");
  const [token, setToken] = useState("");
  const [senha, setSenha] = useState("");
  const [msg, setMsg] = useState<{ tone: "error" | "info" | "warn"; text: string } | null>(null);
  const pedir = async (e: FormEvent) => {
    e.preventDefault(); setMsg(null);
    try {
      const r = await api<any>("/auth/password/forgot", { body: { email } });
      if (r.dev_token) { setToken(r.dev_token); setMsg({ tone: "warn", text: "Ambiente de desenvolvimento sem e-mail configurado: o código foi preenchido automaticamente." }); }
      else setMsg({ tone: "info", text: "Se o e-mail estiver cadastrado, você receberá um código válido por 1 hora." });
      setEtapa("redefinir");
    } catch (err: any) { setMsg({ tone: "error", text: err.message }); }
  };
  const redefinir = async (e: FormEvent) => {
    e.preventDefault(); setMsg(null);
    try { await api("/auth/password/reset", { body: { token, nova_senha: senha } }); setEtapa("ok"); }
    catch (err: any) { setMsg({ tone: "error", text: err.message }); }
  };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-extrabold">Recuperar senha</h2>
      {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
      {etapa === "pedir" && <form onSubmit={pedir} className="space-y-4">
        <div><label className="label" htmlFor="email">E-mail</label><input id="email" type="email" required className="input" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <button className="btn-primary w-full">Enviar código</button></form>}
      {etapa === "redefinir" && <form onSubmit={redefinir} className="space-y-4">
        <div><label className="label" htmlFor="token">Código recebido</label><input id="token" required className="input" value={token} onChange={(e) => setToken(e.target.value)} /></div>
        <div><label className="label" htmlFor="senha">Nova senha</label><input id="senha" type="password" required minLength={10} className="input" value={senha} onChange={(e) => setSenha(e.target.value)} /></div>
        <button className="btn-primary w-full">Redefinir senha</button></form>}
      {etapa === "ok" && <Notice tone="ok">Senha redefinida. Todas as sessões anteriores foram encerradas. <Link className="font-semibold underline" href="/login">Entrar</Link></Notice>}
      <p className="text-sm"><Link className="text-electric hover:underline" href="/login">Voltar para a tela de entrada</Link></p>
    </div>
  );
}
