"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, num, RAIOS } from "@/lib/format";
import { Notice } from "@/components/ui";

export function PlansSection() {
  const [plans, setPlans] = useState<any[]>([]);
  const [erro, setErro] = useState(false);
  useEffect(() => { api("/public/plans").then(setPlans).catch(() => setErro(true)); }, []);
  if (erro) return <p className="mt-4 text-sm text-slate-500">Não foi possível carregar os planos agora.</p>;
  return (
    <div className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {plans.map((p) => (
        <div key={p.slug} className={`card flex flex-col p-6 ${p.slug === "professional" ? "ring-2 ring-electric" : ""}`}>
          <div className="font-bold">{p.nome}</div>
          <div className="mt-2 text-3xl font-extrabold">{brl(Number(p.preco_mensal), false)}<span className="text-sm font-normal text-slate-500">/mês</span></div>
          <div className="mt-2 text-sm text-slate-500">{p.max_usuarios} usuário(s) · {num(p.creditos_mensais)} créditos/mês</div>
          <div className="flex-1" />
          <Link href={p.slug === "enterprise" ? "#contato" : "/cadastro"} className={`${p.slug === "professional" ? "btn-primary" : "btn-ghost"} mt-5`}>{p.slug === "enterprise" ? "Falar com vendas" : "Começar"}</Link>
        </div>))}
    </div>
  );
}

export function LandingDemo() {
  // Demonstração interativa da experiência (ilustrativa: não executa consulta nem mostra empresas)
  const [raio, setRaio] = useState(150);
  const [segs, setSegs] = useState<string[]>(["Metalurgia"]);
  const opts = ["Metalurgia", "Cosméticos", "Materiais elétricos", "Embalagens", "Alimentos"];
  return (
    <div className="card grid gap-6 p-6 md:grid-cols-2">
      <div className="space-y-4">
        <div className="text-lg font-bold">Experimente montar uma pesquisa</div>
        <div><div className="label">Origem</div><div className="input">Alphaville, Barueri/SP</div></div>
        <div><div className="label">Raio: {raio} km</div><input type="range" min={0} max={RAIOS.length - 1} value={RAIOS.indexOf(raio)} onChange={(e) => setRaio(RAIOS[Number(e.target.value)])} className="w-full" aria-label="Raio" /></div>
        <div><div className="label">Segmentos</div><div className="flex flex-wrap gap-1.5">{opts.map((o) => <button key={o} onClick={() => setSegs((s) => (s.includes(o) ? s.filter((x) => x !== o) : [...s, o]))} className={`chip border ${segs.includes(o) ? "border-electric bg-electric text-white" : "border-slate-300 dark:border-white/15"}`}>{o}</button>)}</div></div>
        <Link href="/cadastro" className="btn-primary">Ver resultados reais</Link>
        <p className="text-xs text-slate-500">Demonstração ilustrativa da interface. Os resultados reais aparecem após o cadastro.</p>
      </div>
      <div className="radar-bg relative flex aspect-square items-center justify-center overflow-hidden rounded-2xl">
        <div className="absolute rounded-full border-2 border-dashed border-cyan/70 bg-electric/10 transition-all duration-500" style={{ width: `${Math.min(95, 20 + Math.log10(raio) * 25)}%`, height: `${Math.min(95, 20 + Math.log10(raio) * 25)}%` }} />
        <div className="h-3 w-3 rounded-full bg-cyan shadow-[0_0_20px_#00D4FF]" />
        <div className="absolute bottom-3 left-3 rounded-lg bg-black/40 px-3 py-1 text-xs text-white">{segs.join(", ") || "Todos os segmentos"} · {raio} km</div>
      </div>
    </div>
  );
}

export function ContactForm() {
  const [f, setF] = useState({ nome: "", email: "", empresa: "", telefone: "", interesse: "demonstracao", mensagem: "", consentimento: false });
  const [ok, setOk] = useState("");
  const [erro, setErro] = useState("");
  const enviar = async (e: React.FormEvent) => {
    e.preventDefault(); setErro("");
    try { const r = await api("/public/contact", { body: f }); setOk(r.mensagem); } catch (err: any) { setErro(err.message); }
  };
  if (ok) return <div className="mt-6"><Notice tone="ok">{ok}</Notice></div>;
  return (
    <form onSubmit={enviar} className="card mt-6 grid gap-3 p-6 md:grid-cols-2">
      {erro && <div className="md:col-span-2"><Notice tone="error">{erro}</Notice></div>}
      <input required className="input" placeholder="Nome" value={f.nome} onChange={(e) => setF({ ...f, nome: e.target.value })} aria-label="Nome" />
      <input required type="email" className="input" placeholder="E-mail corporativo" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} aria-label="E-mail" />
      <input className="input" placeholder="Empresa" value={f.empresa} onChange={(e) => setF({ ...f, empresa: e.target.value })} aria-label="Empresa" />
      <input className="input" placeholder="Telefone comercial" value={f.telefone} onChange={(e) => setF({ ...f, telefone: e.target.value })} aria-label="Telefone" />
      <select className="input md:col-span-2" value={f.interesse} onChange={(e) => setF({ ...f, interesse: e.target.value })} aria-label="Interesse">
        <option value="demonstracao">Agendar demonstração</option><option value="enterprise">Proposta plano Corporativo</option><option value="contato">Outro assunto</option></select>
      <textarea className="input h-24 md:col-span-2" placeholder="Mensagem (opcional)" value={f.mensagem} onChange={(e) => setF({ ...f, mensagem: e.target.value })} aria-label="Mensagem" />
      <label className="flex items-start gap-2 text-sm md:col-span-2"><input type="checkbox" className="mt-1" checked={f.consentimento} onChange={(e) => setF({ ...f, consentimento: e.target.checked })} />Autorizo o Grupo GDS a entrar em contato sobre o AIIX RADAR. Veja a <Link href="/privacidade" className="text-electric underline">Política de Privacidade</Link>.</label>
      <button className="btn-primary md:col-span-2" disabled={!f.consentimento}>Enviar</button>
    </form>
  );
}
