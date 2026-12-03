"""Adaptador BrasilAPI (consulta pontual de CNPJ em fonte pública online)."""
from datetime import date

import httpx

from ..config import settings


class ProviderUnavailable(Exception):
    pass


def fetch_cnpj(cnpj14: str) -> dict | None:
    if not settings.brasilapi_enabled:
        raise ProviderUnavailable("BrasilAPI desativada na configuração")
    try:
        r = httpx.get(f"{settings.brasilapi_base}/cnpj/v1/{cnpj14}", timeout=15,
                      headers={"User-Agent": "AIIX-RADAR/1.0"})
    except httpx.HTTPError as e:
        raise ProviderUnavailable(f"Falha de comunicação com a BrasilAPI: {e.__class__.__name__}")
    if r.status_code == 404:
        return None
    if r.status_code >= 400:
        raise ProviderUnavailable(f"BrasilAPI respondeu HTTP {r.status_code}")
    return r.json()


def _d(v):
    if not v:
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _digits(v):
    return "".join(ch for ch in str(v or "") if ch.isdigit()) or None


def to_rows(j: dict) -> dict:
    """Converte o JSON da BrasilAPI para o formato das tabelas ref.*"""
    cnpj = _digits(j.get("cnpj")).zfill(14)
    porte_map = {1: "01", 3: "03", 5: "05", 0: "00"}
    ddd1 = tel1 = ddd2 = tel2 = None
    t1, t2 = _digits(j.get("ddd_telefone_1")), _digits(j.get("ddd_telefone_2"))
    if t1:
        ddd1, tel1 = t1[:2], t1[2:]
    if t2:
        ddd2, tel2 = t2[:2], t2[2:]
    natureza = str(j.get("codigo_natureza_juridica") or "") or None
    natureza_desc = j.get("natureza_juridica")
    if natureza_desc and " - " in str(natureza_desc):
        natureza_desc = str(natureza_desc).split(" - ", 1)[1]
    cnaes = []
    if j.get("cnae_fiscal"):
        cnaes.append((str(j["cnae_fiscal"]).zfill(7), j.get("cnae_fiscal_descricao") or "", True))
    for s in j.get("cnaes_secundarios") or []:
        if s.get("codigo"):
            cnaes.append((str(s["codigo"]).zfill(7), s.get("descricao") or "", False))
    socios = []
    for q in j.get("qsa") or []:
        tipo = str(q.get("identificador_de_socio") or "")
        doc = _digits(q.get("cnpj_cpf_do_socio"))
        socios.append({
            "tipo": tipo or "2",
            "nome": q.get("nome_socio") or "",
            "cnpj_socio_pj": doc if tipo == "1" and doc and len(doc) == 14 else None,  # nunca guardar CPF
            "qualificacao": str(q.get("codigo_qualificacao_socio") or "") or None,
            "qualificacao_desc": q.get("qualificacao_socio"),
            "data_entrada": _d(q.get("data_entrada_sociedade")),
            "faixa_etaria": str(q.get("codigo_faixa_etaria") or "") or None,
        })
    return {
        "empresa": {
            "cnpj_basico": cnpj[:8], "razao_social": j.get("razao_social") or "",
            "natureza_juridica": natureza, "natureza_desc": natureza_desc,
            "capital_social": j.get("capital_social"),
            "porte": porte_map.get(j.get("codigo_porte"), None),
            "opcao_simples": j.get("opcao_pelo_simples"), "opcao_mei": j.get("opcao_pelo_mei"),
        },
        "estabelecimento": {
            "cnpj": cnpj, "cnpj_basico": cnpj[:8], "cnpj_ordem": cnpj[8:12], "cnpj_dv": cnpj[12:],
            "matriz": j.get("identificador_matriz_filial") == 1,
            "nome_fantasia": j.get("nome_fantasia") or None,
            "situacao_cadastral": str(j.get("situacao_cadastral") or "").zfill(2) or None,
            "data_situacao": _d(j.get("data_situacao_cadastral")),
            "data_inicio": _d(j.get("data_inicio_atividade")),
            "cnae_principal": cnaes[0][0] if cnaes and cnaes[0][2] else None,
            "tipo_logradouro": j.get("descricao_tipo_de_logradouro"),
            "logradouro": j.get("logradouro"), "numero": j.get("numero"), "complemento": j.get("complemento"),
            "bairro": j.get("bairro"), "cep": _digits(j.get("cep")), "uf": j.get("uf"),
            "municipio_siafi": str(j.get("codigo_municipio") or "") or None,
            "codigo_ibge": j.get("codigo_municipio_ibge"),
            "ddd1": ddd1, "telefone1": tel1, "ddd2": ddd2, "telefone2": tel2,
            "email": j.get("email"),
        },
        "cnaes": cnaes,
        "socios": socios,
    }
