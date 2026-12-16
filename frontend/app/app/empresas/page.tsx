"use client";
import { FileSpreadsheet, Search } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { num } from "@/lib/format";
import { FilterPanel, Filters } from "@/components/FilterPanel";
import { Results } from "@/components/Results";
import { Empty, Modal, Notice, Spinner } from "@/components/ui";
import { SavedSearches } from "@/components/SavedSearches";

function BatchModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [txt, setTxt] = useState("");
  const [res, setRes] = useState<any>(null);
  const [erro, setErro] = useState("");
  const run = async () => {
    setErro("");
    const cnpjs = txt.split(/[\s,;]+/).map((x) => x.trim()).filter(Boolean);
    if (!cnpjs.length) return;
    try { setRes(await api("/companies/batch", { body: { cnpjs: cnpjs.slice(0, 1000) } })); } catch (e: any) { setErro(e.message); }
  };
  return (
    <Modal open={open} onClose={onClose} title="Pesquisa em lote por CNPJ">
      <p className="mb-2 text-sm text-slate-500">Cole até 1.000 CNPJs (um por linha, ou separados por vírgula).</p>
      <textarea className="input h-36 font-mono" value={txt} onChange={(e) => setTxt(e.target.value)} />
      <button className="btn-primary mt-3" onClick={run}>Pesquisar</button>
      {erro && <div className="mt-3"><Notice tone="error">{erro}</Notice></div>}
      {res && <div className="mt-3 space-y-2 text-sm">
        <Notice tone="ok">{res.resultados.length} encontrados na base.</Notice>
        {res.invalidos.length > 0 && <Notice tone="error">Inválidos (dígito verificador): {res.invalidos.join(", ")}</Notice>}
        {res.nao_encontrados_na_base.length > 0 && <Notice tone="warn">Não estão na base local: {res.nao_encontrados_na_base.join(", ")}. Abra a ficha individual para consultar a fonte on-line.</Notice>}
        {res.resultados.length > 0 && <div className="max-h-60 overflow-auto"><Results rows={res.resultados} /></div>}
      </div>}
    </Modal>
  );
}

function CompanyRadar() {
  const sp = useSearchParams();
  const initial = (): Filters => {
    const f = sp.get("f");
    if (f) try { return JSON.parse(f); } catch {}
    return sp.get("q") ? { q: sp.get("q"), situacoes: ["02"] } : { situacoes: ["02"] };
  };
  const [filters, setFilters] = useState<Filters>(initial);
  const [ordem, setOrdem] = useState("relevancia");
  const [pagina, setPagina] = useState(1);
  const [res, setRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [erro, setErro] = useState("");
  const [batch, setBatch] = useState(false);

  const run = useCallback(async (f: Filters, pg = 1, ord = ordem) => {
    setLoading(true); setErro("");
    try { setRes(await api("/companies/search", { body: { ...f, pagina: pg, por_pagina: f.por_pagina || 25, ordenar: ord } })); setPagina(pg); }
    catch (e: any) { setErro(e.message); } finally { setLoading(false); }
  }, [ordem]);

  useEffect(() => { run(filters); }, []); // eslint-disable-line
  const pp = filters.por_pagina || 25;
  const totalPag = res ? Math.max(1, Math.ceil(res.total / pp)) : 1;

  return (
    <div className="grid gap-4 lg:grid-cols-[340px_1fr]">
      <aside className="card h-fit p-4 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto">
        <div className="mb-1 flex items-center justify-between"><h1 className="text-lg font-extrabold">Radar de Empresas</h1>
          <button className="text-xs text-electric hover:underline" onClick={() => setFilters({ situacoes: ["02"] })}>Limpar</button></div>
        <FilterPanel value={filters} onChange={setFilters} financialOpen={sp.get("painel") === "financeiro"} />
        <button className="btn-primary mt-4 w-full" onClick={() => run(filters)} disabled={loading}><Search className="h-4 w-4" />Pesquisar</button>
      </aside>
      <section className="card min-w-0">
        <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 p-4 dark:border-white/10">
          <div className="mr-auto"><div className="text-sm text-slate-500">Resultados</div>
            <div className="text-xl font-extrabold">{res ? `${num(res.total)}${res.total_limitado ? "+" : ""} estabelecimentos` : "—"}</div></div>
          <select className="input !w-48" value={ordem} onChange={(e) => { setOrdem(e.target.value); run(filters, 1, e.target.value); }} aria-label="Ordenar">
            <option value="relevancia">Relevância</option><option value="razao_social">Razão social</option><option value="capital_desc">Maior capital social</option>
            <option value="abertura_asc">Mais antigas</option><option value="abertura_desc">Mais recentes</option></select>
          <SavedSearches modulo="company_radar" filtros={filters} onLoad={(f) => { setFilters(f); run(f); }} />
          <button className="btn-ghost" onClick={() => setBatch(true)}><FileSpreadsheet className="h-4 w-4" />Lote</button>
        </div>
        {res?.avisos?.length > 0 && <div className="space-y-2 p-4 pb-0">{res.avisos.map((a: string) => <Notice key={a} tone="warn">{a}</Notice>)}</div>}
        {erro && <div className="p-4"><Notice tone="error">{erro}</Notice></div>}
        {loading ? <Spinner label="Consultando a base…" /> : res && (res.resultados.length ? <Results rows={res.resultados} /> :
          <Empty title="Nenhuma empresa encontrada">Ajuste os filtros. Se a base da Receita Federal ainda não foi carregada neste ambiente, peça ao administrador para executar o ETL.</Empty>)}
        {res && res.total > pp && <div className="flex items-center justify-center gap-3 border-t border-slate-200 p-3 text-sm dark:border-white/10">
          <button className="btn-ghost !py-1" disabled={pagina <= 1} onClick={() => run(filters, pagina - 1)}>Anterior</button>
          <span>Página {pagina} de {num(totalPag)}</span>
          <button className="btn-ghost !py-1" disabled={pagina >= totalPag} onClick={() => run(filters, pagina + 1)}>Próxima</button></div>}
        <div className="border-t border-slate-200 p-3 text-xs text-slate-500 dark:border-white/10">Fonte: Dados Abertos do CNPJ — Receita Federal. Telefones e e-mails de MEI e e-mails pessoais (webmail) não são exibidos (LGPD).</div>
      </section>
      <BatchModal open={batch} onClose={() => setBatch(false)} />
    </div>
  );
}

export default function Page() { return <Suspense><CompanyRadar /></Suspense>; }
