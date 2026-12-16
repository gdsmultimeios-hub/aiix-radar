"use client";
import { ExternalLink, Flag, ListPlus, Printer, RefreshCw } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, dateBR } from "@/lib/format";
import { AddToListModal, FatBadge } from "@/components/Results";
import { ResumoIA } from "@/components/ResumoIA";
import { Badge, Modal, Notice, Spinner, useToast } from "@/components/ui";

const MapView = dynamic(() => import("@/components/MapView"), { ssr: false });

const TABS = ["Visão geral", "Receita Federal", "Financeiro", "Localização", "Atividades e produtos", "Sócios e administradores", "Matriz, filiais e grupo", "Pesquisa direcionada", "Outros módulos"];

const CARGOS_BUSCA = ["CEO", "Diretor comercial", "Gerente comercial", "Comprador", "Gerente de compras", "Gerente de RH", "Gerente de marketing", "Diretor industrial"];

function Field({ label, children, kind }: { label: string; children: React.ReactNode; kind?: string }) {
  return <div><div className="label">{label}</div><div className="flex flex-wrap items-center gap-2 text-sm">{children ?? "—"}{kind && <Badge kind={kind} />}</div></div>;
}

export default function Ficha() {
  const { cnpj } = useParams<{ cnpj: string }>();
  const [d, setD] = useState<any>(null);
  const [erro, setErro] = useState("");
  const [tab, setTab] = useState(0);
  const [listModal, setListModal] = useState(false);
  const [corr, setCorr] = useState(false);
  const [corrTxt, setCorrTxt] = useState("");
  const [loading, setLoading] = useState(false);
  const toast = useToast();
  const load = async (atualizar = false) => {
    setLoading(true); setErro("");
    try { setD(await api(`/companies/${encodeURIComponent(cnpj)}${atualizar ? "?atualizar=true" : ""}`)); if (atualizar) toast({ tone: "ok", text: "Dados atualizados na fonte on-line." }); }
    catch (e: any) { setErro(e.message); } finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [cnpj]); // eslint-disable-line
  if (erro && !d) return <Notice tone="error">{erro}</Notice>;
  if (!d) return <Spinner label="Consultando empresa…" />;
  const nome = d.nome_fantasia || d.razao_social;
  const q = encodeURIComponent(d.razao_social.replace(/\b(LTDA|S\/?A|EIRELI|ME|EPP)\b\.?/gi, "").trim());
  const enviarCorrecao = async () => {
    try { await api("/corrections", { body: { entidade_id: d.cnpj, descricao: corrTxt } }); toast({ tone: "ok", text: "Solicitação de correção registrada." }); setCorr(false); setCorrTxt(""); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
  };

  return (
    <div className="space-y-4 print:space-y-2">
      <div className="card p-5">
        <div className="flex flex-wrap items-start gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2"><h1 className="text-2xl font-extrabold">{nome}</h1>
              <Badge kind={d.situacao === "Ativa" ? "confirmado" : "conflitante"} label={d.situacao} />
              <Badge kind="receita_federal" label={d.matriz ? "Matriz" : "Filial"} />{d.demonstrativo && <Badge kind="demo" />}</div>
            <div className="mt-1 text-sm text-slate-500">{d.razao_social} · CNPJ {d.cnpj_formatado} · {d.municipio}/{d.uf}</div>
            {d.segmentos?.length > 0 && <div className="mt-2 flex flex-wrap gap-1">{d.segmentos.map((s: string) => <span key={s} className="chip bg-electric/10 text-electric dark:text-cyan">{s}</span>)}</div>}
          </div>
          <div className="flex flex-wrap gap-2 print:hidden">
            <button className="btn-primary" onClick={() => setListModal(true)}><ListPlus className="h-4 w-4" />Salvar em lista</button>
            <button className="btn-ghost" onClick={() => load(true)} disabled={loading} title="Consulta a fonte on-line (1 crédito, sem nova cobrança em 30 dias)"><RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />Enriquecer/atualizar</button>
            <button className="btn-ghost" onClick={() => window.print()}><Printer className="h-4 w-4" />Gerar relatório</button>
            <button className="btn-ghost" onClick={() => setCorr(true)}><Flag className="h-4 w-4" />Reportar erro</button>
          </div>
        </div>
        {d.consulta_online && <div className="mt-3"><Notice tone="info">Dados obtidos agora na fonte on-line {d.consulta_online.fonte} e gravados em cache ({d.consulta_online.creditos_cobrados} crédito(s) cobrado(s)).</Notice></div>}
        {erro && <div className="mt-3"><Notice tone="error">{erro}</Notice></div>}
        {d.listas?.length > 0 && <div className="mt-2 text-xs text-slate-500">Nas listas: {d.listas.map((l: any) => <Link key={l.id} href={`/app/listas/${l.id}`} className="mr-2 text-electric underline">{l.nome}</Link>)}</div>}
      </div>

      <ResumoIA cnpj={d.cnpj} demonstrativo={d.demonstrativo} />

      <div className="flex gap-1 overflow-x-auto print:hidden" role="tablist">
        {TABS.map((t, i) => <button key={t} role="tab" aria-selected={tab === i} onClick={() => setTab(i)} className={`whitespace-nowrap rounded-xl px-3 py-1.5 text-sm font-semibold ${tab === i ? "bg-electric text-white" : "hover:bg-slate-200 dark:hover:bg-white/10"}`}>{t}</button>)}
      </div>

      <div className="card p-5">
        {tab === 0 && <div className="grid gap-5 md:grid-cols-3">
          <Field label="Atividade principal" kind="receita_federal">{d.cnae_principal} — {d.cnae_descricao}</Field>
          <Field label="Porte cadastral" kind="receita_federal">{d.porte}</Field>
          <Field label="Tempo de mercado">{d.anos_mercado != null ? `${d.anos_mercado} anos (desde ${dateBR(d.data_inicio)})` : "—"}</Field>
          <Field label="Faturamento anual"><FatBadge f={d.faturamento} /></Field>
          <Field label="Funcionários" kind="nao_identificado">Não identificado</Field>
          <Field label="Capital social" kind="receita_federal">{brl(d.capital_social, false)}</Field>
          <Field label="Telefone comercial">{d.telefone || "Não divulgado"}</Field>
          <Field label="E-mail corporativo">{d.email || "Não divulgado"}</Field>
          <Field label="Estabelecimentos (mesma raiz)">{d.estabelecimentos_grupo.length}</Field>
          <div className="md:col-span-3"><Notice tone="info">Resumo executivo por IA, cargos recomendados para abordagem e Pontuação AIIX: Fase 2 (dependem de provedor de LLM e das fontes de decisores). Última atualização dos dados: {dateBR(d.atualizado_em)}.</Notice></div>
        </div>}
        {tab === 1 && <div className="grid gap-5 md:grid-cols-3">
          <Field label="CNPJ">{d.cnpj_formatado}</Field><Field label="Razão social">{d.razao_social}</Field><Field label="Nome fantasia">{d.nome_fantasia}</Field>
          <Field label="Situação cadastral">{d.situacao} {d.data_situacao && `desde ${dateBR(d.data_situacao)}`}</Field>
          <Field label="Natureza jurídica">{d.natureza_juridica?.codigo} {d.natureza_juridica?.descricao}</Field>
          <Field label="Data de abertura">{dateBR(d.data_inicio)}</Field>
          <Field label="Simples Nacional">{d.simples == null ? "—" : d.simples ? "Optante" : "Não optante"}</Field>
          <Field label="MEI">{d.mei == null ? "—" : d.mei ? "Sim" : "Não"}</Field>
          <Field label="Telefone 2">{d.telefone2 || "—"}</Field>
          <div className="md:col-span-3 text-xs text-slate-500">Fonte: Dados Abertos do CNPJ — Receita Federal{d.evidencias?.length ? ` · também verificado via ${d.evidencias[0].fonte_slug} em ${dateBR(d.evidencias[0].coletado_em)}` : ""}.</div>
        </div>}
        {tab === 2 && <div className="space-y-4">
          <div className="grid gap-5 md:grid-cols-3">
            <Field label="Faturamento anual"><FatBadge f={d.faturamento} /></Field>
            <Field label="Média mensal estimada">{d.faturamento.max ? `${brl((d.faturamento.min || 0) / 12)} a ${brl(d.faturamento.max / 12)}` : d.faturamento.min ? `Acima de ${brl(d.faturamento.min / 12)}` : "—"}</Field>
            <Field label="Nível de confiança">{d.faturamento.confianca != null ? `${Math.round(d.faturamento.confianca * 100)}%` : "—"}</Field>
            <Field label="Método">{d.faturamento.metodo === "faixa_porte_cadastral" ? "Faixa do porte cadastral (LC 123/2006)" : d.faturamento.metodo || "—"}</Field>
            <Field label="Capital social" kind="receita_federal">{brl(d.capital_social, false)}</Field>
            <Field label="Filiais">{d.estabelecimentos_grupo.filter((e: any) => !e.matriz).length}</Field>
          </div>
          <Notice tone="warn">A Receita Federal não divulga faturamento. Valores confirmados exigem demonstrações financeiras públicas (CVM) ou base licenciada (integração pendente). Capital social não é faturamento.</Notice>
        </div>}
        {tab === 3 && <div className="space-y-3">
          <div className="text-sm">{d.endereco.logradouro}, {d.endereco.numero} {d.endereco.complemento} · {d.endereco.bairro} · CEP {d.endereco.cep} · {d.endereco.municipio}/{d.endereco.uf}</div>
          {d.geo?.precisao === "municipio" && <Notice tone="warn">Localização aproximada pelo centro do município. Geocodificação precisa depende de provedor autorizado (pendente).</Notice>}
          {d.geo?.lat && <MapView points={[{ cnpj: d.cnpj, nome, lat: d.geo.lat, lon: d.geo.lon, geo_precisao: d.geo.precisao, demonstrativo: d.demonstrativo }]} height={360} />}
          <Link className="btn-ghost" href={`/app/geo?f=${encodeURIComponent(JSON.stringify({ origem: { cnpj: d.cnpj }, raio_km: 50 }))}`}>Empresas num raio de 50 km desta</Link>
        </div>}
        {tab === 4 && <div><table className="w-full text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="py-1 text-left">CNAE</th><th className="text-left">Descrição</th><th className="text-left">Tipo</th></tr></thead>
          <tbody>{d.cnaes.map((c: any) => <tr key={c.codigo} className="border-t border-slate-100 dark:border-white/5"><td className="py-1.5 font-mono">{c.codigo}</td><td>{c.descricao}</td><td>{c.principal ? "Principal" : "Secundária"}</td></tr>)}</tbody></table>
          <p className="mt-3 text-xs text-slate-500">Produtos e serviços derivados das atividades econômicas declaradas. Portfólio detalhado depende de enriquecimento (Fase 2).</p></div>}
        {tab === 5 && <div>{d.socios.length ? <table className="w-full text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="py-1 text-left">Nome</th><th className="text-left">Qualificação</th><th className="text-left">Tipo</th><th className="text-left">Entrada</th></tr></thead>
          <tbody>{d.socios.map((s: any, i: number) => <tr key={i} className="border-t border-slate-100 dark:border-white/5"><td className="py-1.5">{s.cnpj_socio_pj ? <Link className="text-electric underline" href={`/app/empresas?f=${encodeURIComponent(JSON.stringify({ cnpj_basico: s.cnpj_socio_pj.slice(0, 8), situacoes: [] }))}`}>{s.nome}</Link> : s.nome}</td><td>{s.qualificacao || "—"}</td><td>{s.tipo}</td><td>{dateBR(s.data_entrada)}</td></tr>)}</tbody></table>
          : <p className="text-sm text-slate-500">Nenhum sócio informado na base.</p>}
          <p className="mt-3 text-xs text-slate-500">Fonte: Receita Federal (Quadro de Sócios e Administradores). CPF não é armazenado nem exibido. Cargos executivos (diretoria, compras) dependem do Radar de Pessoas e Compradores (Fase 2).</p></div>}
        {tab === 6 && <div className="space-y-4">
          <table className="w-full text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="py-1 text-left">CNPJ</th><th className="text-left">Tipo</th><th className="text-left">Nome fantasia</th><th className="text-left">Local</th><th className="text-left">Situação</th></tr></thead>
            <tbody>{d.estabelecimentos_grupo.map((e: any) => <tr key={e.cnpj} className="border-t border-slate-100 dark:border-white/5"><td className="py-1.5"><Link className="font-mono text-electric" href={`/app/empresa/${e.cnpj}`}>{e.cnpj}</Link></td><td>{e.matriz ? "Matriz" : "Filial"}</td><td>{e.nome_fantasia || "—"}</td><td>{e.municipio}/{e.uf}</td><td>{e.situacao}</td></tr>)}</tbody></table>
          {d.participacoes_pj?.length > 0 && <div><div className="label">Empresas em que esta participa como sócia (relação potencial, não verificada)</div>
            <ul className="text-sm">{d.participacoes_pj.map((p: any) => <li key={p.cnpj_basico}>{p.razao_social} (raiz {p.cnpj_basico})</li>)}</ul></div>}
          <p className="text-xs text-slate-500">Mesma raiz de CNPJ = mesma empresa (confirmado). Controle societário e grupos econômicos com grafo: Radar de Grupos (Fase 3). Sócios em comum não comprovam grupo econômico.</p></div>}
        {tab === 7 && <div className="space-y-4 text-sm">
          <Notice tone="info">Localização automática de perfis (LinkedIn, Instagram, site) depende de integrações autorizadas (Fase 2). Enquanto isso, use as pesquisas direcionadas abaixo: abrem a busca pública da própria plataforma, sem coleta automatizada.</Notice>
          <div className="flex flex-wrap gap-2">
            <a className="btn-ghost" target="_blank" rel="noopener noreferrer" href={`https://www.google.com/search?q=${q}+site+oficial`}><ExternalLink className="h-4 w-4" />Buscar site oficial</a>
            <a className="btn-ghost" target="_blank" rel="noopener noreferrer" href={`https://www.linkedin.com/search/results/companies/?keywords=${q}`}><ExternalLink className="h-4 w-4" />Página no LinkedIn</a>
            <a className="btn-ghost" target="_blank" rel="noopener noreferrer" href={`https://www.google.com/search?q=${q}+portal+de+fornecedores`}><ExternalLink className="h-4 w-4" />Portal de fornecedores</a>
          </div>
          <div className="label">Pessoas-chave no LinkedIn</div>
          <div className="flex flex-wrap gap-2">{CARGOS_BUSCA.map((c) => <a key={c} className="btn-ghost !py-1" target="_blank" rel="noopener noreferrer" href={`https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(c)}%20${q}`}>Buscar {c}</a>)}</div>
        </div>}
        {tab === 8 && <ul className="divide-y divide-slate-100 text-sm dark:divide-white/5">{d.modulos.map((m: any) => <li key={m.aba} className="flex items-center justify-between gap-2 py-2"><span>{m.aba}{m.nota && <span className="block text-xs text-slate-500">{m.nota}</span>}</span>
          <Badge kind={m.status === "disponivel" ? "confirmado" : m.status === "parcial" ? "estimado" : "pendente"} label={m.status === "disponivel" ? "Disponível" : m.status === "parcial" ? "Parcial" : `Fase ${m.fase}`} /></li>)}</ul>}
      </div>
      <AddToListModal open={listModal} onClose={() => { setListModal(false); load(); }} cnpjs={[d.cnpj]} />
      <Modal open={corr} onClose={() => setCorr(false)} title="Reportar informação incorreta">
        <textarea className="input h-28" placeholder="Descreva o que está incorreto" value={corrTxt} onChange={(e) => setCorrTxt(e.target.value)} />
        <button className="btn-primary mt-3" disabled={corrTxt.trim().length < 5} onClick={enviarCorrecao}>Enviar</button>
      </Modal>
    </div>
  );
}
