"""Senhas (bcrypt), tokens JWT de sessão, TOTP (MFA) e dependências de autorização."""
import hashlib
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
import jwt
import pyotp
from fastapi import Depends, Header, HTTPException, Request, status

from .config import settings
from .db import tx

ROLE_RANK = {"leitor": 0, "membro": 1, "admin": 2, "owner": 3}


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt(rounds=12)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode()[:72], hashed.encode())
    except ValueError:
        return False


def password_policy(pw: str) -> None:
    if len(pw) < 10 or pw.isalpha() or pw.isdigit():
        raise HTTPException(422, "A senha deve ter ao menos 10 caracteres, com letras e números.")


def sha256(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(user_id: UUID, org_id: UUID, session_id: UUID) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "org": str(org_id), "sid": str(session_id),
               "iat": now, "exp": now + timedelta(minutes=settings.jwt_ttl_minutes)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def totp_valid(secret: str, code: str) -> bool:
    return bool(secret) and pyotp.TOTP(secret).verify((code or "").strip(), valid_window=1)


@dataclass
class Principal:
    user_id: UUID
    org_id: UUID
    session_id: UUID
    papel: str
    nome: str
    email: str
    platform_role: str | None
    org_status: str

    def require_role(self, minimo: str) -> None:
        if ROLE_RANK[self.papel] < ROLE_RANK[minimo]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Permissão insuficiente para esta ação.")


def current_principal(authorization: str | None = Header(default=None)) -> Principal:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Autenticação necessária.")
    try:
        data = jwt.decode(authorization[7:], settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Sessão inválida ou expirada.")
    with tx(org_id=data["org"], user_id=data["sub"]) as c:
        row = c.execute(
            """SELECT u.id, u.nome, u.email, u.platform_role, u.bloqueado, m.papel, o.status AS org_status,
                      s.revogado_em, s.expira_em
               FROM app.sessions s JOIN app.users u ON u.id = s.user_id
               JOIN app.memberships m ON m.user_id = u.id AND m.org_id = %s
               JOIN app.organizations o ON o.id = m.org_id
               WHERE s.id = %s AND s.user_id = %s""",
            (data["org"], data["sid"], data["sub"])).fetchone()
    if not row or row["revogado_em"] or row["expira_em"] < datetime.now(timezone.utc):
        raise HTTPException(401, "Sessão encerrada. Faça login novamente.")
    if row["bloqueado"]:
        raise HTTPException(403, "Usuário bloqueado.")
    if row["org_status"] in ("blocked", "canceled") and row["platform_role"] != "gds_admin":
        raise HTTPException(403, "A conta da organização está bloqueada ou cancelada. Fale com o suporte.")
    return Principal(user_id=row["id"], org_id=UUID(data["org"]), session_id=UUID(data["sid"]),
                     papel=row["papel"], nome=row["nome"], email=row["email"],
                     platform_role=row["platform_role"], org_status=row["org_status"])


def gds_admin(p: Principal = Depends(current_principal)) -> Principal:
    if p.platform_role != "gds_admin":
        raise HTTPException(403, "Acesso exclusivo aos administradores do Grupo GDS.")
    return p


# ---- Rate limiting simples em memória (substituir por Redis em produção multi-instância) ----
_hits: dict[str, deque] = defaultdict(deque)


def rate_limit(bucket: str, limit: int, window_s: int):
    def dep(request: Request):
        key = f"{bucket}:{request.client.host if request.client else 'x'}"
        now = time.monotonic()
        q = _hits[key]
        while q and now - q[0] > window_s:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, "Muitas requisições. Aguarde alguns instantes e tente novamente.")
        q.append(now)
    return dep


def reset_rate_limits() -> None:
    _hits.clear()


def client_ip(request: Request | None) -> str | None:
    import ipaddress
    host = request.client.host if request is not None and request.client else None
    try:
        return str(ipaddress.ip_address(host)) if host else None
    except ValueError:
        return None


def audit(conn, acao: str, org_id=None, user_id=None, alvo: str | None = None,
          detalhes: dict | None = None, justificativa: str | None = None, ip: str | None = None) -> None:
    from psycopg.types.json import Jsonb
    conn.execute("INSERT INTO app.audit_log (org_id, user_id, acao, alvo, detalhes, justificativa, ip)"
                 " VALUES (%s,%s,%s,%s,%s,%s,%s)",
                 (org_id, user_id, acao, alvo, Jsonb(detalhes or {}), justificativa, ip))
