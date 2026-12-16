"""Interpretação de comandos em linguagem natural → filtros estruturados.

Fase 1: interpretador DETERMINÍSTICO por regras (sem LLM), transparente sobre o que entendeu e o que não
consegue atender. Na Fase 2, o Agente AIIX (LLM com chamadas de ferramentas) substitui/complementa este módulo.
"""
import re
import unicodedata

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..db import tx
from ..security import Principal, current_principal

router = APIRouter(prefix="/agent", tags=["agent"])

ALIASES_LOCAIS = {"alphaville": 3505708, "abc paulista": 3547809, "grande abc": 3547809}  # Alphaville → Barueri; ABC → Santo André
SINONIMOS = {
    "metalurg": "metalurgia", "siderurg": "siderurgia", "usinag": "usinagem", "fundic": "fundicao", "caldeirar": "caldeiraria",
    "automotiv": "automotiva", "montadora": "automotiva", "autopec": "autopecas", "materiais eletricos": "materiais-eletricos",
    "material eletrico": "materiais-eletricos", "eletroeletron": "eletroeletronicos", "eletronic": "eletroeletronicos",
    "maquinas e equipamentos": "maquinas-equipamentos", "maquinas industriais": "maquinas-equipamentos",
    "automacao": "automacao-industrial", "plastic": "plasticos", "borracha": "borrachas", "embalage": "embalagens",
    "cosmetic": "cosmeticos", "farmaceut": "farmaceutica", "quimic": "quimica", "petroquim": "petroquimica",
    "aliment": "alimentos", "bebida": "bebidas", "textil": "textil", "texteis": "textil", "vestuario": "vestuario", "confecc": "vestuario",
    "grafic": "grafica", "papel": "papel-celulose", "celulose": "papel-celulose", "construcao civil": "construcao-civil",
    "construtora": "construcao-civil", "materiais de construcao": "materiais-construcao", "ceramic": "ceramica", "vidro": "vidro",
    "vidraria": "vidro", "movel": "moveis", "moveis": "moveis", "moveleir": "moveis", "madeir": "madeira", "agronegoc": "agronegocio",
    "agroindustr": "agroindustria", "equipamentos medicos": "equipamentos-medicos", "hospitalar": "equipamentos-medicos",
    "energia": "energia", "mineracao": "mineracao", "mineradora": "mineracao", "epi": "equipamentos-seguranca",
    "equipamentos de seguranca": "equipamentos-seguranca", "componentes industriais": "componentes-industriais",
    "aeroespac": "aeroespacial", "aeronave": "aeroespacial", "impressao 3d": "impressao-3d", "manufatura aditiva": "impressao-3d",
}
ESTADOS = {"acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA", "ceara": "CE", "distrito federal": "DF",
           "espirito santo": "ES", "goias": "GO", "maranhao": "MA", "mato grosso do sul": "MS", "mato grosso": "MT",
           "minas gerais": "MG", "para": "PA", "paraiba": "PB", "parana": "PR", "pernambuco": "PE", "piaui": "PI",
           "rio de janeiro": "RJ", "rio grande do norte": "RN", "rio grande do sul": "RS", "rondonia": "RO", "roraima": "RR",
           "santa catarina": "SC", "sao paulo": "SP", "sergipe": "SE", "tocantins": "TO"}
UFS = set(ESTADOS.values())
MULT = {"mil": 1e3, "milhao": 1e6, "milhoes": 1e6, "mi": 1e6, "bilhao": 1e9, "bilhoes": 1e9, "bi": 1e9}


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t.lower()).strip()


def money(n: str, unit: str | None) -> float:
    v = float(n.replace(".", "").replace(",", "."))
    return v * MULT.get((unit or "").strip(), 1)


class InterpretIn(BaseModel):
    texto: str = Field(min_length=3, max_length=1000)


@router.post("/interpret")
def interpret(body: InterpretIn, p: Principal = Depends(current_principal)):
    raw = body.texto
    t = norm(raw)
    filtros: dict = {"situacoes": ["02"]}
    entendi: list[str] = []
    pendente: list[str] = []

    segs = []
    for k, slug in SINONIMOS.items():
        if k in t and slug not in segs:
            segs.append(slug)
    if segs:
        filtros["segmentos"] = segs
        entendi.append("Segmentos: " + ", ".join(segs))

    m = re.search(r"(\d{1,4})\s*km", t)
    if m:
        raio = float(m.group(1))
        local = re.search(r"\d{1,4}\s*km\s*(?:de|do|da|a partir de|ao redor de|em torno de)\s+([a-z\s\-']+?)(?=,|\.|;| com | e | no | na | nos | entre | que | para |$)", t)
        nome = local.group(1).strip() if local else None
        if nome:
            cod = ALIASES_LOCAIS.get(nome)
            with tx(p.org_id, p.user_id) as c:
                if cod is None:
                    r = c.execute("""SELECT codigo_ibge, nome, uf FROM ref.municipios WHERE ref.f_unaccent(lower(nome)) = %s
                                     ORDER BY capital DESC LIMIT 1""", (nome,)).fetchone()
                else:
                    r = c.execute("SELECT codigo_ibge, nome, uf FROM ref.municipios WHERE codigo_ibge=%s", (cod,)).fetchone()
            if r:
                filtros["origem"] = {"codigo_ibge": r["codigo_ibge"]}
                filtros["raio_km"] = raio
                filtros["ordenar"] = "distancia"
                entendi.append(f"Raio de {raio:g} km a partir do centro de {r['nome']}/{r['uf']}"
                               + (f" (\"{nome}\" interpretado como {r['nome']})" if cod else ""))
            else:
                pendente.append(f"Não identifiquei o local de origem \"{nome}\". Escolha a origem no Radar Geográfico.")

    if "origem" not in filtros:
        ufs = []
        for nome_uf, sigla in sorted(ESTADOS.items(), key=lambda x: -len(x[0])):
            if re.search(rf"\b(estado d[eoa]|no|na|em)\s+{nome_uf}\b", t) and sigla not in ufs:
                ufs.append(sigla)
        for tok in re.findall(r"\b([A-Z]{2})\b", raw):
            if tok in UFS and tok not in ufs:
                ufs.append(tok)
        if ufs:
            filtros["ufs"] = ufs
            entendi.append("Estados: " + ", ".join(ufs))

    un = r"(milhoes|milhao|bilhoes|bilhao|mil|mi|bi)?\b"
    m = re.search(rf"faturamento[^0-9]*?entre\s*r?\$?\s*([\d.,]+)\s*{un}\s*e\s*r?\$?\s*([\d.,]+)\s*{un}", t)
    if m:
        u2 = m.group(4)
        filtros["faturamento_min"] = money(m.group(1), m.group(2) or u2)
        filtros["faturamento_max"] = money(m.group(3), u2)
    else:
        m = re.search(rf"faturamento[^0-9]*?(acima de|maior que|a partir de|mais de)\s*r?\$?\s*([\d.,]+)\s*{un}", t)
        if m:
            filtros["faturamento_min"] = money(m.group(2), m.group(3))
        m = re.search(rf"faturamento[^0-9]*?(ate|abaixo de|menor que)\s*r?\$?\s*([\d.,]+)\s*{un}", t)
        if m:
            filtros["faturamento_max"] = money(m.group(2), m.group(3))
    if "faturamento_min" in filtros or "faturamento_max" in filtros:
        entendi.append(f"Faturamento: {filtros.get('faturamento_min', 0):,.0f} a "
                       f"{filtros['faturamento_max']:,.0f}".replace(",", ".") if "faturamento_max" in filtros
                       else f"Faturamento acima de {filtros['faturamento_min']:,.0f}".replace(",", "."))
        entendi.append("Faturamento é comparado por faixa (confirmada ou estimada pelo porte).")

    m = re.search(r"\b(\d{1,4})\s+(industrias|empresas|fabricantes|companhias)", t)
    if m:
        filtros["por_pagina"] = min(int(m.group(1)), 200)
        entendi.append(f"Quantidade desejada: {m.group(1)} (máximo de 200 por página)")

    if "matriz" in t or "matrizes" in t:
        filtros["matriz"] = True
        entendi.append("Somente matrizes")
    if re.search(r"funcionarios|colaboradores|empregados", t):
        pendente.append("Filtro por número de funcionários: requer fonte licenciada (pendente). Não foi aplicado.")
    if re.search(r"\b(ceo|diretor|gerente|decisor|executivo|compras|comprador|rh|marketing|socio)", t):
        pendente.append("Identificação de executivos e compradores: Radar de Pessoas e Compradores (Fase 2). Sócios e administradores da Receita Federal aparecem na Ficha 360°.")
    if "concorrent" in t:
        pendente.append("Concorrentes: Radar de Concorrentes (Fase 3).")
    if "semelhant" in t or "parecid" in t:
        pendente.append("Empresas semelhantes: Expansão de Mercado (Fase 3).")
    if not entendi:
        pendente.append("Não identifiquei filtros no texto. Tente mencionar segmento, cidade e raio, estado ou faturamento.")
    return {"modo": "regras", "filtros": filtros, "entendi": entendi, "nao_atendido": pendente,
            "aviso": "Interpretação por regras. O Agente AIIX com IA generativa depende de provedor de LLM configurado (Fase 2)."}
