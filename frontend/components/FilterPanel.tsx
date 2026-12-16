"use client";
// Painel de filtros compartilhado (Radar de Empresas / Radar Geográfico / Radar Financeiro).
import { X } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { PORTES, SITUACOES, UFS } from "@/lib/format";

export type Filters = Record<string, any>;
type Seg = { slug: string; nome: string; observacao: string | null };

function Section({ title, children, open = true }: { title: string; children: React.ReactNode; open?: boolean }) {
  return (
    <details open={open} className="border-b border-slate-200 py-3 dark:border-white/10">
      <summary className="cursor-pointer select-none text-sm font-bold">{title}</summary>
      <div className="mt-3 space-y-3">{children}</div>
    </details>
  );
}

function Toggle3({ label, value, onChange }: { label: string; value: boolean | undefined; onChange: (v: boolean | undefined) => void }) {
  return (
    <div className="flex items-center justify-between gap-2 text-sm">
      <span>{label}</span>
      <select className="input !w-28 !py-1" value={value === undefined ? "" : value ? "1" : "0"} onChange={(e) => onChange(e.target.value === "" ? undefined : e.target.value === "1")} aria-label={label}>
        <option value="">Indiferente</option><option value="1">Sim</option><option value="0">Não</option>
      </select>
    </div>
  );
}

function MultiChips({ options, value, onChange }: { options: [string, string][]; value: string[]; onChange: (v: string[]) => void }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map(([v, l]) => {
        const on = value.includes(v);
        return <button type="button" key={v} onClick={() => onChange(on ? value.filter((x) => x !== v) : [...value, v])}
          className={`chip border ${on ? "border-electric bg-electric text-white" : "border-slate-300 dark:border-white/15"}`} aria-pressed={on}>{l}</button>;
      })}
    </div>
  );
}

export function CnaePicker({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const [q, setQ] = useState("");
  const [opts, setOpts] = useState<{ codigo: string; descricao: string }[]>([]);
  useEffect(() => {
    if (q.length < 2) { setOpts([]); return; }
    const t = setTimeout(() => api(`/ref/cnaes?q=${encodeURIComponent(q)}`).then(setOpts).catch(() => setOpts([])), 250);
    return () => clearTimeout(t);
  }, [q]);
  const add = (c: string) => { if (!value.includes(c)) onChange([...value, c]); setQ(""); setOpts([]); };
  const digits = q.replace(/\D/g, "");
  return (
    <div>
      <input className="input" placeholder="Código ou descrição do CNAE" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Pesquisar CNAE"
        onKeyDown={(e) => { if (e.key === "Enter" && digits.length >= 2) { e.preventDefault(); add(digits); } }} />
      {opts.length > 0 && <ul className="card mt-1 max-h-52 overflow-y-auto p-1 text-sm">
        {opts.map((o) => <li key={o.codigo}><button type="button" className="w-full rounded-lg px-2 py-1 text-left hover:bg-slate-100 dark:hover:bg-white/10" onClick={() => add(o.codigo)}><b>{o.codigo}</b> {o.descricao}</button></li>)}
      </ul>}
      {digits.length >= 2 && digits.length < 7 && <p className="mt-1 text-xs text-slate-500">Enter adiciona o prefixo {digits} (divisão/grupo/classe).</p>}
      <div className="mt-2 flex flex-wrap gap-1">{value.map((c) => <span key={c} className="chip bg-electric/10 text-electric dark:text-cyan">{c}<button type="button" aria-label={`Remover ${c}`} onClick={() => onChange(value.filter((x) => x !== c))}><X className="h-3 w-3" /></button></span>)}</div>
    </div>
  );
}

export function MunicipioPicker({ onPick, placeholder = "Buscar município" }: { onPick: (m: { codigo_ibge: number; nome: string; uf: string; lat: number; lon: number }) => void; placeholder?: string }) {
  const [q, setQ] = useState("");
  const [opts, setOpts] = useState<any[]>([]);
  useEffect(() => {
    if (q.length < 2) { setOpts([]); return; }
    const t = setTimeout(() => api(`/ref/municipios?q=${encodeURIComponent(q)}`).then(setOpts).catch(() => setOpts([])), 250);
    return () => clearTimeout(t);
  }, [q]);
  return (
    <div className="relative">
      <input className="input" placeholder={placeholder} value={q} onChange={(e) => setQ(e.target.value)} aria-label={placeholder} />
      {opts.length > 0 && <ul className="card absolute z-10 mt-1 max-h-60 w-full overflow-y-auto p-1 text-sm">
        {opts.map((o) => <li key={o.codigo_ibge}><button type="button" className="w-full rounded-lg px-2 py-1 text-left hover:bg-slate-100 dark:hover:bg-white/10" onClick={() => { onPick(o); setQ(""); setOpts([]); }}>{o.nome}/{o.uf}</button></li>)}
      </ul>}
    </div>
  );
}

export function FilterPanel({ value, onChange, showGeo = true, financialOpen = false }: { value: Filters; onChange: (f: Filters) => void; showGeo?: boolean; financialOpen?: boolean }) {
  const [segs, setSegs] = useState<Seg[]>([]);
  const [faixas, setFaixas] = useState<{ slug: string; nome: string; min: number; max: number | null }[]>([]);
  const [munNomes, setMunNomes] = useState<Record<number, string>>({});
  useEffect(() => { api<Seg[]>("/ref/segmentos").then(setSegs).catch(() => {}); api("/financial/faixas").then(setFaixas).catch(() => {}); }, []);
  const set = (k: string, v: any) => {
    const n = { ...value };
    if (v === undefined || v === "" || v === null || (Array.isArray(v) && v.length === 0 && k !== "situacoes")) delete n[k]; else n[k] = v;
    onChange(n);
  };
  const faixaAtual = faixas.find((f) => f.min === value.faturamento_min && (f.max ?? undefined) === value.faturamento_max)?.slug || (value.faturamento_min != null || value.faturamento_max != null ? "custom" : "");

  return (
    <div className="text-sm">
      <Section title="Segmentos industriais (CNAE oficial)">
        <MultiChips options={segs.map((s) => [s.slug, s.nome])} value={value.segmentos || []} onChange={(v) => set("segmentos", v)} />
        {segs.filter((s) => (value.segmentos || []).includes(s.slug) && s.observacao).map((s) => <p key={s.slug} className="text-xs text-amber-600">{s.nome}: {s.observacao}</p>)}
        <div><span className="label">CNAEs específicos</span><CnaePicker value={value.cnaes || []} onChange={(v) => set("cnaes", v)} /></div>
        <label className="flex items-center gap-2"><input type="checkbox" checked={!!value.incluir_cnaes_secundarios} onChange={(e) => set("incluir_cnaes_secundarios", e.target.checked || undefined)} />Incluir CNAEs secundários</label>
      </Section>
      <Section title="Cadastro">
        <div><span className="label">Razão social / nome fantasia</span><input className="input" value={value.q || ""} onChange={(e) => set("q", e.target.value)} /></div>
        <div className="grid grid-cols-2 gap-2">
          <div><span className="label">CNPJ / prefixo</span><input className="input" value={value.cnpj || ""} onChange={(e) => set("cnpj", e.target.value)} /></div>
          <div><span className="label">Raiz do CNPJ</span><input className="input" maxLength={10} value={value.cnpj_basico || ""} onChange={(e) => set("cnpj_basico", e.target.value)} /></div>
        </div>
        <div><span className="label">Situação cadastral</span><MultiChips options={SITUACOES} value={value.situacoes ?? ["02"]} onChange={(v) => set("situacoes", v)} /></div>
        <div><span className="label">Porte cadastral</span><MultiChips options={PORTES} value={value.portes || []} onChange={(v) => set("portes", v)} /></div>
        <div className="flex items-center justify-between"><span>Estabelecimento</span>
          <select className="input !w-36 !py-1" value={value.matriz === undefined ? "" : value.matriz ? "1" : "0"} onChange={(e) => set("matriz", e.target.value === "" ? undefined : e.target.value === "1")} aria-label="Matriz ou filial">
            <option value="">Matriz e filiais</option><option value="1">Somente matriz</option><option value="0">Somente filiais</option></select></div>
        <div className="grid grid-cols-2 gap-2">
          <div><span className="label">Anos de mercado (mín.)</span><input type="number" min={0} className="input" value={value.anos_mercado_min ?? ""} onChange={(e) => set("anos_mercado_min", e.target.value === "" ? undefined : Number(e.target.value))} /></div>
          <div><span className="label">Anos de mercado (máx.)</span><input type="number" min={0} className="input" value={value.anos_mercado_max ?? ""} onChange={(e) => set("anos_mercado_max", e.target.value === "" ? undefined : Number(e.target.value))} /></div>
          <div><span className="label">Abertura de</span><input type="date" className="input" value={value.abertura_de || ""} onChange={(e) => set("abertura_de", e.target.value)} /></div>
          <div><span className="label">Abertura até</span><input type="date" className="input" value={value.abertura_ate || ""} onChange={(e) => set("abertura_ate", e.target.value)} /></div>
        </div>
        <Toggle3 label="Optante pelo Simples" value={value.simples} onChange={(v) => set("simples", v)} />
        <Toggle3 label="MEI" value={value.mei} onChange={(v) => set("mei", v)} />
      </Section>
      {showGeo && <Section title="Localização">
        <div><span className="label">Estados</span><MultiChips options={UFS.map((u) => [u, u])} value={value.ufs || []} onChange={(v) => set("ufs", v)} /></div>
        <div><span className="label">Municípios</span>
          <MunicipioPicker onPick={(m) => { setMunNomes((x) => ({ ...x, [m.codigo_ibge]: `${m.nome}/${m.uf}` })); set("municipios", Array.from(new Set([...(value.municipios || []), m.codigo_ibge]))); }} />
          <div className="mt-2 flex flex-wrap gap-1">{(value.municipios || []).map((c: number) => <span key={c} className="chip bg-electric/10 text-electric dark:text-cyan">{munNomes[c] || c}<button type="button" aria-label="Remover" onClick={() => set("municipios", value.municipios.filter((x: number) => x !== c))}><X className="h-3 w-3" /></button></span>)}</div></div>
        <div className="grid grid-cols-2 gap-2">
          <div><span className="label">Bairro</span><input className="input" value={value.bairro || ""} onChange={(e) => set("bairro", e.target.value)} /></div>
          <div><span className="label">CEP (prefixo)</span><input className="input" inputMode="numeric" maxLength={8} value={value.cep_prefixo || ""} onChange={(e) => set("cep_prefixo", e.target.value.replace(/\D/g, ""))} /></div>
        </div>
      </Section>}
      <Section title="Econômicos e Radar Financeiro" open={financialOpen}>
        <div><span className="label">Faixa de faturamento anual</span>
          <select className="input" value={faixaAtual} onChange={(e) => {
            const f = faixas.find((x) => x.slug === e.target.value);
            const n = { ...value };
            delete n.faturamento_min; delete n.faturamento_max;
            if (f) { n.faturamento_min = f.min; if (f.max != null) n.faturamento_max = f.max; }
            onChange(n);
          }} aria-label="Faixa de faturamento">
            <option value="">Qualquer</option>{faixas.map((f) => <option key={f.slug} value={f.slug}>{f.nome}</option>)}<option value="custom" disabled>Personalizado</option>
          </select></div>
        <div className="grid grid-cols-2 gap-2">
          <div><span className="label">Faturamento mín. (R$)</span><input type="number" min={0} className="input" value={value.faturamento_min ?? ""} onChange={(e) => set("faturamento_min", e.target.value === "" ? undefined : Number(e.target.value))} /></div>
          <div><span className="label">Faturamento máx. (R$)</span><input type="number" min={0} className="input" value={value.faturamento_max ?? ""} onChange={(e) => set("faturamento_max", e.target.value === "" ? undefined : Number(e.target.value))} /></div>
        </div>
        <label className="flex items-center gap-2"><input type="checkbox" checked={!!value.faturamento_somente_confirmado} onChange={(e) => set("faturamento_somente_confirmado", e.target.checked || undefined)} />Somente faturamento confirmado</label>
        <label className="flex items-center gap-2"><input type="checkbox" checked={!!value.incluir_faturamento_nao_identificado} onChange={(e) => set("incluir_faturamento_nao_identificado", e.target.checked || undefined)} />Incluir empresas sem faturamento identificado</label>
        <p className="rounded-lg bg-estimate/10 p-2 text-xs text-amber-800 dark:text-amber-200">A base pública da Receita Federal não informa faturamento. Sem fonte licenciada, usamos a faixa do porte cadastral (estimada, confiança baixa). Capital social não é faturamento.</p>
        <div className="grid grid-cols-2 gap-2">
          <div><span className="label">Capital social mín.</span><input type="number" min={0} className="input" value={value.capital_min ?? ""} onChange={(e) => set("capital_min", e.target.value === "" ? undefined : Number(e.target.value))} /></div>
          <div><span className="label">Capital social máx.</span><input type="number" min={0} className="input" value={value.capital_max ?? ""} onChange={(e) => set("capital_max", e.target.value === "" ? undefined : Number(e.target.value))} /></div>
        </div>
        <p className="text-xs text-slate-500">Número de funcionários: depende de fonte licenciada (integração pendente).</p>
      </Section>
      <Section title="Canais cadastrais" open={false}>
        <Toggle3 label="Possui telefone comercial" value={value.possui_telefone} onChange={(v) => set("possui_telefone", v)} />
        <Toggle3 label="Possui e-mail corporativo" value={value.possui_email_corporativo} onChange={(v) => set("possui_email_corporativo", v)} />
        <p className="text-xs text-slate-500">Site, LinkedIn, redes sociais, executivos e compradores: Fase 2 (Social, People e Radar de Compradores).</p>
      </Section>
      <Section title="Ambiente" open={false}>
        <label className="flex items-center gap-2"><input type="checkbox" checked={!!value.incluir_demo} onChange={(e) => set("incluir_demo", e.target.checked || undefined)} />Incluir dados DEMONSTRATIVOS (fictícios)</label>
        <p className="text-xs text-slate-500">Disponível apenas em ambientes de desenvolvimento/homologação.</p>
      </Section>
    </div>
  );
}
