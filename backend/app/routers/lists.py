"""Minhas Listas: listas comerciais da organização + exportação autorizada (CSV/Excel)."""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from .. import cnpj as cnpjlib
from ..db import tx
from ..security import Principal, audit, current_principal
from ..services import credits
from ..services.companies import SearchFilters, search

router = APIRouter(prefix="/lists", tags=["listas"])


class ListIn(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    descricao: str | None = Field(default=None, max_length=500)


class ItemsIn(BaseModel):
    cnpjs: list[str] = Field(min_length=1, max_length=1000)
    observacao: str | None = Field(default=None, max_length=500)


def _get(c, list_id):
    r = c.execute("SELECT * FROM app.lists WHERE id=%s", (list_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Lista não encontrada.")
    return r


@router.get("")
def all_lists(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        return c.execute("""SELECT l.id, l.nome, l.descricao, l.criado_em, l.atualizado_em, count(li.cnpj) AS empresas
                            FROM app.lists l LEFT JOIN app.list_items li ON li.list_id=l.id
                            GROUP BY l.id ORDER BY l.atualizado_em DESC""").fetchall()


@router.post("")
def create(body: ListIn, p: Principal = Depends(current_principal)):
    p.require_role("membro")
    with tx(p.org_id, p.user_id) as c:
        r = c.execute("INSERT INTO app.lists (org_id, criado_por, nome, descricao) VALUES (%s,%s,%s,%s) RETURNING *",
                      (p.org_id, p.user_id, body.nome, body.descricao)).fetchone()
        audit(c, "lista.criar", p.org_id, p.user_id, alvo=str(r["id"]))
        return r


@router.patch("/{list_id}")
def update(list_id: str, body: ListIn, p: Principal = Depends(current_principal)):
    p.require_role("membro")
    with tx(p.org_id, p.user_id) as c:
        _get(c, list_id)
        return c.execute("UPDATE app.lists SET nome=%s, descricao=%s, atualizado_em=now() WHERE id=%s RETURNING *",
                         (body.nome, body.descricao, list_id)).fetchone()


@router.delete("/{list_id}")
def delete(list_id: str, p: Principal = Depends(current_principal)):
    p.require_role("membro")
    with tx(p.org_id, p.user_id) as c:
        _get(c, list_id)
        c.execute("DELETE FROM app.lists WHERE id=%s", (list_id,))
        audit(c, "lista.excluir", p.org_id, p.user_id, alvo=list_id)
    return {"ok": True}


@router.get("/{list_id}")
def items(list_id: str, p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        lst = _get(c, list_id)
        cnpjs = [r["cnpj"] for r in c.execute("SELECT cnpj FROM app.list_items WHERE list_id=%s", (list_id,)).fetchall()]
        res = search(c, SearchFilters(cnpjs=cnpjs, situacoes=[], por_pagina=200, incluir_demo=True)) if cnpjs else {"resultados": []}
        return {"lista": lst, "empresas": res["resultados"], "total": len(cnpjs)}


@router.post("/{list_id}/items")
def add_items(list_id: str, body: ItemsIn, p: Principal = Depends(current_principal)):
    p.require_role("membro")
    norm = [cnpjlib.normalize(x) for x in body.cnpjs]
    with tx(p.org_id, p.user_id) as c:
        _get(c, list_id)
        existentes = {r["cnpj"] for r in c.execute("SELECT cnpj FROM ref.estabelecimentos WHERE cnpj = ANY(%s)", (norm,)).fetchall()}
        adicionados = 0
        for x in dict.fromkeys(norm):
            if x in existentes:
                cur = c.execute("INSERT INTO app.list_items (list_id, org_id, cnpj, adicionado_por, observacao)"
                                " VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", (list_id, p.org_id, x, p.user_id, body.observacao))
                adicionados += cur.rowcount
        c.execute("UPDATE app.lists SET atualizado_em=now() WHERE id=%s", (list_id,))
    return {"adicionados": adicionados, "ignorados_nao_encontrados": [x for x in norm if x not in existentes]}


@router.delete("/{list_id}/items/{cnpj}")
def remove_item(list_id: str, cnpj: str, p: Principal = Depends(current_principal)):
    p.require_role("membro")
    with tx(p.org_id, p.user_id) as c:
        c.execute("DELETE FROM app.list_items WHERE list_id=%s AND cnpj=%s", (list_id, cnpjlib.normalize(cnpj)))
    return {"ok": True}


EXPORT_COLS = [("cnpj_formatado", "CNPJ"), ("razao_social", "Razão social"), ("nome_fantasia", "Nome fantasia"),
               ("situacao", "Situação"), ("matriz", "Matriz"), ("cnae_principal", "CNAE principal"),
               ("cnae_descricao", "Atividade"), ("municipio", "Município"), ("uf", "UF"), ("bairro", "Bairro"),
               ("cep", "CEP"), ("porte", "Porte cadastral"), ("capital_social", "Capital social (R$)"),
               ("data_inicio", "Início de atividade"), ("telefone", "Telefone comercial"), ("email", "E-mail corporativo"),
               ("fat_class", "Faturamento — classificação"), ("fat_min", "Faturamento mín. (R$)"),
               ("fat_max", "Faturamento máx. (R$)"), ("fonte", "Fonte")]


@router.get("/{list_id}/export")
def export(list_id: str, formato: str = "csv", p: Principal = Depends(current_principal)):
    if formato not in ("csv", "xlsx"):
        raise HTTPException(422, "Formato inválido. Use csv ou xlsx.")
    with tx(p.org_id, p.user_id) as c:
        lst = _get(c, list_id)
        cnpjs = [r["cnpj"] for r in c.execute("SELECT cnpj FROM app.list_items WHERE list_id=%s", (list_id,)).fetchall()]
        rows = search(c, SearchFilters(cnpjs=cnpjs, situacoes=[], por_pagina=200, incluir_demo=True))["resultados"] if cnpjs else []
        # Respeita a licença: fontes com pode_exportar=false (ex.: dados demonstrativos) não saem do sistema
        bloqueadas = {r["slug"] for r in c.execute("SELECT slug FROM ref.fontes WHERE NOT pode_exportar").fetchall()}
        omitidas = [r["cnpj"] for r in rows if r["fonte"] in bloqueadas]
        rows = [r for r in rows if r["fonte"] not in bloqueadas]
        credits.charge(c, p.org_id, p.user_id, "exportacao")
        c.execute("INSERT INTO app.exports (org_id, user_id, formato, origem, linhas, campos_omitidos) VALUES (%s,%s,%s,%s,%s,%s)",
                  (p.org_id, p.user_id, formato, f"lista:{list_id}", len(rows), ["telefone/e-mail de MEI ou webmail"]))
        audit(c, "lista.exportar", p.org_id, p.user_id, alvo=list_id, detalhes={"linhas": len(rows), "omitidas": len(omitidas)})
    flat = []
    for r in rows:
        d = dict(r)
        d["fat_class"] = r["faturamento"]["classificacao"]
        d["fat_min"], d["fat_max"] = r["faturamento"]["min"], r["faturamento"]["max"]
        d["matriz"] = "Matriz" if r["matriz"] else "Filial"
        flat.append(d)
    nome = "".join(ch if ch.isalnum() else "_" for ch in lst["nome"])[:60] or "lista"
    if formato == "csv":
        buf = io.StringIO()
        buf.write("﻿")
        w = csv.writer(buf, delimiter=";")
        w.writerow([h for _, h in EXPORT_COLS])
        for d in flat:
            w.writerow(["" if d.get(k) is None else d.get(k) for k, _ in EXPORT_COLS])
        data = buf.getvalue().encode("utf-8")
        mt = "text/csv; charset=utf-8"
    else:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Empresas"
        ws.append([h for _, h in EXPORT_COLS])
        for d in flat:
            ws.append([d.get(k) if not hasattr(d.get(k), "isoformat") else d.get(k).isoformat() for k, _ in EXPORT_COLS])
        ws2 = wb.create_sheet("Fontes e avisos")
        ws2.append(["Fonte", "Dados Abertos do CNPJ — Receita Federal"])
        ws2.append(["Faturamento", "Faixas estimadas pelo porte cadastral (confiança baixa), salvo quando 'confirmado'."])
        ws2.append(["Privacidade", "Telefones/e-mails de MEI e e-mails de webmail não são exportados (LGPD)."])
        bio = io.BytesIO()
        wb.save(bio)
        data = bio.getvalue()
        mt = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return StreamingResponse(io.BytesIO(data), media_type=mt,
                             headers={"Content-Disposition": f'attachment; filename="{nome}.{formato}"',
                                      "X-Linhas-Omitidas": str(len(omitidas))})
