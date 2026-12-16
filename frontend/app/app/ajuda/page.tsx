"use client";
import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";
import { Notice } from "@/components/ui";

const FAQ = [
  ["De onde vêm os dados?", "Da base pública de Dados Abertos do CNPJ da Receita Federal, carregada e atualizada periodicamente, e de consultas pontuais à BrasilAPI quando um CNPJ ainda não está na base. Cada informação mostra sua fonte."],
  ["Por que o faturamento aparece como 'estimado'?", "A Receita Federal não divulga faturamento. Sem fonte licenciada, mostramos a faixa compatível com o porte cadastral (ME, EPP, Demais), com confiança baixa. Nunca usamos capital social como faturamento."],
  ["Por que a localização é 'aproximada'?", "Sem um provedor de geocodificação autorizado, cada empresa é posicionada no centro do seu município. A busca por raio considera esse ponto."],
  ["O que consome créditos?", "Hoje, apenas a consulta de um CNPJ na fonte on-line quando ele não está na base local (1 crédito, sem nova cobrança por 30 dias). Busca, Radar Geográfico e exportação de listas não consomem créditos."],
  ["Como vocês tratam dados pessoais?", "Priorizamos dados empresariais. CPF não é armazenado; telefone e e-mail de MEI e e-mails pessoais não são exibidos nem exportados. Titulares podem exercer seus direitos pelo formulário abaixo."],
];

export default function Ajuda() {
  const [f, setF] = useState({ nome: "", email: "", tipo: "informacao", descricao: "" });
  const [ok, setOk] = useState("");
  const [erro, setErro] = useState("");
  const enviar = async () => {
    setErro("");
    try { const r = await api("/public/titulares", { body: f }); setOk(`Protocolo ${r.protocolo}. ${r.mensagem}`); } catch (e: any) { setErro(e.message); }
  };
  return (
    <div className="max-w-3xl space-y-4">
      <h1 className="text-2xl font-extrabold">Central de Ajuda</h1>
      <div className="card divide-y divide-slate-100 dark:divide-white/5">{FAQ.map(([q, a]) => <details key={q} className="p-4"><summary className="cursor-pointer font-semibold">{q}</summary><p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{a}</p></details>)}</div>
      <div className="card space-y-3 p-5" id="titular">
        <div className="font-bold">Canal do titular de dados (LGPD)</div>
        {ok ? <Notice tone="ok">{ok}</Notice> : <>
          {erro && <Notice tone="error">{erro}</Notice>}
          <div className="grid gap-2 md:grid-cols-2"><input className="input" placeholder="Nome" value={f.nome} onChange={(e) => setF({ ...f, nome: e.target.value })} /><input className="input" type="email" placeholder="E-mail" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
          <select className="input" value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value })} aria-label="Tipo de solicitação">
            <option value="informacao">Informação</option><option value="acesso">Acesso aos dados</option><option value="correcao">Correção</option><option value="exclusao">Exclusão</option><option value="oposicao">Oposição ao tratamento</option><option value="portabilidade">Portabilidade</option></select>
          <textarea className="input h-24" placeholder="Descreva sua solicitação" value={f.descricao} onChange={(e) => setF({ ...f, descricao: e.target.value })} />
          <button className="btn-primary" onClick={enviar}>Enviar solicitação</button></>}
      </div>
      <p className="text-sm"><Link className="text-electric underline" href="/privacidade">Política de Privacidade</Link> · <Link className="text-electric underline" href="/termos">Termos de Uso</Link></p>
    </div>
  );
}
