"""Radar de Empresas, Radar Geográfico e Ficha 360°: consultas à base empresarial compartilhada (schema ref)."""
from datetime import date
from typing import Literal

from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, field_validator

from .. import cnpj as cnpjlib
from .privacy import email_corporativo, razao_social_publica, telefone_comercial
from . import llm

SITUACOES = {"01": "Nula", "02": "Ativa", "03": "Suspensa", "04": "Inapta", "08": "Baixada"}
PORTES = {"00": "Não informado", "01": "Microempresa (ME)", "03": "Empresa de Pequeno Porte (EPP)", "05": "Demais"}
MAX_COUNT = 10000

# Faixas de faturamento do Radar Financeiro (R$/ano)
FAIXAS_FATURAMENTO = [
    ("ate-360k", "Até R$ 360 mil", 0, 360_000),
    ("360k-1m", "R$ 360 mil a R$ 1 milhão", 360_000, 1_000_000),
    ("1m-4.8m", "R$ 1 milhão a R$ 4,8 milhões", 1_000_000, 4_800_000),
    ("4.8m-10m", "R$ 4,8 milhões a R$ 10 milhões", 4_800_000, 10_000_000),
    ("10m-30m", "R$ 10 milhões a R$ 30 milhões", 10_000_000, 30_000_000),
    ("30m-50m", "R$ 30 milhões a R$ 50 milhões", 30_000_000, 50_000_000),
    ("50m-100m", "R$ 50 milhões a R$ 100 milhões", 50_000_000, 100_000_000),
    ("100m-300m", "R$ 100 milhões a R$ 300 milhões", 100_000_000, 300_000_000),
    ("300m-500m", "R$ 300 milhões a R$ 500 milhões", 300_000_000, 500_000_000),
    ("500m-1b", "R$ 500 milhões a R$ 1 bilhão", 500_000_000, 1_000_000_000),
    ("1b+", "Acima de R$ 1 bilhão", 1_000_000_000, None),
]


class GeoOrigin(BaseModel):
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    codigo_ibge: int | None = None          # centro do município
    cnpj: str | None = None                 # localização de uma empresa


class SearchFilters(BaseModel):
    # Cadastrais
    cnpj: str | None = None
    cnpjs: list[str] = Field(default_factory=list, max_length=1000)   # busca múltipla / em lote
    cnpj_basico: str | None = None
    q: str | None = Field(default=None, max_length=120)               # razão social / nome fantasia
    situacoes: list[str] = Field(default_factory=lambda: ["02"])
    naturezas: list[str] = Field(default_factory=list)
    abertura_de: date | None = None
    abertura_ate: date | None = None
    anos_mercado_min: int | None = Field(default=None, ge=0)
    anos_mercado_max: int | None = Field(default=None, ge=0)
    matriz: bool | None = None
    portes: list[str] = Field(default_factory=list)
    capital_min: float | None = None
    capital_max: float | None = None
    cnaes: list[str] = Field(default_factory=list, max_length=200)    # código ou prefixo (2 a 7 dígitos)
    segmentos: list[str] = Field(default_factory=list, max_length=50)
    incluir_cnaes_secundarios: bool = False
    simples: bool | None = None
    mei: bool | None = None
    # Geográficos
    ufs: list[str] = Field(default_factory=list)
    municipios: list[int] = Field(default_factory=list)              # código IBGE
    bairro: str | None = None
    cep_prefixo: str | None = Field(default=None, pattern=r"^\d{1,8}$")
    origem: GeoOrigin | None = None
    raio_km: float | None = Field(default=None, gt=0, le=4000)
    distancia_min_km: float | None = Field(default=None, ge=0)
    # Econômicos
    faturamento_min: float | None = Field(default=None, ge=0)
    faturamento_max: float | None = Field(default=None, ge=0)
    faturamento_somente_confirmado: bool = False
    incluir_faturamento_nao_identificado: bool = False
    # Enriquecimento disponível na base cadastral
    possui_telefone: bool | None = None
    possui_email_corporativo: bool | None = None
    # Paginação e ordenação
    ordenar: Literal["relevancia", "razao_social", "capital_desc", "abertura_asc", "abertura_desc", "distancia"] = "relevancia"
    pagina: int = Field(default=1, ge=1, le=1000)
    por_pagina: int = Field(default=25, ge=1, le=200)
    incluir_demo: bool = False

    @field_validator("cnaes")
    @classmethod
    def _cnaes(cls, v):
        out = []
        for c in v:
            d = "".join(ch for ch in c if ch.isdigit())
            if not 2 <= len(d) <= 7:
                raise ValueError(f"CNAE inválido: {c}")
            out.append(d)
        return out


SELECT_COLS = """
  e.cnpj, e.cnpj_basico, e.matriz, e.nome_fantasia, emp.razao_social, e.situacao_cadastral, e.data_inicio,
  e.cnae_principal, cn.descricao AS cnae_descricao, e.uf, m.nome AS municipio, e.codigo_ibge, e.bairro, e.cep,
  emp.porte, emp.capital_social, emp.opcao_simples, emp.opcao_mei, emp.natureza_juridica,
  e.ddd1, e.telefone1, e.email,
  f.classificacao AS faturamento_classificacao, f.faturamento_min, f.faturamento_max, f.faturamento_valor,
  f.metodo AS faturamento_metodo, f.fonte_slug AS faturamento_fonte, f.confianca AS faturamento_confianca,
  e.geo_precisao, ST_Y(e.geo::geometry) AS lat, ST_X(e.geo::geometry) AS lon, e.dataset
"""

FROM = """
FROM ref.estabelecimentos e
JOIN ref.empresas emp ON emp.cnpj_basico = e.cnpj_basico
LEFT JOIN ref.cnaes cn ON cn.codigo = e.cnae_principal
LEFT JOIN ref.municipios m ON m.codigo_ibge = e.codigo_ibge
LEFT JOIN ref.v_faturamento f ON f.cnpj_basico = e.cnpj_basico
"""


class QueryError(ValueError):
    pass


def resolve_origin(conn, o: GeoOrigin) -> tuple[float, float, str]:
    """Retorna (lat, lon, descrição) do ponto de origem."""
    if o.lat is not None and o.lon is not None:
        return o.lat, o.lon, "coordenadas informadas"
    if o.codigo_ibge:
        r = conn.execute("SELECT nome, uf, ST_Y(centroide::geometry) lat, ST_X(centroide::geometry) lon"
                         " FROM ref.municipios WHERE codigo_ibge=%s", (o.codigo_ibge,)).fetchone()
        if not r:
            raise QueryError("Município de origem não encontrado.")
        return r["lat"], r["lon"], f"centro de {r['nome']}/{r['uf']} (aproximado)"
    if o.cnpj:
        c = cnpjlib.normalize(o.cnpj)
        r = conn.execute("SELECT ST_Y(geo::geometry) lat, ST_X(geo::geometry) lon, geo_precisao"
                         " FROM ref.estabelecimentos WHERE cnpj=%s AND geo IS NOT NULL", (c,)).fetchone()
        if not r:
            raise QueryError("O CNPJ de origem não está georreferenciado na base.")
        return r["lat"], r["lon"], f"CNPJ {cnpjlib.format_cnpj(c)} (precisão: {r['geo_precisao']})"
    raise QueryError("Informe a origem: coordenadas, município ou CNPJ.")


def build_where(conn, f: SearchFilters) -> tuple[list[str], list, dict]:
    w: list[str] = []
    p: list = []
    meta: dict = {"avisos": []}

    if not f.incluir_demo:
        w.append("e.dataset = 'receita_federal'")

    if f.cnpj:
        c = cnpjlib.normalize(f.cnpj)
        if len(c) == 14:
            w.append("e.cnpj = %s"); p.append(c)
        else:
            w.append("e.cnpj LIKE %s"); p.append(c + "%")
    if f.cnpjs:
        w.append("e.cnpj = ANY(%s)"); p.append([cnpjlib.normalize(x) for x in f.cnpjs])
    if f.cnpj_basico:
        w.append("e.cnpj_basico = %s"); p.append(cnpjlib.normalize(f.cnpj_basico)[:8])
    if f.q:
        termo = f"%{f.q.strip().lower()}%"
        w.append("(ref.f_unaccent(lower(emp.razao_social)) LIKE ref.f_unaccent(%s)"
                 " OR ref.f_unaccent(lower(coalesce(e.nome_fantasia,''))) LIKE ref.f_unaccent(%s))")
        p += [termo, termo]
    if f.situacoes:
        w.append("e.situacao_cadastral = ANY(%s)"); p.append(f.situacoes)
    if f.naturezas:
        w.append("emp.natureza_juridica = ANY(%s)"); p.append(f.naturezas)
    if f.abertura_de:
        w.append("e.data_inicio >= %s"); p.append(f.abertura_de)
    if f.abertura_ate:
        w.append("e.data_inicio <= %s"); p.append(f.abertura_ate)
    if f.anos_mercado_min is not None:
        w.append("e.data_inicio <= (current_date - make_interval(years => %s))"); p.append(f.anos_mercado_min)
    if f.anos_mercado_max is not None:
        w.append("e.data_inicio >= (current_date - make_interval(years => %s))"); p.append(f.anos_mercado_max)
    if f.matriz is not None:
        w.append("e.matriz = %s"); p.append(f.matriz)
    if f.portes:
        w.append("emp.porte = ANY(%s)"); p.append(f.portes)
    if f.capital_min is not None:
        w.append("emp.capital_social >= %s"); p.append(f.capital_min)
    if f.capital_max is not None:
        w.append("emp.capital_social <= %s"); p.append(f.capital_max)
    if f.simples is not None:
        w.append("coalesce(emp.opcao_simples,false) = %s"); p.append(f.simples)
    if f.mei is not None:
        w.append("coalesce(emp.opcao_mei,false) = %s"); p.append(f.mei)

    # CNAEs e segmentos (prefixos oficiais CNAE 2.3)
    prefixos = list(f.cnaes)
    termos: list[str] = []
    if f.segmentos:
        rows = conn.execute("SELECT s.slug, s.termos, array_remove(array_agg(sc.prefixo), NULL) AS prefixos"
                            " FROM ref.segmentos s LEFT JOIN ref.segmento_cnaes sc ON sc.segmento_slug=s.slug"
                            " WHERE s.slug = ANY(%s) GROUP BY s.slug, s.termos", (f.segmentos,)).fetchall()
        if len(rows) != len(set(f.segmentos)):
            raise QueryError("Segmento desconhecido.")
        for r in rows:
            prefixos += r["prefixos"]
            if not r["prefixos"]:
                termos += r["termos"]
                meta["avisos"].append(f"O segmento '{r['slug']}' não possui CNAE específico: resultados por termos, validar manualmente.")
    if prefixos or termos:
        conds = []
        if prefixos:
            likes = [x + "%" for x in sorted(set(prefixos))]
            if f.incluir_cnaes_secundarios:
                conds.append("EXISTS (SELECT 1 FROM ref.estabelecimento_cnaes ec WHERE ec.cnpj = e.cnpj AND ec.cnae LIKE ANY(%s))")
            else:
                conds.append("e.cnae_principal LIKE ANY(%s)")
            p.append(likes)
        for t in termos:
            conds.append("(ref.f_unaccent(lower(emp.razao_social)) LIKE %s OR ref.f_unaccent(lower(coalesce(e.nome_fantasia,''))) LIKE %s)")
            p += [f"%{t}%", f"%{t}%"]
        w.append("(" + " OR ".join(conds) + ")")

    if f.ufs:
        w.append("e.uf = ANY(%s)"); p.append([u.upper() for u in f.ufs])
    if f.municipios:
        w.append("e.codigo_ibge = ANY(%s)"); p.append(f.municipios)
    if f.bairro:
        w.append("ref.f_unaccent(lower(e.bairro)) LIKE ref.f_unaccent(%s)"); p.append(f"%{f.bairro.lower()}%")
    if f.cep_prefixo:
        w.append("e.cep LIKE %s"); p.append(f.cep_prefixo + "%")

    # Faturamento: compara a FAIXA (confirmada ou estimada) com o intervalo pedido
    if f.faturamento_min is not None or f.faturamento_max is not None:
        lo = f.faturamento_min or 0
        hi = f.faturamento_max
        cond = "(f.faturamento_max IS NULL OR f.faturamento_max >= %s)"
        params = [lo]
        if hi is not None:
            cond += " AND f.faturamento_min <= %s"; params.append(hi)
        cond = f"(f.classificacao <> 'nao_identificado' AND {cond})"
        if f.faturamento_somente_confirmado:
            cond = f"(f.classificacao = 'confirmado' AND {cond})"
        if f.incluir_faturamento_nao_identificado:
            cond = f"({cond} OR f.classificacao = 'nao_identificado')"
        w.append(cond); p += params
        meta["avisos"].append("Faturamento: a base pública da Receita Federal não informa faturamento. Valores 'estimados' são "
                              "faixas derivadas do porte cadastral (confiança baixa); 'confirmados' exigem fonte licenciada.")

    if f.possui_telefone is not None:
        w.append("((e.telefone1 IS NOT NULL AND NOT coalesce(emp.opcao_mei,false)) = %s)"); p.append(f.possui_telefone)
    if f.possui_email_corporativo is not None:
        w.append("((e.email IS NOT NULL AND split_part(lower(e.email),'@',2) <> ALL(%s) AND NOT coalesce(emp.opcao_mei,false)) = %s)")
        from .privacy import WEBMAIL
        p += [list(WEBMAIL), f.possui_email_corporativo]

    # Geo
    geo = None
    if f.origem is not None or f.raio_km is not None:
        if f.origem is None or f.raio_km is None:
            raise QueryError("Para busca por raio informe a origem e o raio em km.")
        lat, lon, desc = resolve_origin(conn, f.origem)
        geo = {"lat": lat, "lon": lon, "descricao": desc, "raio_km": f.raio_km}
        w.append("e.geo IS NOT NULL AND ST_DWithin(e.geo, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography, %s)")
        p += [lon, lat, f.raio_km * 1000]
        if f.distancia_min_km:
            w.append("ST_Distance(e.geo, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography) >= %s")
            p += [lon, lat, f.distancia_min_km * 1000]
        meta["avisos"].append("Distâncias em linha reta. Empresas sem geocodificação por endereço usam o centro do "
                              "município (precisão 'municipio').")
    meta["geo"] = geo
    return w, p, meta


def present(row: dict) -> dict:
    """Aplica regras de privacidade e rótulos de confiabilidade a uma linha de resultado."""
    mei = row.get("opcao_mei")
    out = {
        "cnpj": row["cnpj"], "cnpj_formatado": cnpjlib.format_cnpj(row["cnpj"]),
        "cnpj_basico": row["cnpj_basico"], "matriz": row["matriz"],
        "razao_social": razao_social_publica(row["razao_social"]),
        "nome_fantasia": row.get("nome_fantasia"),
        "situacao": SITUACOES.get(row.get("situacao_cadastral"), row.get("situacao_cadastral")),
        "data_inicio": row.get("data_inicio"),
        "anos_mercado": (date.today() - row["data_inicio"]).days // 365 if row.get("data_inicio") else None,
        "cnae_principal": row.get("cnae_principal"), "cnae_descricao": row.get("cnae_descricao"),
        "uf": row.get("uf"), "municipio": row.get("municipio"), "codigo_ibge": row.get("codigo_ibge"),
        "bairro": row.get("bairro"), "cep": row.get("cep"),
        "porte": PORTES.get(row.get("porte"), "Não informado"),
        "capital_social": float(row["capital_social"]) if row.get("capital_social") is not None else None,
        "simples": row.get("opcao_simples"), "mei": mei,
        "telefone": telefone_comercial(row.get("ddd1"), row.get("telefone1"), mei),
        "email": email_corporativo(row.get("email"), mei),
        "faturamento": {
            "classificacao": row.get("faturamento_classificacao") or "nao_identificado",
            "min": float(row["faturamento_min"]) if row.get("faturamento_min") is not None else None,
            "max": float(row["faturamento_max"]) if row.get("faturamento_max") is not None else None,
            "valor": float(row["faturamento_valor"]) if row.get("faturamento_valor") is not None else None,
            "metodo": row.get("faturamento_metodo"), "fonte": row.get("faturamento_fonte"),
            "confianca": float(row["faturamento_confianca"]) if row.get("faturamento_confianca") is not None else None,
        },
        "funcionarios": {"classificacao": "nao_identificado", "observacao": "Requer fonte licenciada (pendente)."},
        "geo": {"lat": row.get("lat"), "lon": row.get("lon"), "precisao": row.get("geo_precisao")},
        "demonstrativo": row.get("dataset") == "demo",
        "fonte": "demo" if row.get("dataset") == "demo" else "receita_federal",
    }
    if "distancia_km" in row and row["distancia_km"] is not None:
        out["distancia_km"] = round(float(row["distancia_km"]), 1)
    return out


def search(conn, f: SearchFilters) -> dict:
    where, params, meta = build_where(conn, f)
    wsql = (" WHERE " + " AND ".join(where)) if where else ""
    geo = meta["geo"]
    dist_sql = ", NULL::float AS distancia_km"
    dist_params: list = []
    if geo:
        dist_sql = ", ST_Distance(e.geo, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography)/1000.0 AS distancia_km"
        dist_params = [geo["lon"], geo["lat"]]
    order = {
        "relevancia": "distancia_km ASC NULLS LAST, e.matriz DESC, emp.capital_social DESC NULLS LAST" if geo else "e.matriz DESC, emp.capital_social DESC NULLS LAST, e.cnpj",
        "razao_social": "emp.razao_social, e.cnpj",
        "capital_desc": "emp.capital_social DESC NULLS LAST, e.cnpj",
        "abertura_asc": "e.data_inicio ASC NULLS LAST, e.cnpj",
        "abertura_desc": "e.data_inicio DESC NULLS LAST, e.cnpj",
        "distancia": "distancia_km ASC NULLS LAST, e.cnpj",
    }[f.ordenar]
    off = (f.pagina - 1) * f.por_pagina
    sql = f"SELECT {SELECT_COLS}{dist_sql} {FROM}{wsql} ORDER BY {order} LIMIT %s OFFSET %s"
    rows = conn.execute(sql, dist_params + params + [f.por_pagina, off]).fetchall()
    total = conn.execute(f"SELECT count(*) AS n FROM (SELECT 1 {FROM}{wsql} LIMIT {MAX_COUNT + 1}) t", params).fetchone()["n"]
    return {
        "total": min(total, MAX_COUNT), "total_limitado": total > MAX_COUNT,
        "pagina": f.pagina, "por_pagina": f.por_pagina,
        "resultados": [present(r) for r in rows],
        "avisos": meta["avisos"], "origem": geo,
        "fontes": [{"slug": "receita_federal", "status": "disponivel"}],
    }


def geo_aggregate(conn, f: SearchFilters, max_points: int = 3000) -> dict:
    """Pontos para o mapa (marcadores/mapa de calor) e concentração por município (polos)."""
    where, params, meta = build_where(conn, f)
    wsql = (" WHERE " + " AND ".join(where)) if where else ""
    wpts = " WHERE " + " AND ".join(where + ["e.geo IS NOT NULL"])
    pts = conn.execute(f"""SELECT e.cnpj, coalesce(e.nome_fantasia, emp.razao_social) AS nome, e.cnae_principal,
                                  ST_Y(e.geo::geometry) lat, ST_X(e.geo::geometry) lon, e.geo_precisao, e.dataset
                           {FROM}{wpts} LIMIT %s""", params + [max_points]).fetchall()
    polos = conn.execute(f"""SELECT m.nome AS municipio, e.uf, e.codigo_ibge, count(*) AS empresas,
                                    ST_Y(m.centroide::geometry) lat, ST_X(m.centroide::geometry) lon
                             {FROM}{wsql} GROUP BY m.nome, e.uf, e.codigo_ibge, m.centroide
                             ORDER BY count(*) DESC LIMIT 30""", params).fetchall()
    for pt in pts:
        pt["demonstrativo"] = pt.pop("dataset") == "demo"
        pt["nome"] = razao_social_publica(pt["nome"])
    return {"pontos": pts, "pontos_limitados": len(pts) >= max_points, "polos": polos,
            "origem": meta["geo"], "avisos": meta["avisos"]}


def detail(conn, cnpj14: str) -> dict | None:
    row = conn.execute(f"SELECT {SELECT_COLS}, e.tipo_logradouro, e.logradouro, e.numero, e.complemento,"
                       f" e.data_situacao, e.motivo_situacao, e.ddd2, e.telefone2, e.atualizado_em,"
                       f" nj.descricao AS natureza_descricao, e.dataset_version_id"
                       f" {FROM} LEFT JOIN ref.naturezas_juridicas nj ON nj.codigo = emp.natureza_juridica"
                       f" WHERE e.cnpj = %s", (cnpj14,)).fetchone()
    if not row:
        return None
    base = present(row)
    mei = row.get("opcao_mei")
    base["endereco"] = {
        "logradouro": " ".join(x for x in [row.get("tipo_logradouro"), row.get("logradouro")] if x),
        "numero": row.get("numero"), "complemento": row.get("complemento"), "bairro": row.get("bairro"),
        "cep": row.get("cep"), "municipio": row.get("municipio"), "uf": row.get("uf"),
    }
    base["telefone2"] = telefone_comercial(row.get("ddd2"), row.get("telefone2"), mei)
    base["natureza_juridica"] = {"codigo": row.get("natureza_juridica"), "descricao": row.get("natureza_descricao")}
    base["data_situacao"] = row.get("data_situacao")
    base["atualizado_em"] = row.get("atualizado_em")
    base["cnaes"] = conn.execute(
        """SELECT ec.cnae AS codigo, c.descricao, ec.principal FROM ref.estabelecimento_cnaes ec
           LEFT JOIN ref.cnaes c ON c.codigo = ec.cnae WHERE ec.cnpj=%s ORDER BY ec.principal DESC, ec.cnae""",
        (cnpj14,)).fetchall()
    base["segmentos"] = [r["nome"] for r in conn.execute(
        """SELECT DISTINCT s.nome, s.ordem FROM ref.segmento_cnaes sc JOIN ref.segmentos s ON s.slug=sc.segmento_slug
           WHERE EXISTS (SELECT 1 FROM ref.estabelecimento_cnaes ec WHERE ec.cnpj=%s AND ec.cnae LIKE sc.prefixo||'%%')
              OR %s LIKE sc.prefixo||'%%' ORDER BY s.ordem""", (cnpj14, row.get("cnae_principal") or "")).fetchall()]
    base["socios"] = conn.execute(
        """SELECT s.nome, s.tipo, s.cnpj_socio_pj, q.descricao AS qualificacao, s.data_entrada, s.faixa_etaria
           FROM ref.socios s LEFT JOIN ref.qualificacoes q ON q.codigo=s.qualificacao
           WHERE s.cnpj_basico=%s ORDER BY s.data_entrada NULLS LAST, s.nome""", (row["cnpj_basico"],)).fetchall()
    for s in base["socios"]:
        s["tipo"] = {"1": "Pessoa jurídica", "2": "Pessoa física", "3": "Estrangeiro"}.get(s["tipo"], s["tipo"])
        s["fonte"] = "receita_federal"
    base["estabelecimentos_grupo"] = conn.execute(
        """SELECT e.cnpj, e.matriz, e.nome_fantasia, e.situacao_cadastral, m.nome AS municipio, e.uf
           FROM ref.estabelecimentos e LEFT JOIN ref.municipios m ON m.codigo_ibge=e.codigo_ibge
           WHERE e.cnpj_basico=%s ORDER BY e.matriz DESC, e.cnpj LIMIT 200""", (row["cnpj_basico"],)).fetchall()
    for e in base["estabelecimentos_grupo"]:
        e["situacao"] = SITUACOES.get(e.pop("situacao_cadastral"), None)
    base["participacoes_pj"] = conn.execute(
        """SELECT DISTINCT s.cnpj_basico, emp.razao_social FROM ref.socios s JOIN ref.empresas emp USING (cnpj_basico)
           WHERE s.cnpj_socio_pj LIKE %s LIMIT 50""", (row["cnpj_basico"] + "%",)).fetchall()
    base["evidencias"] = conn.execute(
        """SELECT campo, fonte_slug, url_origem, tipo_informacao, confianca, coletado_em FROM ref.evidencias
           WHERE entidade='estabelecimento' AND entidade_id=%s ORDER BY coletado_em DESC LIMIT 20""", (cnpj14,)).fetchall()
    base["modulos"] = module_status()
    return base


def module_status() -> list[dict]:
    """Status honesto de cada aba da Ficha 360°."""
    disp = "disponivel"
    return [
        {"aba": "Visão geral", "status": disp}, {"aba": "Dados da Receita Federal", "status": disp},
        {"aba": "Informações financeiras", "status": "parcial", "nota": "Faixa estimada pelo porte; valores confirmados exigem fonte licenciada."},
        {"aba": "Localização", "status": disp}, {"aba": "Sócios e administradores", "status": disp},
        {"aba": "Matriz e filiais", "status": disp},
        {"aba": "Grupo econômico", "status": "parcial", "nota": "Mesma raiz de CNPJ e participações de PJ; relações de controle exigem verificação (Fase 3)."},
        {"aba": "Produtos e serviços", "status": "parcial", "nota": "Derivado das atividades CNAE; portfólio real requer enriquecimento (Fase 2)."},
        {"aba": "Diretoria e executivos", "status": "pendente", "fase": 2},
        {"aba": "Compradores", "status": "pendente", "fase": 2},
        {"aba": "Comercial / Marketing / RH / Operações / Tecnologia", "status": "pendente", "fase": 2},
        {"aba": "Redes sociais", "status": "pendente", "fase": 2},
        {"aba": "Concorrentes", "status": "pendente", "fase": 3},
        {"aba": "Notícias e movimentações", "status": "pendente", "fase": 4},
        {"aba": "Oportunidades e histórico de relacionamento", "status": "pendente", "fase": 4},
        ({"aba": "Resumo executivo por IA", "status": disp, "nota": "Agente AIIX (1 crédito por empresa a cada 30 dias)."}
         if llm.disponivel() else
         {"aba": "Resumo executivo por IA", "status": "pendente", "fase": 2, "nota": "Requer provedor de IA configurado."}),
    ]


def save_from_provider(conn, data: dict, fonte: str, url: str) -> None:
    """Grava no cache da base compartilhada os dados obtidos de uma fonte online, com evidência."""
    emp, est = data["empresa"], data["estabelecimento"]
    if emp.get("natureza_juridica"):
        conn.execute("INSERT INTO ref.naturezas_juridicas (codigo, descricao) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                     (emp["natureza_juridica"], emp.get("natureza_desc") or emp["natureza_juridica"]))
    conn.execute("""INSERT INTO ref.empresas (cnpj_basico, razao_social, natureza_juridica, capital_social, porte,
                        opcao_simples, opcao_mei, atualizado_em)
                    VALUES (%(cnpj_basico)s,%(razao_social)s,%(natureza_juridica)s,%(capital_social)s,%(porte)s,
                            %(opcao_simples)s,%(opcao_mei)s, now())
                    ON CONFLICT (cnpj_basico) DO UPDATE SET razao_social=EXCLUDED.razao_social,
                      natureza_juridica=EXCLUDED.natureza_juridica, capital_social=EXCLUDED.capital_social,
                      porte=EXCLUDED.porte, opcao_simples=EXCLUDED.opcao_simples, opcao_mei=EXCLUDED.opcao_mei,
                      atualizado_em=now()""", emp)
    if est.get("codigo_ibge") and not conn.execute("SELECT 1 FROM ref.municipios WHERE codigo_ibge=%s",
                                                   (est["codigo_ibge"],)).fetchone():
        est["codigo_ibge"] = None
    conn.execute("""INSERT INTO ref.estabelecimentos (cnpj, cnpj_basico, cnpj_ordem, cnpj_dv, matriz, nome_fantasia,
                        situacao_cadastral, data_situacao, data_inicio, cnae_principal, tipo_logradouro, logradouro, numero,
                        complemento, bairro, cep, uf, municipio_siafi, codigo_ibge, ddd1, telefone1, ddd2, telefone2, email,
                        geo, geo_precisao, geo_fonte, atualizado_em)
                    VALUES (%(cnpj)s,%(cnpj_basico)s,%(cnpj_ordem)s,%(cnpj_dv)s,%(matriz)s,%(nome_fantasia)s,
                        %(situacao_cadastral)s,%(data_situacao)s,%(data_inicio)s,%(cnae_principal)s,%(tipo_logradouro)s,
                        %(logradouro)s,%(numero)s,%(complemento)s,%(bairro)s,%(cep)s,%(uf)s,%(municipio_siafi)s,%(codigo_ibge)s,
                        %(ddd1)s,%(telefone1)s,%(ddd2)s,%(telefone2)s,%(email)s,
                        (SELECT centroide FROM ref.municipios WHERE codigo_ibge=%(codigo_ibge)s),
                        CASE WHEN %(codigo_ibge)s::int IS NULL THEN NULL ELSE 'municipio' END,
                        CASE WHEN %(codigo_ibge)s::int IS NULL THEN NULL ELSE 'ibge_municipios' END, now())
                    ON CONFLICT (cnpj) DO UPDATE SET nome_fantasia=EXCLUDED.nome_fantasia,
                        situacao_cadastral=EXCLUDED.situacao_cadastral, data_situacao=EXCLUDED.data_situacao,
                        cnae_principal=EXCLUDED.cnae_principal, logradouro=EXCLUDED.logradouro, numero=EXCLUDED.numero,
                        complemento=EXCLUDED.complemento, bairro=EXCLUDED.bairro, cep=EXCLUDED.cep, uf=EXCLUDED.uf,
                        codigo_ibge=EXCLUDED.codigo_ibge, ddd1=EXCLUDED.ddd1, telefone1=EXCLUDED.telefone1,
                        ddd2=EXCLUDED.ddd2, telefone2=EXCLUDED.telefone2, email=EXCLUDED.email,
                        geo=coalesce(CASE WHEN ref.estabelecimentos.geo_precisao IN ('endereco','cep') THEN ref.estabelecimentos.geo END, EXCLUDED.geo),
                        geo_precisao=coalesce(CASE WHEN ref.estabelecimentos.geo_precisao IN ('endereco','cep') THEN ref.estabelecimentos.geo_precisao END, EXCLUDED.geo_precisao),
                        atualizado_em=now()""", est)
    conn.execute("DELETE FROM ref.estabelecimento_cnaes WHERE cnpj=%s", (est["cnpj"],))
    for codigo, desc, principal in data["cnaes"]:
        conn.execute("INSERT INTO ref.cnaes (codigo, descricao) VALUES (%s,%s) ON CONFLICT DO NOTHING", (codigo, desc or codigo))
        conn.execute("INSERT INTO ref.estabelecimento_cnaes (cnpj, cnae, principal) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                     (est["cnpj"], codigo, principal))
    if data["socios"]:
        conn.execute("DELETE FROM ref.socios WHERE cnpj_basico=%s", (emp["cnpj_basico"],))
        for s in data["socios"]:
            if s.get("qualificacao"):
                conn.execute("INSERT INTO ref.qualificacoes (codigo, descricao) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                             (s["qualificacao"], s.get("qualificacao_desc") or s["qualificacao"]))
            conn.execute("""INSERT INTO ref.socios (cnpj_basico, tipo, nome, cnpj_socio_pj, qualificacao, data_entrada, faixa_etaria)
                            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                         (emp["cnpj_basico"], s["tipo"], s["nome"], s["cnpj_socio_pj"], s["qualificacao"],
                          s["data_entrada"], s["faixa_etaria"]))
    conn.execute("""INSERT INTO ref.evidencias (entidade, entidade_id, campo, valor, fonte_slug, url_origem, tipo_informacao,
                        confianca, verificado_em) VALUES ('estabelecimento', %s, 'cadastro', %s, %s, %s, 'fonte_identificada', 0.95, now())""",
                 (est["cnpj"], Jsonb({"razao_social": emp["razao_social"]}), fonte, url))
