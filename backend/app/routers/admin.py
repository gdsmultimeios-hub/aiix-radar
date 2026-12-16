"""Painel administrativo Grupo GDS (básico). Exige platform_role='gds_admin'. Tudo é auditado;
acesso a dados de uma organização cliente exige justificativa."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..db import tx
from ..security import Principal, audit, gds_admin
from .meta import integrations_status

router = APIRouter(prefix="/admin", tags=["admin-gds"])


@router.get("/overview")
def overview(p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        r = c.execute("""SELECT
            (SELECT count(*) FROM app.organizations) AS organizacoes,
            (SELECT count(*) FROM app.organizations WHERE status='active') AS ativas,
            (SELECT count(*) FROM app.organizations WHERE status='trial') AS em_trial,
            (SELECT count(*) FROM app.organizations WHERE status='blocked') AS bloqueadas,
            (SELECT count(*) FROM app.organizations WHERE status='canceled') AS canceladas,
            (SELECT count(*) FROM app.organizations WHERE status='past_due') AS inadimplentes,
            (SELECT count(*) FROM app.users) AS usuarios,
            (SELECT coalesce(sum(pl.preco_mensal),0) FROM app.organizations o JOIN app.plans pl ON pl.slug=o.plan_slug
              WHERE o.status='active') AS mrr_contratado,
            (SELECT count(*) FROM app.searches WHERE criado_em > now() - interval '30 days') AS pesquisas_30d,
            (SELECT coalesce(-sum(quantidade),0) FROM app.credit_ledger WHERE quantidade < 0
              AND criado_em > now() - interval '30 days') AS creditos_consumidos_30d,
            (SELECT coalesce(sum(custo_operacional),0) FROM app.credit_ledger WHERE criado_em > now() - interval '30 days') AS custo_operacional_30d,
            (SELECT count(*) FROM app.data_subject_requests WHERE status IN ('aberta','em_analise')) AS lgpd_abertas""").fetchone()
        r["arr_contratado"] = float(r["mrr_contratado"]) * 12
        r["base"] = c.execute("""SELECT fonte, referencia, status, linhas_gravadas, erros, iniciado_em, finalizado_em
                                 FROM ref.dataset_versions ORDER BY iniciado_em DESC LIMIT 10""").fetchall()
        r["nota"] = "MRR contratado = soma dos planos das contas ativas. Receita efetivamente recebida depende da integração de pagamentos (Fase 5)."
        audit(c, "admin.overview", user_id=p.user_id)
    return r


@router.get("/orgs")
def orgs(q: str | None = None, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        rows = c.execute("""SELECT o.id, o.nome, o.status, o.plan_slug, pl.nome AS plano, o.trial_ate, o.criado_em,
                                   (SELECT count(*) FROM app.memberships m WHERE m.org_id=o.id) AS usuarios,
                                   (SELECT coalesce(sum(quantidade),0) FROM app.credit_ledger l WHERE l.org_id=o.id) AS creditos
                            FROM app.organizations o LEFT JOIN app.plans pl ON pl.slug=o.plan_slug
                            WHERE (%s::text IS NULL OR o.nome ILIKE %s)
                            ORDER BY o.criado_em DESC LIMIT 200""", (q, f"%{q}%" if q else None)).fetchall()
        audit(c, "admin.orgs.listar", user_id=p.user_id)
    return rows


class OrgPatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(trial|active|past_due|blocked|canceled)$")
    plan_slug: str | None = None
    justificativa: str = Field(min_length=5)


@router.patch("/orgs/{org_id}")
def patch_org(org_id: str, body: OrgPatch, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        if not c.execute("SELECT 1 FROM app.organizations WHERE id=%s", (org_id,)).fetchone():
            raise HTTPException(404, "Organização não encontrada.")
        if body.plan_slug and not c.execute("SELECT 1 FROM app.plans WHERE slug=%s", (body.plan_slug,)).fetchone():
            raise HTTPException(422, "Plano inexistente.")
        c.execute("UPDATE app.organizations SET status=coalesce(%s,status), plan_slug=coalesce(%s,plan_slug) WHERE id=%s",
                  (body.status, body.plan_slug, org_id))
        audit(c, "admin.org.alterar", org_id, p.user_id, alvo=org_id,
              detalhes=body.model_dump(exclude={"justificativa"}), justificativa=body.justificativa)
    return {"ok": True}


class CreditIn(BaseModel):
    quantidade: int = Field(ge=-100000, le=100000)
    justificativa: str = Field(min_length=5)


@router.post("/orgs/{org_id}/credits")
def grant_credits(org_id: str, body: CreditIn, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        c.execute("INSERT INTO app.credit_ledger (org_id, user_id, operacao, quantidade, referencia) VALUES (%s,%s,'ajuste_admin',%s,%s)",
                  (org_id, p.user_id, body.quantidade, body.justificativa))
        audit(c, "admin.creditos", org_id, p.user_id, alvo=org_id, detalhes={"quantidade": body.quantidade},
              justificativa=body.justificativa)
    return {"ok": True}


@router.get("/orgs/{org_id}/users")
def org_users(org_id: str, justificativa: str = Query(min_length=5), p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        rows = c.execute("""SELECT u.id, u.nome, u.email, m.papel, u.bloqueado, u.mfa_ativo, u.ultimo_login
                            FROM app.memberships m JOIN app.users u ON u.id=m.user_id WHERE m.org_id=%s""", (org_id,)).fetchall()
        audit(c, "admin.org.usuarios", org_id, p.user_id, alvo=org_id, justificativa=justificativa)
    return rows


class UserPatch(BaseModel):
    bloqueado: bool
    justificativa: str = Field(min_length=5)


@router.patch("/users/{user_id}")
def patch_user(user_id: str, body: UserPatch, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        c.execute("UPDATE app.users SET bloqueado=%s, falhas_login=0 WHERE id=%s", (body.bloqueado, user_id))
        if body.bloqueado:
            c.execute("UPDATE app.sessions SET revogado_em=now() WHERE user_id=%s AND revogado_em IS NULL", (user_id,))
        audit(c, "admin.usuario.bloqueio", user_id=p.user_id, alvo=user_id, detalhes={"bloqueado": body.bloqueado},
              justificativa=body.justificativa)
    return {"ok": True}


@router.get("/plans")
def plans(p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        return c.execute("SELECT * FROM app.plans ORDER BY ordem").fetchall()


class PlanIn(BaseModel):
    nome: str
    preco_mensal: float = Field(ge=0)
    max_usuarios: int = Field(ge=1)
    creditos_mensais: int = Field(ge=0)
    modulos: list[str]
    ativo: bool = True


@router.put("/plans/{slug}")
def upsert_plan(slug: str, body: PlanIn, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        c.execute("""INSERT INTO app.plans (slug, nome, preco_mensal, max_usuarios, creditos_mensais, modulos, ativo)
                     VALUES (%s,%s,%s,%s,%s,%s,%s)
                     ON CONFLICT (slug) DO UPDATE SET nome=EXCLUDED.nome, preco_mensal=EXCLUDED.preco_mensal,
                       max_usuarios=EXCLUDED.max_usuarios, creditos_mensais=EXCLUDED.creditos_mensais,
                       modulos=EXCLUDED.modulos, ativo=EXCLUDED.ativo, atualizado_em=now()""",
                  (slug, body.nome, body.preco_mensal, body.max_usuarios, body.creditos_mensais, body.modulos, body.ativo))
        audit(c, "admin.plano.salvar", user_id=p.user_id, alvo=slug, detalhes=body.model_dump())
    return {"ok": True}


@router.get("/credit-prices")
def credit_prices(p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        return c.execute("SELECT * FROM app.credit_prices ORDER BY operacao").fetchall()


class PriceIn(BaseModel):
    creditos: int = Field(ge=0, le=1000)


@router.put("/credit-prices/{operacao}")
def set_price(operacao: str, body: PriceIn, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        c.execute("UPDATE app.credit_prices SET creditos=%s WHERE operacao=%s", (body.creditos, operacao))
        audit(c, "admin.preco_credito", user_id=p.user_id, alvo=operacao, detalhes={"creditos": body.creditos})
    return {"ok": True}


@router.get("/audit")
def audit_log(org_id: str | None = None, limite: int = Query(100, le=500), p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        return c.execute("""SELECT a.id, a.org_id, a.user_id, u.email, a.acao, a.alvo, a.detalhes, a.justificativa, a.criado_em
                            FROM app.audit_log a LEFT JOIN app.users u ON u.id=a.user_id
                            WHERE (%s::uuid IS NULL OR a.org_id=%s::uuid) ORDER BY a.criado_em DESC LIMIT %s""",
                         (org_id, org_id, limite)).fetchall()


@router.get("/integrations")
def admin_integrations(p: Principal = Depends(gds_admin)):
    return integrations_status()


@router.get("/lgpd")
def lgpd(p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        return c.execute("SELECT * FROM app.data_subject_requests ORDER BY criado_em DESC LIMIT 200").fetchall()


class LgpdPatch(BaseModel):
    status: str = Field(pattern="^(aberta|em_analise|atendida|indeferida)$")
    resposta: str | None = None


@router.patch("/lgpd/{rid}")
def lgpd_patch(rid: str, body: LgpdPatch, p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        c.execute("UPDATE app.data_subject_requests SET status=%s, resposta=%s, atualizado_em=now() WHERE id=%s",
                  (body.status, body.resposta, rid))
        audit(c, "admin.lgpd.atualizar", user_id=p.user_id, alvo=rid, detalhes={"status": body.status})
    return {"ok": True}


@router.get("/contacts")
def contacts(p: Principal = Depends(gds_admin)):
    with tx(platform_admin=True) as c:
        return c.execute("SELECT * FROM app.sales_contacts ORDER BY criado_em DESC LIMIT 300").fetchall()
