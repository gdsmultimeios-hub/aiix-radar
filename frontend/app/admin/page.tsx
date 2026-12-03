"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, dateBR, num } from "@/lib/format";
import { useSession } from "@/components/Session";
import { Badge, Modal, Notice, Spinner, Stat, useToast } from "@/components/ui";

const TABS = ["Visão geral", "Clientes", "Planos", "Preços de créditos", "Integrações", "Auditoria", "LGPD"];

export default function Admin() {
  const { me } = useSession();
  const [tab, setTab] = useState(0);
  const [ov, setOv] = useState<any>(null);
  const [orgs, setOrgs] = useState<any[]>([]);
  const [plans, setPlans] = useState<any[]>([]);
  const [prices, setPrices] = useState<any[]>([]);
  const [integ, setInteg] = useState<any[]>([]);
  const [audit, setAudit] = useState<any[]>([]);
  const [lgpd, setLgpd] = useState<any[]>([]);
  const [erro, setErro] = useState("");
  const [acao, setAcao] = useState<{ org: any; tipo: "status" | "creditos" | "plano" } | null>(null);
  const [val, setVal] = useState("");
  const [just, setJust] = useState("");
  const toast = useToast();
  const load = async () => {
    try {
      const [a, b, c, d, e, f, g] = await Promise.all([api("/admin/overview"), api("/admin/orgs"), api("/admin/plans"), api("/admin/credit-prices"), api("/admin/integrations"), api("/admin/audit"), api("/admin/lgpd")]);
      setOv(a); setOrgs(b); setPlans(c); setPrices(d); setInteg(e); setAudit(f); setLgpd(g);
    } catch (e: any) { setErro(e.message); }
  };
  useEffect(() => { if (me?.user.platform_role === "gds_admin") load(); }, [me]);
  if (!me) return <Spinner />;
  if (me.user.platform_role !== "gds_admin") return <Notice tone="error">Acesso exclusivo aos administradores do Grupo GDS.</Notice>;
  if (erro) return <Notice tone="error">{erro}</Notice>;
  if (!ov) return <Spinner />;

  const executar = async () => {
    if (!acao) return;
    try {
      if (acao.tipo === "creditos") await api(`/admin/orgs/${acao.org.id}/credits`, { body: { quantidade: Number(val), justificativa: just } });
      else await api(`/admin/orgs/${acao.org.id}`, { method: "PATCH", body: { [acao.tipo === "status" ? "status" : "plan_slug"]: val, justificativa: just } });
      toast({ tone: "ok", text: "Alteração registrada e auditada." }); setAcao(null); setVal(""); setJust(""); load();
    } catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  const salvarPlano = async (p: any) => {
    try { await api(`/admin/plans/${p.slug}`, { method: "PUT", body: { nome: p.nome, preco_mensal: Number(p.preco_mensal), max_usuarios: Number(p.max_usuarios), creditos_mensais: Number(p.creditos_mensais), modulos: p.modulos, ativo: p.ativo } });
      toast({ tone: "ok", text: `Plano ${p.nome} salvo.` }); } catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  const editPlan = (i: number, k: string, v: any) => setPlans((ps) => ps.map((p, j) => (j === i ? { ...p, [k]: v } : p)));

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-extrabold">Painel administrativo — Grupo GDS</h1><p className="text-sm text-slate-500">Todas as ações são registradas na auditoria. Alterações em contas de clientes exigem justificativa.</p></div>
      <div className="flex gap-1 overflow-x-auto" role="tablist">{TABS.map((t, i) => <button key={t} role="tab" aria-selected={tab === i} onClick={() => setTab(i)} className={`whitespace-nowrap rounded-xl px-3 py-1.5 text-sm font-semibold ${tab === i ? "bg-electric text-white" : "hover:bg-slate-200 dark:hover:bg-white/10"}`}>{t}</button>)}</div>
      {tab === 0 && <div className="space-y-4">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-6">
          <Stat label="Organizações" value={num(ov.organizacoes)} /><Stat label="Ativas" value={num(ov.ativas)} /><Stat label="Em demonstração" value={num(ov.em_trial)} />
          <Stat label="Inadimplentes" value={num(ov.inadimplentes)} /><Stat label="Bloqueadas" value={num(ov.bloqueadas)} /><Stat label="Canceladas" value={num(ov.canceladas)} />
          <Stat label="Usuários" value={num(ov.usuarios)} /><Stat label="MRR contratado" value={brl(Number(ov.mrr_contratado))} /><Stat label="ARR contratado" value={brl(Number(ov.arr_contratado))} />
          <Stat label="Pesquisas (30 dias)" value={num(ov.pesquisas_30d)} /><Stat label="Créditos consumidos (30 dias)" value={num(ov.creditos_consumidos_30d)} /><Stat label="Solicitações LGPD abertas" value={num(ov.lgpd_abertas)} />
        </div>
        <Notice tone="info">{ov.nota} Custos de infraestrutura e de IA por cliente: Fase 5.</Notice>
        <div className="card p-4"><div className="mb-2 font-bold">Cargas da base cadastral (ETL)</div>
          <table className="w-full text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="text-left">Fonte</th><th className="text-left">Referência</th><th className="text-left">Status</th><th className="text-left">Linhas</th><th className="text-left">Erros</th><th className="text-left">Fim</th></tr></thead>
            <tbody>{ov.base.map((b: any, i: number) => <tr key={i} className="border-t border-slate-100 dark:border-white/5"><td className="py-1">{b.fonte}</td><td>{b.referencia}</td><td><Badge kind={b.status === "success" ? "confirmado" : b.status === "failed" ? "conflitante" : "estimado"} label={b.status} /></td><td>{num(b.linhas_gravadas)}</td><td>{num(b.erros)}</td><td>{dateBR(b.finalizado_em)}</td></tr>)}</tbody></table>
          {!ov.base.length && <p className="text-sm text-slate-500">Nenhuma carga executada. Rode o ETL da Receita Federal (ver docs/INSTALACAO.md).</p>}</div>
      </div>}
      {tab === 1 && <div className="card overflow-x-auto"><table className="w-full text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-white/5"><tr><th className="px-3 py-2 text-left">Organização</th><th className="text-left">Status</th><th className="text-left">Plano</th><th className="text-left">Usuários</th><th className="text-left">Créditos</th><th className="text-left">Criada</th><th /></tr></thead>
        <tbody>{orgs.map((o) => <tr key={o.id} className="border-t border-slate-100 dark:border-white/5"><td className="px-3 py-2 font-semibold">{o.nome}</td><td><Badge kind={o.status === "active" ? "confirmado" : o.status === "blocked" ? "conflitante" : "estimado"} label={o.status} /></td><td>{o.plan_slug}</td><td>{o.usuarios}</td><td>{num(Number(o.creditos))}</td><td>{dateBR(o.criado_em)}</td>
          <td className="space-x-1 whitespace-nowrap px-2"><button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => { setAcao({ org: o, tipo: "status" }); setVal(o.status === "blocked" ? "active" : "blocked"); }}>{o.status === "blocked" ? "Desbloquear" : "Bloquear/Status"}</button>
            <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => { setAcao({ org: o, tipo: "plano" }); setVal(o.plan_slug); }}>Plano</button>
            <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => { setAcao({ org: o, tipo: "creditos" }); setVal("100"); }}>Créditos</button></td></tr>)}</tbody></table></div>}
      {tab === 2 && <div className="grid gap-3 md:grid-cols-2">{plans.map((p, i) => <div key={p.slug} className="card space-y-2 p-4">
        <div className="font-bold">{p.slug}</div>
        <div className="grid grid-cols-2 gap-2"><label className="text-xs">Nome<input className="input" value={p.nome} onChange={(e) => editPlan(i, "nome", e.target.value)} /></label>
          <label className="text-xs">Mensalidade (R$)<input type="number" className="input" value={p.preco_mensal} onChange={(e) => editPlan(i, "preco_mensal", e.target.value)} /></label>
          <label className="text-xs">Usuários<input type="number" className="input" value={p.max_usuarios} onChange={(e) => editPlan(i, "max_usuarios", e.target.value)} /></label>
          <label className="text-xs">Créditos/mês<input type="number" className="input" value={p.creditos_mensais} onChange={(e) => editPlan(i, "creditos_mensais", e.target.value)} /></label></div>
        <label className="text-xs">Módulos (separados por vírgula)<input className="input" value={p.modulos.join(",")} onChange={(e) => editPlan(i, "modulos", e.target.value.split(",").map((x: string) => x.trim()).filter(Boolean))} /></label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={p.ativo} onChange={(e) => editPlan(i, "ativo", e.target.checked)} />Ativo</label>
        <button className="btn-primary" onClick={() => salvarPlano(p)}>Salvar</button></div>)}</div>}
      {tab === 3 && <div className="card p-4"><table className="w-full text-sm"><tbody>{prices.map((p) => <tr key={p.operacao} className="border-t border-slate-100 dark:border-white/5"><td className="py-2"><div className="font-semibold">{p.operacao}</div><div className="text-xs text-slate-500">{p.descricao}</div></td>
        <td className="w-40"><input type="number" min={0} className="input" defaultValue={p.creditos} onBlur={async (e) => { if (Number(e.target.value) !== p.creditos) { await api(`/admin/credit-prices/${p.operacao}`, { method: "PUT", body: { creditos: Number(e.target.value) } }); toast({ tone: "ok", text: "Preço atualizado." }); load(); } }} aria-label={`Créditos de ${p.operacao}`} /></td></tr>)}</tbody></table></div>}
      {tab === 4 && <div className="grid gap-3 md:grid-cols-2">{integ.map((i) => <div key={i.provedor} className="card p-4"><div className="flex justify-between"><b>{i.nome}</b><Badge kind={i.status === "ativo" ? "confirmado" : "pendente"} label={i.status} /></div><div className="mt-1 text-xs text-slate-500">{i.recursos.join(" · ")}</div></div>)}
        <div className="md:col-span-2"><Notice tone="info">Credenciais de provedores são definidas por variáveis de ambiente do servidor (nunca no navegador). Ver docs/INSTALACAO.md.</Notice></div></div>}
      {tab === 5 && <div className="card overflow-x-auto"><table className="w-full text-xs"><thead className="text-left uppercase text-slate-500"><tr><th className="px-3 py-2">Data</th><th>Usuário</th><th>Ação</th><th>Alvo</th><th>Justificativa</th></tr></thead>
        <tbody>{audit.map((a) => <tr key={a.id} className="border-t border-slate-100 dark:border-white/5"><td className="px-3 py-1.5">{new Date(a.criado_em).toLocaleString("pt-BR")}</td><td>{a.email || "—"}</td><td className="font-mono">{a.acao}</td><td className="font-mono">{a.alvo || "—"}</td><td>{a.justificativa || ""}</td></tr>)}</tbody></table></div>}
      {tab === 6 && <div className="card p-4">{lgpd.length ? <ul className="divide-y divide-slate-100 text-sm dark:divide-white/5">{lgpd.map((r) => <li key={r.id} className="flex items-start justify-between gap-3 py-2"><div><b>{r.tipo}</b> · {r.nome} ({r.email}) · {dateBR(r.criado_em)}<div className="text-slate-500">{r.descricao}</div></div>
        <select className="input !w-36" value={r.status} onChange={async (e) => { await api(`/admin/lgpd/${r.id}`, { method: "PATCH", body: { status: e.target.value } }); load(); }} aria-label="Status"><option value="aberta">Aberta</option><option value="em_analise">Em análise</option><option value="atendida">Atendida</option><option value="indeferida">Indeferida</option></select></li>)}</ul>
        : <p className="text-sm text-slate-500">Nenhuma solicitação de titular.</p>}</div>}

      <Modal open={!!acao} onClose={() => setAcao(null)} title={acao ? `${acao.org.nome}: ${acao.tipo === "status" ? "alterar status" : acao.tipo === "plano" ? "alterar plano" : "ajustar créditos"}` : ""}>
        <div className="space-y-3">
          {acao?.tipo === "status" && <select className="input" value={val} onChange={(e) => setVal(e.target.value)} aria-label="Status"><option value="trial">trial</option><option value="active">active</option><option value="past_due">past_due</option><option value="blocked">blocked</option><option value="canceled">canceled</option></select>}
          {acao?.tipo === "plano" && <select className="input" value={val} onChange={(e) => setVal(e.target.value)} aria-label="Plano">{plans.map((p) => <option key={p.slug} value={p.slug}>{p.nome}</option>)}</select>}
          {acao?.tipo === "creditos" && <input type="number" className="input" value={val} onChange={(e) => setVal(e.target.value)} aria-label="Quantidade (negativo para remover)" />}
          <textarea className="input h-20" placeholder="Justificativa (obrigatória, fica na auditoria)" value={just} onChange={(e) => setJust(e.target.value)} />
          <button className="btn-primary w-full" disabled={just.trim().length < 5} onClick={executar}>Confirmar</button>
        </div>
      </Modal>
    </div>
  );
}
