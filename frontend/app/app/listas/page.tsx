"use client";
import { Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { dateBR, num } from "@/lib/format";
import { Empty, Notice, Spinner, useToast } from "@/components/ui";

export default function Listas() {
  const [ls, setLs] = useState<any[] | null>(null);
  const [nome, setNome] = useState("");
  const [erro, setErro] = useState("");
  const toast = useToast();
  const load = () => api("/lists").then(setLs).catch((e) => setErro(e.message));
  useEffect(() => { load(); }, []);
  const criar = async () => {
    try { await api("/lists", { body: { nome } }); setNome(""); load(); } catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  const excluir = async (id: string, n: string) => {
    if (!window.confirm(`Excluir a lista "${n}"?`)) return;
    try { await api(`/lists/${id}`, { method: "DELETE" }); load(); } catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3"><div className="mr-auto"><h1 className="text-2xl font-extrabold">Minhas Listas</h1><p className="text-sm text-slate-500">Listas comerciais da sua organização. Exporte para Excel ou CSV.</p></div>
        <input className="input !w-64" placeholder="Nome da nova lista" value={nome} onChange={(e) => setNome(e.target.value)} onKeyDown={(e) => e.key === "Enter" && nome.trim().length > 1 && criar()} />
        <button className="btn-primary" disabled={nome.trim().length < 2} onClick={criar}><Plus className="h-4 w-4" />Criar lista</button></div>
      {erro && <Notice tone="error">{erro}</Notice>}
      {!ls ? <Spinner /> : !ls.length ? <div className="card"><Empty title="Nenhuma lista ainda">Crie uma lista aqui ou selecione empresas no Radar de Empresas e no Radar Geográfico.</Empty></div> :
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{ls.map((l) => (
          <div key={l.id} className="card flex items-start gap-3 p-4">
            <Link href={`/app/listas/${l.id}`} className="min-w-0 flex-1"><div className="truncate font-bold hover:text-electric">{l.nome}</div>
              <div className="text-sm text-slate-500">{num(l.empresas)} empresas · atualizada em {dateBR(l.atualizado_em)}</div></Link>
            <button className="rounded-lg p-2 text-slate-400 hover:bg-alert/10 hover:text-alert" onClick={() => excluir(l.id, l.nome)} aria-label={`Excluir ${l.nome}`}><Trash2 className="h-4 w-4" /></button>
          </div>))}</div>}
    </div>
  );
}
