"""Dados de referência para filtros, status de integrações, planos públicos e canal LGPD."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr, Field

from ..config import settings
from ..db import tx
from ..security import Principal, audit, current_principal, rate_limit

router = APIRouter(tags=["referencia"])


@router.get("/ref/segmentos")
def segmentos(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        return c.execute("""SELECT s.slug, s.nome, s.observacao,
                                   coalesce(json_agg(json_build_object('prefixo', sc.prefixo, 'nivel', sc.nivel))
                                            FILTER (WHERE sc.prefixo IS NOT NULL), '[]') AS cnaes
                            FROM ref.segmentos s LEFT JOIN ref.segmento_cnaes sc ON sc.segmento_slug=s.slug
                            GROUP BY s.slug ORDER BY s.ordem""").fetchall()


@router.get("/ref/cnaes")
def cnaes(q: str = Query(min_length=2, max_length=80), p: Principal = Depends(current_principal)):
    digits = "".join(ch for ch in q if ch.isdigit())
    with tx(p.org_id, p.user_id) as c:
        if digits and len(digits) >= 2:
            return c.execute("SELECT codigo, descricao FROM ref.cnaes WHERE codigo LIKE %s ORDER BY codigo LIMIT 30",
                             (digits + "%",)).fetchall()
        return c.execute("""SELECT codigo, descricao FROM ref.cnaes
                            WHERE ref.f_unaccent(lower(descricao)) LIKE ref.f_unaccent(%s) ORDER BY codigo LIMIT 30""",
                         (f"%{q.lower()}%",)).fetchall()


@router.get("/ref/municipios")
def municipios(q: str = Query(min_length=2, max_length=80), uf: str | None = None,
               p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        return c.execute("""SELECT codigo_ibge, nome, uf, ST_Y(centroide::geometry) lat, ST_X(centroide::geometry) lon
                            FROM ref.municipios WHERE ref.f_unaccent(lower(nome)) LIKE ref.f_unaccent(%s)
                              AND (%s::text IS NULL OR uf=%s)
                            ORDER BY (ref.f_unaccent(lower(nome)) = ref.f_unaccent(%s)) DESC, capital DESC, nome LIMIT 20""",
                         (f"%{q.lower()}%", uf, uf, q.lower())).fetchall()


@router.get("/ref/naturezas")
def naturezas(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        return c.execute("SELECT codigo, descricao FROM ref.naturezas_juridicas ORDER BY descricao").fetchall()


def integrations_status() -> list[dict]:
    s = settings
    return [
        {"provedor": "receita_federal", "nome": "Dados Abertos do CNPJ (Receita Federal)", "tipo": "ETL",
         "status": "configuravel", "recursos": ["Radar de Empresas", "Radar Geográfico", "Ficha 360°", "Sócios", "Matriz e filiais"],
         "nota": "Carregado pela rotina ETL (backend/app/etl/receita.py). Ver status da última carga no painel GDS."},
        {"provedor": "brasilapi", "nome": "BrasilAPI (consulta pontual de CNPJ)", "tipo": "API pública",
         "status": "ativo" if s.brasilapi_enabled else "desativado", "recursos": ["Consulta de CNPJ fora da base local"]},
        {"provedor": "geocoder", "nome": "Geocodificação por endereço/CEP", "tipo": "API autorizada",
         "status": "ativo" if s.geocoder_provider and s.geocoder_api_key else "pendente",
         "recursos": ["Geolocalização precisa (hoje: centro do município)", "Distância rodoviária"]},
        {"provedor": "llm", "nome": "Provedor de IA (LLM)", "tipo": "API",
         "status": "ativo" if s.llm_provider and s.llm_api_key else "pendente",
         "recursos": ["Agente AIIX", "Resumo executivo", "Campanhas (Fase 2/4)"]},
        {"provedor": "smtp", "nome": "E-mail transacional (SMTP)", "tipo": "SMTP",
         "status": "ativo" if s.smtp_host else "pendente", "recursos": ["Recuperação de senha", "Alertas por e-mail"]},
        {"provedor": "asaas", "nome": "Asaas (pagamentos recorrentes)", "tipo": "API",
         "status": "ativo" if s.asaas_api_key else "pendente", "recursos": ["Assinaturas, Pix, cartão (Fase 5)"]},
        {"provedor": "redis", "nome": "Redis (filas, cache, rate limit distribuído)", "tipo": "Infra",
         "status": "ativo" if s.redis_url else "pendente", "recursos": ["Workers, jobs agendados"]},
        {"provedor": "linkedin", "nome": "LinkedIn (acesso autorizado)", "tipo": "Parceria/API", "status": "pendente",
         "recursos": ["Radar de Pessoas", "Radar de Compradores"],
         "nota": "Exige contrato/API oficial. Sem scraping. Até lá: botões de pesquisa direcionada."},
        {"provedor": "google_places", "nome": "Google Places API", "tipo": "API", "status": "pendente",
         "recursos": ["Radar Social (site, telefone, avaliações)"]},
        {"provedor": "dados_licenciados", "nome": "Provedor licenciado de faturamento/funcionários", "tipo": "Contrato",
         "status": "pendente", "recursos": ["Radar Financeiro com valores confirmados"]},
    ]


@router.get("/integrations")
def integrations(p: Principal = Depends(current_principal)):
    return integrations_status()


@router.get("/public/plans")
def public_plans():
    with tx() as c:
        return c.execute("""SELECT slug, nome, preco_mensal, max_usuarios, creditos_mensais, modulos
                            FROM app.plans WHERE ativo ORDER BY ordem""").fetchall()


class TitularIn(BaseModel):
    nome: str = Field(min_length=2, max_length=160)
    email: EmailStr
    tipo: str = Field(pattern="^(acesso|correcao|exclusao|oposicao|portabilidade|informacao)$")
    descricao: str = Field(min_length=5, max_length=3000)


@router.post("/public/titulares", dependencies=[Depends(rate_limit("titular", 5, 3600))])
def titular_request(body: TitularIn):
    """Canal de atendimento ao titular de dados (LGPD art. 18)."""
    with tx(platform_admin=True) as c:
        r = c.execute("INSERT INTO app.data_subject_requests (nome, email, tipo, descricao) VALUES (%s,%s,%s,%s) RETURNING id",
                      (body.nome, body.email.lower(), body.tipo, body.descricao)).fetchone()
        audit(c, "lgpd.solicitacao_titular", detalhes={"tipo": body.tipo, "id": str(r["id"])})
    return {"protocolo": str(r["id"]), "mensagem": "Solicitação registrada. Responderemos em até 15 dias."}


class CorrectionIn(BaseModel):
    entidade_id: str
    campo: str | None = None
    descricao: str = Field(min_length=5, max_length=2000)


@router.post("/corrections")
def correction(body: CorrectionIn, p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        c.execute("INSERT INTO app.correction_requests (org_id, user_id, entidade, entidade_id, campo, descricao)"
                  " VALUES (%s,%s,'estabelecimento',%s,%s,%s)", (p.org_id, p.user_id, body.entidade_id, body.campo, body.descricao))
    return {"ok": True}


class ContactIn(BaseModel):
    nome: str = Field(min_length=2, max_length=160)
    email: EmailStr
    empresa: str | None = Field(default=None, max_length=160)
    telefone: str | None = Field(default=None, max_length=30)
    interesse: str = Field(pattern="^(demonstracao|contato|enterprise)$")
    mensagem: str | None = Field(default=None, max_length=2000)
    consentimento: bool


@router.post("/public/contact", dependencies=[Depends(rate_limit("contact", 5, 3600))])
def contact(body: ContactIn):
    """Contato comercial / agendamento de demonstração (landing page)."""
    from fastapi import HTTPException
    if not body.consentimento:
        raise HTTPException(422, "É necessário autorizar o contato.")
    with tx(platform_admin=True) as c:
        c.execute("""INSERT INTO app.sales_contacts (nome, email, empresa, telefone, interesse, mensagem, consentimento)
                     VALUES (%s,%s,%s,%s,%s,%s,true)""",
                  (body.nome, body.email.lower(), body.empresa, body.telefone, body.interesse, body.mensagem))
    return {"ok": True, "mensagem": "Recebemos seu contato. A equipe Grupo GDS responderá em breve."}
