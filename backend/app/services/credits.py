"""Sistema de créditos: preço por operação, saldo, consumo e cache (não cobrar duas vezes)."""
from fastapi import HTTPException


def balance(conn, org_id) -> int:
    return int(conn.execute("SELECT coalesce(sum(quantidade),0) AS s FROM app.credit_ledger WHERE org_id=%s",
                            (org_id,)).fetchone()["s"])


def price(conn, operacao: str) -> int:
    r = conn.execute("SELECT creditos FROM app.credit_prices WHERE operacao=%s", (operacao,)).fetchone()
    return int(r["creditos"]) if r else 0


def already_charged(conn, org_id, operacao: str, referencia: str, dias: int = 30) -> bool:
    return conn.execute("""SELECT 1 FROM app.credit_ledger WHERE org_id=%s AND operacao=%s AND referencia=%s
                           AND criado_em > now() - make_interval(days => %s) LIMIT 1""",
                        (org_id, operacao, referencia, dias)).fetchone() is not None


def charge(conn, org_id, user_id, operacao: str, referencia: str | None = None,
           custo_operacional: float | None = None, cache_dias: int = 30) -> int:
    """Debita créditos. Retorna a quantidade cobrada (0 se já cobrado e válido em cache)."""
    valor = price(conn, operacao)
    if valor == 0:
        return 0
    if referencia and already_charged(conn, org_id, operacao, referencia, cache_dias):
        return 0
    conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (str(org_id),))   # evita saldo negativo concorrente
    if balance(conn, org_id) < valor:
        raise HTTPException(402, f"Créditos insuficientes para esta operação ({valor} necessários).")
    conn.execute("INSERT INTO app.credit_ledger (org_id, user_id, operacao, quantidade, referencia, custo_operacional)"
                 " VALUES (%s,%s,%s,%s,%s,%s)", (org_id, user_id, operacao, -valor, referencia, custo_operacional))
    return valor
