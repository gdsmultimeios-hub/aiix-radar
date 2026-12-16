"""Agente AIIX: pedidos em linguagem natural → filtros estruturados, e resumo executivo de empresas.

- Com provedor de IA configurado (Fase 2), o pedido é interpretado pela IA e conferido pelo backend.
- Sem IA (ou se a IA falhar), usa o interpretador DETERMINÍSTICO por regras da Fase 1.
Em ambos os casos a resposta mostra o que foi entendido e o que não pode ser atendido.
"""
import re
import unicodedata

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from .. import cnpj as cnpjlib
from ..db import tx
from ..security import Principal, current_principal
from ..services import credits, llm
from ..services.companies import detail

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


def _resolver_cidade(c, nome: str, uf: str | None = None):
    """Converte o nome de uma cidade (ou apelido regional) no município do IBGE."""
    n = norm(nome)
    cod = ALIASES_LOCAIS.get(n)
    if cod is not None:
        return c.execute("SELECT codigo_ibge, nome, uf FROM ref.municipios WHERE codigo_ibge=%s", (cod,)).fetchone(), True
    r = c.execute("""SELECT codigo_ibge, nome, uf FROM ref.municipios WHERE ref.f_unaccent(lower(nome)) = %s
                     AND (%s::text IS NULL OR uf = %s) ORDER BY capital DESC LIMIT 1""", (n, uf, uf)).fetchone()
    return r, False


def _fmt_reais(v: float) -> str:
    return "R$ " + f"{v:,.0f}".replace(",", ".")


def interpretar_com_ia(raw: str, p: Principal) -> dict:
    with tx(p.org_id, p.user_id) as c:
        segs = c.execute("SELECT slug, nome FROM ref.segmentos ORDER BY ordem").fetchall()
    intencao = llm.interpretar(raw, segs)          # pode lançar llm.IAIndisponivel
    validos = {s["slug"]: s["nome"] for s in segs}
    filtros: dict = {"situacoes": ["02"]}
    entendi: list[str] = []
    pendente: list[str] = [x.strip() for x in intencao.nao_atendido if x and x.strip()][:8]

    segmentos = [s for s in dict.fromkeys(intencao.segmentos) if s in validos]
    if segmentos:
        filtros["segmentos"] = segmentos
        entendi.append("Segmentos: " + ", ".join(validos[s] for s in segmentos))

    if intencao.cidade_origem and intencao.raio_km:
        raio = max(1.0, min(float(intencao.raio_km), 1000.0))
        uf = (intencao.uf_cidade_origem or "").upper() or None
        with tx(p.org_id, p.user_id) as c:
            r, apelido = _resolver_cidade(c, intencao.cidade_origem, uf if uf in UFS else None)
        if r:
            filtros["origem"] = {"codigo_ibge": r["codigo_ibge"]}
            filtros["raio_km"] = raio
            filtros["ordenar"] = "distancia"
            entendi.append(f"Raio de {raio:g} km a partir do centro de {r['nome']}/{r['uf']}"
                           + (f" (\"{intencao.cidade_origem}\" interpretado como {r['nome']})" if apelido else ""))
        else:
            pendente.append(f"Não identifiquei o local de origem \"{intencao.cidade_origem}\". Escolha a origem no Radar Geográfico.")

    if "origem" not in filtros:
        ufs = [u.upper() for u in dict.fromkeys(intencao.ufs) if u and u.upper() in UFS]
        if ufs:
            filtros["ufs"] = ufs
            entendi.append("Estados: " + ", ".join(ufs))

    fmin = intencao.faturamento_min if intencao.faturamento_min and intencao.faturamento_min > 0 else None
    fmax = intencao.faturamento_max if intencao.faturamento_max and intencao.faturamento_max > 0 else None
    if fmin and fmax and fmin > fmax:
        fmin, fmax = fmax, fmin
    if fmin:
        filtros["faturamento_min"] = fmin
    if fmax:
        filtros["faturamento_max"] = fmax
    if fmin or fmax:
        entendi.append("Faturamento: " + (f"{_fmt_reais(fmin or 0)} a {_fmt_reais(fmax)}" if fmax else f"acima de {_fmt_reais(fmin)}"))
        entendi.append("Faturamento é comparado por faixa (confirmada ou estimada pelo porte).")

    if intencao.quantidade and intencao.quantidade > 0:
        filtros["por_pagina"] = min(int(intencao.quantidade), 200)
        entendi.append(f"Quantidade desejada: {intencao.quantidade} (máximo de 200 por página)")
    if intencao.somente_matrizes:
        filtros["matriz"] = True
        entendi.append("Somente matrizes")
    if not entendi:
        pendente.append("Não identifiquei filtros no texto. Tente mencionar segmento, cidade e raio, estado ou faturamento.")
    return {"modo": "ia", "filtros": filtros, "entendi": entendi, "nao_atendido": pendente,
            "aviso": "Interpretado pelo Agente AIIX (IA). Confira os filtros antes de executar."}


@router.post("/interpret")
def interpret(body: InterpretIn, p: Principal = Depends(current_principal)):
    if llm.disponivel():
        try:
            return interpretar_com_ia(body.texto, p)
        except llm.IAIndisponivel as e:
            r = interpretar_regras(body.texto, p)
            r["aviso"] = f"A IA não respondeu ({e}). Usei o interpretador por regras."
            return r
    return interpretar_regras(body.texto, p)


@router.get("/status")
def status(p: Principal = Depends(current_principal)):
    return {"ia_disponivel": llm.disponivel()}


@router.post("/resumo/{cnpj}")
def resumo(cnpj: str, novo: bool = False, p: Principal = Depends(current_principal)):
    """Resumo executivo da empresa por IA. Cobra 'analise_ia' uma vez a cada 30 dias por CNPJ e guarda o resultado."""
    if not llm.disponivel():
        raise HTTPException(503, "O Agente AIIX com IA ainda não está ativado. Configure o provedor de IA (LLM_PROVIDER e LLM_API_KEY).")
    c14 = cnpjlib.normalize(cnpj)
    if not cnpjlib.is_valid(c14):
        raise HTTPException(422, "CNPJ inválido (dígitos verificadores não conferem).")
    with tx(p.org_id, p.user_id) as c:
        if not novo:
            r = c.execute("""SELECT conteudo, modelo, criado_em FROM app.resumos_ia WHERE cnpj=%s
                             AND criado_em > now() - interval '30 days' ORDER BY criado_em DESC LIMIT 1""", (c14,)).fetchone()
            if r:
                return {**r["conteudo"], "modelo": r["modelo"], "gerado_em": r["criado_em"], "do_cache": True, "creditos_cobrados": 0}
        d = detail(c, c14)
        if d is None:
            raise HTTPException(404, "CNPJ não está na base local. Abra a ficha da empresa primeiro para consultá-lo.")
        if d.get("demonstrativo"):
            raise HTTPException(400, "Resumo por IA não está disponível para empresas demonstrativas (fictícias).")
        if credits.balance(c, p.org_id) < credits.price(c, "analise_ia") and not credits.already_charged(c, p.org_id, "analise_ia", c14):
            raise HTTPException(402, "Créditos insuficientes para o resumo por IA.")
    try:
        res = llm.resumir_empresa(d)
    except llm.IAIndisponivel as e:
        raise HTTPException(503, f"Não foi possível gerar o resumo agora: {e} Tente novamente em alguns minutos.")
    conteudo = res.model_dump()
    with tx(p.org_id, p.user_id) as c:
        cobrado = credits.charge(c, p.org_id, p.user_id, "analise_ia", referencia=c14)
        r = c.execute("""INSERT INTO app.resumos_ia (org_id, user_id, cnpj, conteudo, modelo) VALUES (%s,%s,%s,%s,%s)
                         RETURNING criado_em""", (p.org_id, p.user_id, c14, Jsonb(conteudo),
                                                 llm.settings.llm_model)).fetchone()
    return {**conteudo, "modelo": llm.settings.llm_model, "gerado_em": r["criado_em"], "do_cache": False, "creditos_cobrados": cobrado}


def interpretar_regras(raw: str, p: Principal) -> dict:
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
                r, _ = _resolver_cidade(c, nome)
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
            "aviso": "Interpretação por regras. Para pedidos livres, ative o Agente AIIX com IA (provedor de IA nas configurações do servidor)."}
