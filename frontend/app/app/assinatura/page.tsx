"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, dateBR, num, statusPT } from "@/lib/format";
import { useSession } from "@/components/Session";
import { Notice, Spinner, Stat } from "@/components/ui";

export default function Assinatura() {
  const { me } = useSession();
  const [plans, setPlans] = useState<any[]>([]);
  useEffect(() => { api("/public/plans").then(setPlans).catch(() => {}); }, []);
  if (!me) return <Spinner />;
  const o = me.organizacao;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-extrabold">Minha Assinatura</h1>
      <div className="grid gap-3 md:grid-cols-4">
        <Stat label="Plano" value={o.plano} hint={o.status === "trial" ? `Demonstração até ${dateBR(o.trial_ate)}` : statusPT(o.status)} />
        <Stat label="Créditos disponíveis" value={num(me.creditos)} />
        <Stat label="Créditos mensais do plano" value={num(o.creditos_mensais)} />
        <Stat label="Usuários do plano" value={num(o.max_usuarios)} />
      </div>
      <Notice tone="info">Pagamento recorrente (cartão e Pix via Asaas), upgrade, downgrade, cupons e compra de créditos adicionais fazem parte da Fase 5. Até lá, alterações de plano são feitas pela equipe Grupo GDS.</Notice>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">{plans.map((p) => (
        <div key={p.slug} className={`card p-5 ${p.slug === o.plan_slug ? "ring-2 ring-electric" : ""}`}>
          <div className="font-bold">{p.nome}</div><div className="mt-1 text-2xl font-extrabold">{brl(Number(p.preco_mensal), false)}<span className="text-sm font-normal text-slate-500">/mês</span></div>
          <div className="mt-2 text-sm text-slate-500">{p.max_usuarios} usuário(s) · {num(p.creditos_mensais)} créditos/mês</div>
          {p.slug === o.plan_slug && <div className="mt-2 text-xs font-semibold text-electric">Plano atual</div>}
        </div>))}</div>
    </div>
  );
}
