"use client";
import { Crosshair, Flame, MapPin, Search } from "lucide-react";
import dynamic from "next/dynamic";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { cnpjDigits, num, RAIOS } from "@/lib/format";
import { FilterPanel, Filters, MunicipioPicker } from "@/components/FilterPanel";
import { Results } from "@/components/Results";
import { SavedSearches } from "@/components/SavedSearches";
import { Empty, Notice, Spinner } from "@/components/ui";

const MapView = dynamic(() => import("@/components/MapView"), { ssr: false, loading: () => <Spinner label="Carregando mapa…" /> });

type Origem = { tipo: "municipio" | "cnpj" | "coord"; codigo_ibge?: number; cnpj?: string; lat?: number; lon?: number; label: string };

function GeoRadar() {
  const sp = useSearchParams();
  const init = (() => { try { return JSON.parse(sp.get("f") || "{}"); } catch { return {}; } })();
  const [origem, setOrigem] = useState<Origem | null>(init.origem?.codigo_ibge ? { tipo: "municipio", codigo_ibge: init.origem.codigo_ibge, label: `Município IBGE ${init.origem.codigo_ibge}` } : null);
  const [raio, setRaio] = useState<number>(init.raio_km || 50);
  const [custom, setCustom] = useState("");
  const [distMin, setDistMin] = useState<string>("");
  const [filters, setFilters] = useState<Filters>(() => { const { origem: _o, raio_km: _r, ordenar: _x, ...rest } = init; return { situacoes: ["02"], ...rest }; });
  const [cnpjIn, setCnpjIn] = useState("");
  const [res, setRes] = useState<any>(null);
  const [mapa, setMapa] = useState<any>(null);
  const [heat, setHeat] = useState(false);
  const [loading, setLoading] = useState(false);
  const [erro, setErro] = useState("");
  const [pagina, setPagina] = useState(1);

  const body = (pg = 1) => {
    if (!origem) return null;
    const o = origem.tipo === "municipio" ? { codigo_ibge: origem.codigo_ibge } : origem.tipo === "cnpj" ? { cnpj: origem.cnpj } : { lat: origem.lat, lon: origem.lon };
    return { ...filters, origem: o, raio_km: raio, distancia_min_km: distMin ? Number(distMin) : undefined, ordenar: "distancia", pagina: pg, por_pagina: filters.por_pagina || 50 };
  };
  const run = async (pg = 1) => {
    const b = body(pg);
    if (!b) { setErro("Escolha um ponto de origem: município, CNPJ, coordenadas, clique no mapa ou sua localização."); return; }
    setLoading(true); setErro("");
    try {
      const [r, m] = await Promise.all([api("/companies/search", { body: b }), pg === 1 ? api("/geo/map", { body: b }) : Promise.resolve(mapa)]);
      setRes(r); setMapa(m); setPagina(pg);
    } catch (e: any) { setErro(e.message); } finally { setLoading(false); }
  };
  useEffect(() => { if (origem) run(); }, []); // eslint-disable-line

  const minhaLocalizacao = () => navigator.geolocation?.getCurrentPosition(
    (p) => setOrigem({ tipo: "coord", lat: +p.coords.latitude.toFixed(5), lon: +p.coords.longitude.toFixed(5), label: "Sua localização (compartilhada voluntariamente)" }),
    () => setErro("Não foi possível obter sua localização. Permita o acesso no navegador ou escolha outra origem."));

  const originPoint = mapa?.origem ? { lat: mapa.origem.lat, lon: mapa.origem.lon } : origem?.tipo === "coord" ? { lat: origem.lat!, lon: origem.lon! } : null;

  return (
    <div className="grid gap-4 xl:grid-cols-[360px_1fr]">
      <aside className="card h-fit p-4 xl:sticky xl:top-20 xl:max-h-[calc(100vh-6rem)] xl:overflow-y-auto">
        <h1 className="text-lg font-extrabold">Radar Geográfico</h1>
        <p className="mb-3 text-xs text-slate-500">Prospecção por raio a partir de um ponto de origem.</p>
        <div className="space-y-3 border-b border-slate-200 pb-4 text-sm dark:border-white/10">
          <span className="label">Ponto de origem</span>
          <MunicipioPicker placeholder="Cidade (ex.: Barueri, Campinas)" onPick={(m) => setOrigem({ tipo: "municipio", codigo_ibge: m.codigo_ibge, label: `${m.nome}/${m.uf} (centro do município)` })} />
          <div className="flex gap-2"><input className="input" placeholder="ou CNPJ de referência" value={cnpjIn} onChange={(e) => setCnpjIn(e.target.value)} />
            <button className="btn-ghost" onClick={() => { const c = cnpjDigits(cnpjIn); if (c.length === 14) setOrigem({ tipo: "cnpj", cnpj: c, label: `CNPJ ${cnpjIn}` }); }}>Usar</button></div>
          <div className="flex gap-2">
            <button className="btn-ghost flex-1" onClick={minhaLocalizacao}><Crosshair className="h-4 w-4" />Minha localização</button>
          </div>
          <p className="text-xs text-slate-500">Dica: clique no mapa para definir coordenadas como origem.</p>
          {origem && <Notice tone="info"><MapPin className="mr-1 inline h-3.5 w-3.5" />{mapa?.origem?.descricao && origem.tipo !== "coord" ? mapa.origem.descricao : origem.label}{origem.tipo === "coord" && ` · ${origem.lat}, ${origem.lon}`}</Notice>}
          <span className="label">Raio</span>
          <div className="flex flex-wrap gap-1.5">{RAIOS.map((r) => <button key={r} onClick={() => { setRaio(r); setCustom(""); }} aria-pressed={raio === r && !custom}
            className={`chip border ${raio === r && !custom ? "border-electric bg-electric text-white" : "border-slate-300 dark:border-white/15"}`}>{r.toLocaleString("pt-BR")} km</button>)}</div>
          <div className="grid grid-cols-2 gap-2">
            <div><span className="label">Raio próprio (km)</span><input type="number" min={1} max={4000} className="input" value={custom} onChange={(e) => { setCustom(e.target.value); if (Number(e.target.value) > 0) setRaio(Number(e.target.value)); }} /></div>
            <div><span className="label">Dist. mínima (km)</span><input type="number" min={0} className="input" value={distMin} onChange={(e) => setDistMin(e.target.value)} /></div>
          </div>
          <p className="text-xs text-slate-500">Distância em linha reta. Distância rodoviária depende de integração autorizada (pendente).</p>
        </div>
        <FilterPanel value={filters} onChange={setFilters} showGeo={false} />
        <button className="btn-primary mt-4 w-full" onClick={() => run()} disabled={loading}><Search className="h-4 w-4" />Buscar no raio</button>
      </aside>
      <section className="min-w-0 space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <div className="mr-auto text-xl font-extrabold">{res ? `${num(res.total)}${res.total_limitado ? "+" : ""} empresas no raio de ${raio.toLocaleString("pt-BR")} km` : "Defina a origem e o raio"}</div>
          <button className={heat ? "btn-primary" : "btn-ghost"} onClick={() => setHeat(!heat)} aria-pressed={heat}><Flame className="h-4 w-4" />Mapa de calor</button>
          <SavedSearches modulo="geo_radar" filtros={body() || filters} onLoad={(f) => { const { origem: o, raio_km, ...rest } = f; setFilters(rest); if (raio_km) setRaio(raio_km); if (o?.codigo_ibge) setOrigem({ tipo: "municipio", codigo_ibge: o.codigo_ibge, label: `Município IBGE ${o.codigo_ibge}` }); else if (o?.cnpj) setOrigem({ tipo: "cnpj", cnpj: o.cnpj, label: `CNPJ ${o.cnpj}` }); else if (o?.lat != null) setOrigem({ tipo: "coord", lat: o.lat, lon: o.lon, label: "Coordenadas" }); }} />
        </div>
        {erro && <Notice tone="error">{erro}</Notice>}
        <MapView points={mapa?.pontos || []} origin={originPoint} radiusKm={origem ? raio : null} heat={heat}
          onPick={(lat, lon) => setOrigem({ tipo: "coord", lat: +lat.toFixed(5), lon: +lon.toFixed(5), label: "Ponto selecionado no mapa" })} />
        {mapa?.pontos_limitados && <Notice tone="warn">O mapa exibe os primeiros 3.000 pontos. Refine os filtros para ver todos.</Notice>}
        {mapa?.avisos?.map((a: string) => <Notice key={a} tone="warn">{a}</Notice>)}
        <div className="grid gap-4 2xl:grid-cols-[1fr_300px]">
          <div className="card min-w-0">
            {loading ? <Spinner label="Calculando distâncias…" /> : res ? (res.resultados.length ? <Results rows={res.resultados} showDistance /> : <Empty title="Nenhuma empresa no raio">Aumente o raio ou ajuste os filtros.</Empty>) : <Empty title="Pronto para buscar">Escolha a origem e o raio.</Empty>}
            {res && res.total > (filters.por_pagina || 50) && <div className="flex items-center justify-center gap-3 border-t border-slate-200 p-3 text-sm dark:border-white/10">
              <button className="btn-ghost !py-1" disabled={pagina <= 1} onClick={() => run(pagina - 1)}>Anterior</button><span>Página {pagina}</span>
              <button className="btn-ghost !py-1" disabled={pagina * (filters.por_pagina || 50) >= res.total} onClick={() => run(pagina + 1)}>Próxima</button></div>}
          </div>
          <div className="card h-fit p-4"><div className="mb-2 text-sm font-bold">Polos empresariais (concentração)</div>
            {mapa?.polos?.length ? <ol className="space-y-1 text-sm">{mapa.polos.map((p: any) => <li key={p.codigo_ibge} className="flex justify-between gap-2"><span className="truncate">{p.municipio}/{p.uf}</span><b>{num(p.empresas)}</b></li>)}</ol> : <p className="text-xs text-slate-500">—</p>}</div>
        </div>
      </section>
    </div>
  );
}

export default function Page() { return <Suspense><GeoRadar /></Suspense>; }
