"use client";
import { Bot, Sparkles } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { dateBR, faixaFaturamento, num } from "@/lib/format";
import { Notice, Spinner, Stat } from "@/components/ui";

const MapView = dynamic(() => import("@/components/MapView"), { ssr: false, loading: () => <Spinner label="Carregando mapa…" /> });
const COLORS = ["#0066FF", "#00D4FF", "#22C55E", "#F59E0B", "#6366F1", "#14B8A6", "#EC4899", "#94A3B8"];
const PORTE: Record<string, string> = { "01": "ME", "03": "EPP", "05": "Demais", "00": "Não inf." };

function ChartCard({ title, children, empty }: { title: string; children: React.ReactNode; empty?: boolean }) {
  return <div className="card p-4"><div className="mb-3 text-sm font-bold">{title}</div>
    {empty ? <div className="flex h-56 items-center justify-center text-center text-xs text-slate-500">Adicione empresas às suas listas para ver a distribuição da carteira.</div> : <div className="h-56">{children}</div>}</div>;
}

export default function Dashboard() {
  const router = useRouter();
  const [d, setD] = useState<any>(null);
  const [erro, setErro] = useState("");
  const [cmd, setCmd] = useState("");
  const [interp, setInterp] = useState<any>(null);
  const [pts, setPts] = useState<any[]>([]);
  useEffect(() => {
    api("/dashboard").then(setD).catch((e) => setErro(e.message));
    api("/lists").then(async (ls: any[]) => {
      if (!ls.length) return;
      const all = await Promise.all(ls.slice(0, 5).map((l) => api(`/lists/${l.id}`)));
      const seen = new Set<string>();
      setPts(all.flatMap((x: any) => x.empresas).filter((e: any) => e.geo?.lat && !seen.has(e.cnpj) && seen.add(e.cnpj))
        .map((e: any) => ({ cnpj: e.cnpj, nome: e.nome_fantasia || e.razao_social, lat: e.geo.lat, lon: e.geo.lon, geo_precisao: e.geo.precisao, demonstrativo: e.demonstrativo })));
    }).catch(() => {});
  }, []);
  const interpretar = async (e: FormEvent) => {
    e.preventDefault();
    if (cmd.trim().length < 3) return;
    try { setInterp(await api("/agent/interpret", { body: { texto: cmd } })); } catch (err: any) { setErro(err.message); }
  };
  const executar = () => {
    const f = interp.filtros;
    router.push(`/app/${f.raio_km ? "geo" : "empresas"}?f=${encodeURIComponent(JSON.stringify(f))}`);
  };
  if (erro) return <Notice tone="error">{erro}</Notice>;
  if (!d) return <Spinner />;
  const i = d.indicadores, g = d.graficos;
  const semCarteira = i.empresas_prospectadas === 0;
  return (
    <div className="space-y-6">
      <section className="radar-bg overflow-hidden rounded-3xl p-6 text-white md:p-8">
        <h1 className="flex items-center gap-2 text-2xl font-extrabold md:text-3xl"><Sparkles className="h-7 w-7 text-cyan" />O que você deseja prospectar hoje?</h1>
        <form onSubmit={interpretar} className="mt-4 flex flex-col gap-2 md:flex-row">
          <input value={cmd} onChange={(e) => setCmd(e.target.value)} className="flex-1 rounded-2xl border border-white/20 bg-white/10 px-4 py-3 text-white placeholder:text-slate-300 outline-none focus:border-cyan"
            placeholder="Ex.: indústrias metalúrgicas em um raio de 150 km de Alphaville com faturamento entre R$ 10 milhões e R$ 100 milhões" aria-label="Comando em linguagem natural" />
          <button className="btn bg-cyan px-6 text-navy hover:bg-white"><Bot className="h-4 w-4" />Interpretar</button>
        </form>
        {interp && <div className="mt-4 rounded-2xl bg-white/10 p-4 text-sm">
          <div className="flex items-center gap-2 font-semibold">Entendi:<span className="chip bg-white/15 text-xs font-normal">{interp.modo === "ia" ? "Agente AIIX (IA)" : "Interpretação por regras"}</span></div>
          <ul className="ml-5 list-disc">{interp.entendi.map((x: string) => <li key={x}>{x}</li>)}</ul>
          {interp.nao_atendido.length > 0 && <><div className="mt-2 font-semibold text-amber-300">Ainda não atendido:</div><ul className="ml-5 list-disc text-amber-100">{interp.nao_atendido.map((x: string) => <li key={x}>{x}</li>)}</ul></>}
          <div className="mt-2 text-xs text-slate-300">{interp.aviso}</div>
          {interp.entendi.length > 0 && <button onClick={executar} className="btn mt-3 bg-electric text-white">Executar pesquisa</button>}
        </div>}
      </section>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-6">
        <Stat label="Pesquisas realizadas" value={num(i.pesquisas_realizadas)} hint={`${num(i.pesquisas_30d)} nos últimos 30 dias`} />
        <Stat label="Empresas prospectadas" value={num(i.empresas_prospectadas)} hint="Em suas listas" />
        <Stat label="Indústrias identificadas" value={num(i.industrias_identificadas)} hint="CNAE de indústria (05–33)" />
        <Stat label="Listas comerciais" value={num(i.listas)} />
        <Stat label="Créditos disponíveis" value={num(i.creditos_disponiveis)} />
        <Stat label="Base cadastral" value={d.base_cadastral ? d.base_cadastral.referencia : "—"} hint={d.base_cadastral ? `Atualizada em ${dateBR(d.base_cadastral.finalizado_em)}` : "Carga da Receita Federal pendente"} />
        <Stat label="Executivos identificados" value="" pending="Fase 2" />
        <Stat label="Compradores identificados" value="" pending="Fase 2" />
        <Stat label="Concorrentes mapeados" value="" pending="Fase 3" />
        <Stat label="Potenciais clientes no CRM" value="" pending="Fase 4" />
        <Stat label="Taxa de conversão" value="" pending="Fase 4" />
        <Stat label="Alertas recentes" value="" pending="Fase 4" />
      </div>

      <div className="grid gap-4 xl:grid-cols-3">
        <div className="xl:col-span-2"><div className="mb-2 text-sm font-bold">Mapa da carteira (empresas nas suas listas)</div><MapView points={pts} height={380} /></div>
        <ChartCard title="Pesquisas por dia (30 dias)" empty={false}>
          {g.pesquisas_por_dia.length ? <ResponsiveContainer><LineChart data={g.pesquisas_por_dia}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="dia" tickFormatter={(v) => v.slice(5)} fontSize={11} /><YAxis allowDecimals={false} fontSize={11} /><Tooltip /><Line dataKey="pesquisas" stroke="#0066FF" strokeWidth={2} /></LineChart></ResponsiveContainer>
            : <div className="flex h-full items-center justify-center text-xs text-slate-500">Nenhuma pesquisa ainda. <Link href="/app/empresas" className="ml-1 text-electric underline">Começar</Link></div>}
        </ChartCard>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <ChartCard title="Carteira por segmento" empty={semCarteira}>
          <ResponsiveContainer><BarChart data={g.carteira_por_segmento} layout="vertical"><XAxis type="number" allowDecimals={false} fontSize={11} /><YAxis type="category" dataKey="segmento" width={110} fontSize={11} /><Tooltip /><Bar dataKey="empresas" fill="#0066FF" radius={4} /></BarChart></ResponsiveContainer>
        </ChartCard>
        <ChartCard title="Carteira por estado" empty={semCarteira}>
          <ResponsiveContainer><BarChart data={g.carteira_por_uf}><XAxis dataKey="uf" fontSize={11} /><YAxis allowDecimals={false} fontSize={11} /><Tooltip /><Bar dataKey="empresas" fill="#00D4FF" radius={4} /></BarChart></ResponsiveContainer>
        </ChartCard>
        <ChartCard title="Distribuição por porte" empty={semCarteira}>
          <ResponsiveContainer><PieChart><Pie data={g.carteira_por_porte.map((x: any) => ({ ...x, nome: PORTE[x.porte] || x.porte }))} dataKey="empresas" nameKey="nome" innerRadius={45} outerRadius={80} label={(e: any) => e.nome}>
            {g.carteira_por_porte.map((_: any, k: number) => <Cell key={k} fill={COLORS[k % COLORS.length]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer>
        </ChartCard>
        <ChartCard title="Distribuição por faturamento" empty={semCarteira}>
          <ResponsiveContainer><BarChart data={g.carteira_por_faturamento.map((x: any) => ({ ...x, faixa: faixaFaturamento({ classificacao: x.classificacao, min: x.faturamento_min, max: x.faturamento_max }) }))}>
            <XAxis dataKey="faixa" fontSize={10} /><YAxis allowDecimals={false} fontSize={11} /><Tooltip /><Bar dataKey="empresas" fill="#F59E0B" radius={4} /></BarChart></ResponsiveContainer>
        </ChartCard>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="card p-4"><div className="mb-2 text-sm font-bold">Principais cidades da carteira</div>
          {g.principais_cidades.length ? <ol className="space-y-1 text-sm">{g.principais_cidades.map((c: any) => <li key={c.municipio + c.uf} className="flex justify-between"><span>{c.municipio}/{c.uf}</span><b>{c.empresas}</b></li>)}</ol> : <p className="text-xs text-slate-500">Sem dados ainda.</p>}</div>
        <div className="card p-4"><div className="mb-2 text-sm font-bold">Pesquisas recentes</div>
          {d.pesquisas_recentes.length ? <ul className="space-y-1 text-xs">{d.pesquisas_recentes.map((p: any, k: number) => <li key={k} className="flex justify-between gap-2"><span className="truncate">{p.modulo} · {Object.keys(p.filtros).join(", ") || "sem filtros"}</span><span className="shrink-0 text-slate-500">{p.total ?? "—"} result. · {dateBR(p.criado_em)}</span></li>)}</ul> : <p className="text-xs text-slate-500">Nenhuma pesquisa ainda.</p>}</div>
      </div>
      <p className="text-xs text-slate-500">Funil de vendas, evolução da carteira comercial e decisores por departamento serão exibidos com o CRM (Fase 4) e o Radar de Pessoas (Fase 2).</p>
    </div>
  );
}
