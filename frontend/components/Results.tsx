"use client";
import { LayoutGrid, ListPlus, Table2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, faixaFaturamento } from "@/lib/format";
import { Badge, Modal, Notice, useToast } from "./ui";

export type Company = any;

export function FatBadge({ f }: { f: any }) {
  const title = f.classificacao === "estimado" ? `Estimado (${f.metodo === "faixa_porte_cadastral" ? "faixa do porte cadastral" : f.metodo}), confiança ${Math.round((f.confianca || 0) * 100)}%` : f.classificacao === "confirmado" ? `Fonte: ${f.fonte}` : "Sem fonte de faturamento";
  return <span className="inline-flex flex-col gap-0.5"><span className="text-xs font-medium">{faixaFaturamento(f)}</span><Badge kind={f.classificacao} title={title} /></span>;
}

export function AddToListModal({ open, onClose, cnpjs }: { open: boolean; onClose: () => void; cnpjs: string[] }) {
  const [lists, setLists] = useState<any[]>([]);
  const [nova, setNova] = useState("");
  const [erro, setErro] = useState("");
  const toast = useToast();
  useEffect(() => { if (open) api("/lists").then(setLists).catch((e) => setErro(e.message)); }, [open]);
  const add = async (id: string, nome: string) => {
    try {
      const r = await api(`/lists/${id}/items`, { body: { cnpjs } });
      toast({ tone: "ok", text: `${r.adicionados} empresa(s) adicionada(s) à lista "${nome}".` });
      onClose();
    } catch (e: any) { setErro(e.message); }
  };
  const criar = async () => {
    if (nova.trim().length < 2) return;
    try { const l = await api("/lists", { body: { nome: nova.trim() } }); await add(l.id, l.nome); setNova(""); } catch (e: any) { setErro(e.message); }
  };
  return (
    <Modal open={open} onClose={onClose} title={`Adicionar ${cnpjs.length} empresa(s) à lista`}>
      {erro && <Notice tone="error">{erro}</Notice>}
      <div className="max-h-64 space-y-1 overflow-y-auto">
        {lists.map((l) => <button key={l.id} className="flex w-full justify-between rounded-xl px-3 py-2 text-left text-sm hover:bg-slate-100 dark:hover:bg-white/10" onClick={() => add(l.id, l.nome)}><span>{l.nome}</span><span className="text-slate-500">{l.empresas}</span></button>)}
        {!lists.length && <p className="text-sm text-slate-500">Você ainda não tem listas.</p>}
      </div>
      <div className="mt-4 flex gap-2"><input className="input" placeholder="Nova lista" value={nova} onChange={(e) => setNova(e.target.value)} onKeyDown={(e) => e.key === "Enter" && criar()} /><button className="btn-primary" onClick={criar}>Criar e adicionar</button></div>
    </Modal>
  );
}

export function Results({ rows, showDistance = false, selectable = true, actions }: { rows: Company[]; showDistance?: boolean; selectable?: boolean; actions?: (r: Company) => React.ReactNode }) {
  const [sel, setSel] = useState<string[]>([]);
  const [view, setView] = useState<"tabela" | "cards">("tabela");
  const [modal, setModal] = useState(false);
  useEffect(() => setSel([]), [rows]);
  const all = rows.length > 0 && sel.length === rows.length;
  const toggle = (c: string) => setSel((s) => (s.includes(c) ? s.filter((x) => x !== c) : [...s, c]));
  return (
    <div>
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 px-4 py-2 dark:border-white/10">
        {selectable && <><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={all} onChange={() => setSel(all ? [] : rows.map((r) => r.cnpj))} aria-label="Selecionar todas" />Selecionar página</label>
          <button className="btn-ghost !py-1" disabled={!sel.length} onClick={() => setModal(true)}><ListPlus className="h-4 w-4" />Adicionar à lista ({sel.length})</button></>}
        <div className="ml-auto flex gap-1" role="group" aria-label="Visualização">
          <button className={`rounded-lg p-1.5 ${view === "tabela" ? "bg-electric text-white" : ""}`} onClick={() => setView("tabela")} aria-label="Tabela"><Table2 className="h-4 w-4" /></button>
          <button className={`rounded-lg p-1.5 ${view === "cards" ? "bg-electric text-white" : ""}`} onClick={() => setView("cards")} aria-label="Cartões"><LayoutGrid className="h-4 w-4" /></button>
        </div>
      </div>
      {view === "tabela" ? (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-white/5"><tr>
              {selectable && <th className="w-8 px-3 py-2" />}
              <th className="px-3 py-2">Empresa</th><th className="px-3 py-2">Atividade principal</th><th className="px-3 py-2">Local</th>
              {showDistance && <th className="px-3 py-2">Distância</th>}
              <th className="px-3 py-2">Porte</th><th className="px-3 py-2">Faturamento</th><th className="px-3 py-2">Capital social</th>{actions && <th className="px-3 py-2" />}
            </tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.cnpj} className="border-t border-slate-100 align-top hover:bg-slate-50 dark:border-white/5 dark:hover:bg-white/5">
                  {selectable && <td className="px-3 py-2"><input type="checkbox" checked={sel.includes(r.cnpj)} onChange={() => toggle(r.cnpj)} aria-label={`Selecionar ${r.razao_social}`} /></td>}
                  <td className="px-3 py-2"><Link href={`/app/empresa/${r.cnpj}`} className="font-semibold text-navy hover:text-electric dark:text-white">{r.nome_fantasia || r.razao_social}</Link>
                    <div className="text-xs text-slate-500">{r.nome_fantasia ? r.razao_social + " · " : ""}{r.cnpj_formatado} · {r.matriz ? "Matriz" : "Filial"}{r.situacao !== "Ativa" ? ` · ${r.situacao}` : ""}</div>
                    {r.demonstrativo && <Badge kind="demo" />}</td>
                  <td className="max-w-xs px-3 py-2 text-xs"><span className="font-mono">{r.cnae_principal}</span> {r.cnae_descricao}</td>
                  <td className="px-3 py-2 text-xs">{r.municipio}/{r.uf}</td>
                  {showDistance && <td className="px-3 py-2 text-xs font-semibold">{r.distancia_km != null ? `${r.distancia_km.toLocaleString("pt-BR")} km` : "—"}{r.geo?.precisao === "municipio" && <div className="font-normal text-amber-600">aprox.</div>}</td>}
                  <td className="px-3 py-2 text-xs">{r.porte}</td>
                  <td className="px-3 py-2"><FatBadge f={r.faturamento} /></td>
                  <td className="px-3 py-2 text-xs">{brl(r.capital_social)}</td>
                  {actions && <td className="px-3 py-2">{actions(r)}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-3">
          {rows.map((r) => (
            <div key={r.cnpj} className="card p-4">
              <div className="flex items-start gap-2">{selectable && <input type="checkbox" className="mt-1" checked={sel.includes(r.cnpj)} onChange={() => toggle(r.cnpj)} aria-label="Selecionar" />}
                <div className="min-w-0 flex-1"><Link href={`/app/empresa/${r.cnpj}`} className="block truncate font-bold hover:text-electric">{r.nome_fantasia || r.razao_social}</Link>
                  <div className="text-xs text-slate-500">{r.cnpj_formatado}</div></div></div>
              <div className="mt-2 line-clamp-2 text-xs">{r.cnae_descricao}</div>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs"><span>{r.municipio}/{r.uf}</span>{showDistance && r.distancia_km != null && <b>{r.distancia_km} km</b>}<span>· {r.porte}</span></div>
              <div className="mt-2"><FatBadge f={r.faturamento} /></div>
              {r.demonstrativo && <div className="mt-2"><Badge kind="demo" /></div>}
            </div>
          ))}
        </div>
      )}
      <AddToListModal open={modal} onClose={() => setModal(false)} cnpjs={sel} />
    </div>
  );
}
