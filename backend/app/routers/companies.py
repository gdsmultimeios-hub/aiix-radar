"""Radar de Empresas (busca avançada), Radar Geográfico, consulta de CNPJ e Ficha 360°."""
import time

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from .. import cnpj as cnpjlib
from ..config import settings
from ..db import tx
from ..security import Principal, audit, current_principal
from ..services import brasilapi, credits
from ..services.companies import FAIXAS_FATURAMENTO, QueryError, SearchFilters, detail, geo_aggregate, save_from_provider, search

router = APIRouter(tags=["empresas"])


def _guard_demo(f: SearchFilters) -> None:
    if f.incluir_demo and not settings.allow_demo_data:
        raise HTTPException(400, "Dados demonstrativos estão desativados neste ambiente.")


def _log(c, p: Principal, modulo: str, f: SearchFilters, total: int, t0: float) -> None:
    c.execute("INSERT INTO app.searches (org_id, user_id, modulo, filtros, total, duracao_ms, fontes)"
              " VALUES (%s,%s,%s,%s,%s,%s,%s)",
              (p.org_id, p.user_id, modulo, Jsonb(f.model_dump(mode="json", exclude_defaults=True)), total,
               int((time.monotonic() - t0) * 1000), Jsonb(["receita_federal"])))


@router.post("/companies/search")
def company_search(f: SearchFilters, p: Principal = Depends(current_principal)):
    _guard_demo(f)
    t0 = time.monotonic()
    with tx(p.org_id, p.user_id) as c:
        try:
            res = search(c, f)
        except QueryError as e:
            raise HTTPException(422, str(e))
        credits.charge(c, p.org_id, p.user_id, "busca_avancada")
        _log(c, p, "geo_radar" if f.raio_km else "company_radar", f, res["total"], t0)
    return res


@router.post("/geo/map")
def geo_map(f: SearchFilters, p: Principal = Depends(current_principal)):
    _guard_demo(f)
    with tx(p.org_id, p.user_id) as c:
        try:
            res = geo_aggregate(c, f)
        except QueryError as e:
            raise HTTPException(422, str(e))
        credits.charge(c, p.org_id, p.user_id, "geo_radar")
    return res


@router.get("/companies/{cnpj}")
def company_detail(cnpj: str, atualizar: bool = False, p: Principal = Depends(current_principal)):
    """Ficha 360°. Se o CNPJ não estiver na base local (ou atualizar=true), consulta a fonte online."""
    c14 = cnpjlib.normalize(cnpj)
    if not cnpjlib.is_valid(c14):
        raise HTTPException(422, "CNPJ inválido (dígitos verificadores não conferem).")
    with tx(p.org_id, p.user_id) as c:
        data = None if atualizar else detail(c, c14)
        fonte_online = None
        if data is None:
            try:
                cobrado = credits.charge(c, p.org_id, p.user_id, "consulta_cadastral_online", referencia=c14)
                j = brasilapi.fetch_cnpj(c14)
            except brasilapi.ProviderUnavailable as e:
                raise HTTPException(503, "CNPJ não está na base local e a fonte on-line está indisponível no momento. Tente novamente em alguns minutos.")
            if j is None:
                raise HTTPException(404, "CNPJ não encontrado na Receita Federal.")
            save_from_provider(c, brasilapi.to_rows(j), "brasilapi", f"{settings.brasilapi_base}/cnpj/v1/{c14}")
            data = detail(c, c14)
            fonte_online = {"fonte": "brasilapi", "creditos_cobrados": cobrado}
        if data.get("demonstrativo") and not settings.allow_demo_data:
            raise HTTPException(404, "CNPJ não encontrado.")
        c.execute("INSERT INTO app.searches (org_id, user_id, modulo, filtros, total, fontes) VALUES (%s,%s,'cnpj',%s,1,%s)",
                  (p.org_id, p.user_id, Jsonb({"cnpj": c14}), Jsonb([fonte_online["fonte"] if fonte_online else "base_local"])))
        audit(c, "empresa.ficha", p.org_id, p.user_id, alvo=c14)
        data["consulta_online"] = fonte_online
        data["listas"] = c.execute("""SELECT l.id, l.nome FROM app.list_items li JOIN app.lists l ON l.id=li.list_id
                                      WHERE li.cnpj=%s ORDER BY l.nome""", (c14,)).fetchall()
    return data


class BatchIn(BaseModel):
    cnpjs: list[str] = Field(min_length=1, max_length=1000)


@router.post("/companies/batch")
def batch_lookup(body: BatchIn, p: Principal = Depends(current_principal)):
    """Pesquisa em lote na base local. Informa válidos, inválidos e não encontrados."""
    norm = [cnpjlib.normalize(x) for x in body.cnpjs]
    validos = [x for x in dict.fromkeys(norm) if cnpjlib.is_valid(x)]
    invalidos = [x for x in body.cnpjs if not cnpjlib.is_valid(cnpjlib.normalize(x))]
    f = SearchFilters(cnpjs=validos, situacoes=[], por_pagina=200)
    with tx(p.org_id, p.user_id) as c:
        res = search(c, f)
    achados = {r["cnpj"] for r in res["resultados"]}
    return {"resultados": res["resultados"], "invalidos": invalidos,
            "nao_encontrados_na_base": [x for x in validos if x not in achados]}


@router.get("/financial/faixas")
def faixas():
    return [{"slug": s, "nome": n, "min": lo, "max": hi} for s, n, lo, hi in FAIXAS_FATURAMENTO]


# ---------------- Modelos de pesquisa salvos ----------------
class SavedIn(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    modulo: str = Field(pattern="^(company_radar|geo_radar)$")
    filtros: dict


@router.get("/saved-searches")
def saved_list(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        return c.execute("SELECT id, nome, modulo, filtros, criado_em FROM app.saved_searches ORDER BY criado_em DESC").fetchall()


@router.post("/saved-searches")
def saved_create(body: SavedIn, p: Principal = Depends(current_principal)):
    SearchFilters(**body.filtros)  # valida
    with tx(p.org_id, p.user_id) as c:
        return c.execute("INSERT INTO app.saved_searches (org_id, user_id, nome, modulo, filtros) VALUES (%s,%s,%s,%s,%s)"
                         " RETURNING id, nome, modulo, filtros, criado_em",
                         (p.org_id, p.user_id, body.nome, body.modulo, Jsonb(body.filtros))).fetchone()


@router.delete("/saved-searches/{sid}")
def saved_delete(sid: str, p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        c.execute("DELETE FROM app.saved_searches WHERE id=%s", (sid,))
    return {"ok": True}
