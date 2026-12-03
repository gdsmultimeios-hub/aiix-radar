"""Cadastro, login, MFA (TOTP), recuperação de senha e controle de sessões."""
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

from ..config import settings
from ..db import tx
from ..security import (Principal, audit, create_access_token, current_principal, hash_password,
                        client_ip, new_token, password_policy, rate_limit, sha256, totp_valid, verify_password)
from ..services.notify import send_email

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_FALHAS = 5


class RegisterIn(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=10, max_length=128)
    empresa: str = Field(min_length=2, max_length=160)
    aceite_termos: bool


class LoginIn(BaseModel):
    email: EmailStr
    senha: str
    codigo_mfa: str | None = None
    org_id: UUID | None = None


def _issue(conn, user_id, org_id, request: Request) -> dict:
    sess = conn.execute(
        "INSERT INTO app.sessions (user_id, org_id, ip, user_agent, expira_em) VALUES (%s,%s,%s,%s,%s) RETURNING id",
        (user_id, org_id, client_ip(request),
         (request.headers.get("user-agent") or "")[:300],
         datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_ttl_minutes))).fetchone()
    return {"access_token": create_access_token(user_id, org_id, sess["id"]), "token_type": "bearer"}


@router.post("/register", dependencies=[Depends(rate_limit("register", 5, 3600))])
def register(body: RegisterIn, request: Request):
    if not body.aceite_termos:
        raise HTTPException(422, "É necessário aceitar os Termos de Uso e a Política de Privacidade.")
    password_policy(body.senha)
    email = body.email.lower()
    with tx(platform_admin=True) as c:  # criação de tenant: operação de sistema, auditada
        if c.execute("SELECT 1 FROM app.users WHERE email=%s", (email,)).fetchone():
            raise HTTPException(409, "Já existe uma conta com este e-mail.")
        org = c.execute(
            "INSERT INTO app.organizations (nome, plan_slug, status, trial_ate) VALUES (%s,%s,'trial',%s) RETURNING id",
            (body.empresa.strip(), settings.trial_plan, date.today() + timedelta(days=settings.trial_days))).fetchone()
        user = c.execute("INSERT INTO app.users (email, nome, senha_hash) VALUES (%s,%s,%s) RETURNING id",
                         (email, body.nome.strip(), hash_password(body.senha))).fetchone()
        c.execute("INSERT INTO app.memberships (org_id, user_id, papel) VALUES (%s,%s,'owner')", (org["id"], user["id"]))
        c.execute("INSERT INTO app.credit_ledger (org_id, user_id, operacao, quantidade, referencia)"
                  " VALUES (%s,%s,'credito_trial',%s,'período de demonstração')",
                  (org["id"], user["id"], settings.trial_credits))
        audit(c, "auth.register", org["id"], user["id"], detalhes={"aceite_termos": True},
              ip=client_ip(request))
        return _issue(c, user["id"], org["id"], request)


@router.post("/login", dependencies=[Depends(rate_limit("login", 10, 300))])
def login(body: LoginIn, request: Request):
    email = body.email.lower()
    with tx() as c:
        u = c.execute("SELECT * FROM app.users WHERE email=%s", (email,)).fetchone()
        if not u or u["bloqueado"]:
            raise HTTPException(401, "E-mail ou senha inválidos.")
        if u["falhas_login"] >= MAX_FALHAS:
            raise HTTPException(423, "Conta temporariamente bloqueada por tentativas inválidas. Redefina sua senha.")
        senha_ok = verify_password(body.senha, u["senha_hash"])
        if not senha_ok:
            # grava a falha ANTES de responder (a exceção desfaria a transação)
            c.execute("UPDATE app.users SET falhas_login = falhas_login + 1 WHERE id=%s", (u["id"],))
            audit(c, "auth.login_falhou", None, u["id"], ip=client_ip(request))
    if not senha_ok:
        raise HTTPException(401, "E-mail ou senha inválidos.")
    with tx() as c:
        if u["mfa_ativo"]:
            if not body.codigo_mfa:
                raise HTTPException(401, detail={"mfa_required": True, "message": "Informe o código do autenticador."})
            if not totp_valid(u["mfa_secret"], body.codigo_mfa):
                raise HTTPException(401, "Código de autenticação inválido.")
        c.execute("SELECT set_config('app.user_id', %s, true)", (str(u["id"]),))
        orgs = c.execute("SELECT org_id FROM app.memberships WHERE user_id=%s ORDER BY criado_em", (u["id"],)).fetchall()
        if not orgs:
            raise HTTPException(403, "Usuário sem organização vinculada.")
        org_ids = [o["org_id"] for o in orgs]
        org_id = body.org_id if body.org_id in org_ids else org_ids[0]
        c.execute("UPDATE app.users SET falhas_login=0, ultimo_login=now() WHERE id=%s", (u["id"],))
        audit(c, "auth.login", org_id, u["id"], ip=client_ip(request))
        return _issue(c, u["id"], org_id, request)


@router.get("/me")
def me(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        org = c.execute("""SELECT o.id, o.nome, o.status, o.trial_ate, o.plan_slug, pl.nome AS plano, pl.modulos,
                                  pl.creditos_mensais, pl.max_usuarios
                           FROM app.organizations o JOIN app.plans pl ON pl.slug=o.plan_slug WHERE o.id=%s""",
                        (p.org_id,)).fetchone()
        saldo = c.execute("SELECT coalesce(sum(quantidade),0) AS s FROM app.credit_ledger WHERE org_id=%s",
                          (p.org_id,)).fetchone()["s"]
        mfa = c.execute("SELECT mfa_ativo FROM app.users WHERE id=%s", (p.user_id,)).fetchone()["mfa_ativo"]
        orgs = c.execute("""SELECT m.org_id, m.papel FROM app.memberships m WHERE m.user_id=%s""", (p.user_id,)).fetchall()
    return {"user": {"id": p.user_id, "nome": p.nome, "email": p.email, "papel": p.papel,
                     "platform_role": p.platform_role, "mfa_ativo": mfa},
            "organizacao": org, "creditos": int(saldo), "organizacoes": orgs}


@router.post("/logout")
def logout(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        c.execute("UPDATE app.sessions SET revogado_em=now() WHERE id=%s", (p.session_id,))
    return {"ok": True}


@router.get("/sessions")
def sessions(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        rows = c.execute("""SELECT id, ip::text, user_agent, criado_em, expira_em, revogado_em, (id=%s) AS atual
                            FROM app.sessions WHERE user_id=%s ORDER BY criado_em DESC LIMIT 20""",
                         (p.session_id, p.user_id)).fetchall()
    return rows


@router.post("/sessions/{sid}/revoke")
def revoke(sid: UUID, p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        c.execute("UPDATE app.sessions SET revogado_em=now() WHERE id=%s AND user_id=%s", (sid, p.user_id))
    return {"ok": True}


# ---------------- Recuperação de senha ----------------
class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    nova_senha: str


@router.post("/password/forgot", dependencies=[Depends(rate_limit("forgot", 5, 3600))])
def forgot(body: ForgotIn):
    token = new_token()
    with tx() as c:
        u = c.execute("SELECT id FROM app.users WHERE email=%s", (body.email.lower(),)).fetchone()
        if u:
            c.execute("INSERT INTO app.password_resets (token_hash, user_id, expira_em) VALUES (%s,%s,%s)",
                      (sha256(token), u["id"], datetime.now(timezone.utc) + timedelta(hours=1)))
            sent = send_email(body.email, "AIIX RADAR — redefinição de senha",
                              f"Use este código para redefinir sua senha (válido por 1 hora): {token}")
            if not sent and settings.is_dev:
                # Sem SMTP configurado: em desenvolvimento devolvemos o token para permitir o teste do fluxo.
                return {"ok": True, "dev_token": token, "aviso": "SMTP não configurado (somente desenvolvimento)."}
    # Resposta idêntica exista ou não o e-mail (evita enumeração de contas)
    return {"ok": True}


@router.post("/password/reset", dependencies=[Depends(rate_limit("reset", 10, 3600))])
def reset(body: ResetIn):
    password_policy(body.nova_senha)
    with tx() as c:
        r = c.execute("SELECT * FROM app.password_resets WHERE token_hash=%s", (sha256(body.token),)).fetchone()
        if not r or r["usado_em"] or r["expira_em"] < datetime.now(timezone.utc):
            raise HTTPException(400, "Código inválido ou expirado.")
        c.execute("UPDATE app.users SET senha_hash=%s, falhas_login=0 WHERE id=%s",
                  (hash_password(body.nova_senha), r["user_id"]))
        c.execute("UPDATE app.password_resets SET usado_em=now() WHERE token_hash=%s", (r["token_hash"],))
        c.execute("UPDATE app.sessions SET revogado_em=now() WHERE user_id=%s AND revogado_em IS NULL", (r["user_id"],))
        audit(c, "auth.password_reset", None, r["user_id"])
    return {"ok": True}


# ---------------- MFA (TOTP) ----------------
class CodeIn(BaseModel):
    codigo: str


@router.post("/mfa/setup")
def mfa_setup(p: Principal = Depends(current_principal)):
    secret = pyotp.random_base32()
    with tx(p.org_id, p.user_id) as c:
        c.execute("UPDATE app.users SET mfa_secret=%s, mfa_ativo=false WHERE id=%s", (secret, p.user_id))
    uri = pyotp.TOTP(secret).provisioning_uri(name=p.email, issuer_name="AIIX RADAR")
    return {"secret": secret, "otpauth_uri": uri}


@router.post("/mfa/enable")
def mfa_enable(body: CodeIn, p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        u = c.execute("SELECT mfa_secret FROM app.users WHERE id=%s", (p.user_id,)).fetchone()
        if not totp_valid(u["mfa_secret"], body.codigo):
            raise HTTPException(400, "Código inválido.")
        c.execute("UPDATE app.users SET mfa_ativo=true WHERE id=%s", (p.user_id,))
        audit(c, "auth.mfa_ativado", p.org_id, p.user_id)
    return {"ok": True}


@router.post("/mfa/disable")
def mfa_disable(body: CodeIn, p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        u = c.execute("SELECT mfa_secret FROM app.users WHERE id=%s", (p.user_id,)).fetchone()
        if not totp_valid(u["mfa_secret"], body.codigo):
            raise HTTPException(400, "Código inválido.")
        c.execute("UPDATE app.users SET mfa_ativo=false, mfa_secret=NULL WHERE id=%s", (p.user_id,))
        audit(c, "auth.mfa_desativado", p.org_id, p.user_id)
    return {"ok": True}
