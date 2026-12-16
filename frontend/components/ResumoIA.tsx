"use client";
import { RefreshCw, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { dateBR } from "@/lib/format";
import { Notice } from "@/components/ui";

// Resumo executivo da empresa gerado pelo Agente AIIX (IA). 1 crédito por empresa a cada 30 dias.
export function ResumoIA({ cnpj, demonstrativo }: { cnpj: string; demonstrativo?: boolean }) {
  const [ia, setIa] = useState<boolean | null>(null);
  const [r, setR] = useState<any>(null);
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(false);
  useEffect(() => { api("/agent/status").then((s) => setIa(s.ia_disponivel)).catch(() => setIa(false)); }, []);
  if (ia === null || demonstrativo) return null;
  const gerar = async (novo = false) => {
    setCarregando(true); setErro("");
    try { setR(await api(`/agent/resumo/${cnpj}${novo ? "?novo=true" : ""}`, { method: "POST" })); }
    catch (e: any) { setErro(e.message); } finally { setCarregando(false); }
  };
  const lista = (titulo: string, itens: string[]) => itens?.length > 0 && (
    <div><div className="label">{titulo}</div><ul className="ml-5 list-disc text-sm">{itens.map((x) => <li key={x}>{x}</li>)}</ul></div>);
  return (
    <div className="card p-5">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="flex items-center gap-2 font-bold"><Sparkles className="h-5 w-5 text-electric" />Resumo executivo (Agente AIIX)</h2>
        <div className="ml-auto print:hidden">
          {!ia ? <span className="text-xs text-slate-500">Disponível quando o provedor de IA estiver configurado.</span>
            : !r ? <button className="btn-primary" disabled={carregando} onClick={() => gerar()}>{carregando ? "Gerando…" : "Gerar resumo com IA"}</button>
            : <button className="btn-ghost" disabled={carregando} onClick={() => gerar(true)}><RefreshCw className={`h-4 w-4 ${carregando ? "animate-spin" : ""}`} />Gerar de novo</button>}
        </div>
      </div>
      {ia && !r && !erro && <p className="mt-2 text-sm text-slate-500">A IA lê os dados oficiais desta empresa e prepara um resumo para a sua abordagem comercial. Custa 1 crédito (sem nova cobrança por 30 dias).</p>}
      {erro && <div className="mt-3"><Notice tone="error">{erro}</Notice></div>}
      {r && <div className="mt-3 space-y-3">
        <p className="text-sm">{r.resumo}</p>
        {lista("Pontos para a abordagem", r.pontos_comerciais)}
        {lista("Perguntas para o primeiro contato", r.perguntas_para_abordagem)}
        {lista("O que ainda precisa ser verificado", r.lacunas)}
        <div className="text-xs text-slate-500">Gerado por IA em {dateBR(r.gerado_em)} a partir dos dados da Receita Federal{r.do_cache ? " (resumo guardado, sem nova cobrança)" : r.creditos_cobrados ? ` · ${r.creditos_cobrados} crédito cobrado` : ""}. Confira antes de usar.</div>
      </div>}
    </div>
  );
}
