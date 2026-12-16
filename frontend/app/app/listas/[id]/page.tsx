"use client";
import { Download, X } from "lucide-react";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, download } from "@/lib/api";
import { Results } from "@/components/Results";
import { Empty, Notice, Spinner, useToast } from "@/components/ui";

export default function Lista() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<any>(null);
  const [erro, setErro] = useState("");
  const [cnpjs, setCnpjs] = useState("");
  const toast = useToast();
  const load = () => api(`/lists/${id}`).then(setD).catch((e) => setErro(e.message));
  useEffect(() => { load(); }, [id]); // eslint-disable-line
  const exportar = async (formato: "csv" | "xlsx") => {
    try {
      const r = await download(`/lists/${id}/export?formato=${formato}`, `lista.${formato}`);
      toast({ tone: "ok", text: r.omitidas ? `Exportado. ${r.omitidas} linha(s) demonstrativa(s) omitida(s) por licença.` : "Exportação concluída." });
    } catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  const remover = async (c: string) => { await api(`/lists/${id}/items/${c}`, { method: "DELETE" }); load(); };
  const adicionar = async () => {
    const arr = cnpjs.split(/[\s,;]+/).map((x) => x.replace(/[^0-9A-Za-z]/g, "")).filter(Boolean);
    if (!arr.length) return;
    try { const r = await api(`/lists/${id}/items`, { body: { cnpjs: arr } });
      toast({ tone: r.ignorados_nao_encontrados.length ? "info" : "ok", text: `${r.adicionados} adicionada(s).${r.ignorados_nao_encontrados.length ? ` ${r.ignorados_nao_encontrados.length} não estão na base local (abra a ficha para consultar on-line).` : ""}` });
      setCnpjs(""); load(); } catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  if (erro) return <Notice tone="error">{erro}</Notice>;
  if (!d) return <Spinner />;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-2"><div className="mr-auto"><h1 className="text-2xl font-extrabold">{d.lista.nome}</h1><p className="text-sm text-slate-500">{d.total} empresas</p></div>
        <button className="btn-ghost" onClick={() => exportar("csv")}><Download className="h-4 w-4" />CSV</button>
        <button className="btn-primary" onClick={() => exportar("xlsx")}><Download className="h-4 w-4" />Excel</button></div>
      <div className="card flex flex-wrap gap-2 p-3"><input className="input flex-1" placeholder="Adicionar CNPJs (separados por vírgula ou espaço)" value={cnpjs} onChange={(e) => setCnpjs(e.target.value)} /><button className="btn-ghost" onClick={adicionar}>Adicionar</button></div>
      <div className="card">{d.empresas.length ? <Results rows={d.empresas} selectable={false}
        actions={(r) => <button className="rounded-lg p-1 text-slate-400 hover:text-alert" onClick={() => remover(r.cnpj)} aria-label="Remover da lista"><X className="h-4 w-4" /></button>} />
        : <Empty title="Lista vazia">Adicione empresas pelo Radar de Empresas, Radar Geográfico ou pela Ficha 360°.</Empty>}</div>
      <p className="text-xs text-slate-500">A exportação inclui apenas campos autorizados pela licença de cada fonte. Telefones e e-mails de MEI e e-mails pessoais não são exportados.</p>
    </div>
  );
}
