"""Dashboard: indicadores reais da organização e da base. Indicadores de módulos futuros vêm como 'pendente'."""
from fastapi import APIRouter, Depends

from ..db import tx
from ..security import Principal, current_principal
from ..services.credits import balance

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def dashboard(p: Principal = Depends(current_principal)):
    with tx(p.org_id, p.user_id) as c:
        org = c.execute("""SELECT
              (SELECT count(*) FROM app.searches) AS pesquisas,
              (SELECT count(*) FROM app.searches WHERE criado_em > now() - interval '30 days') AS pesquisas_30d,
              (SELECT count(DISTINCT cnpj) FROM app.list_items) AS empresas_prospectadas,
              (SELECT count(*) FROM app.lists) AS listas""").fetchone()
        industrias = c.execute("""SELECT count(DISTINCT li.cnpj) AS n FROM app.list_items li
                                  JOIN ref.estabelecimentos e ON e.cnpj=li.cnpj
                                  WHERE substr(e.cnae_principal,1,2) BETWEEN '05' AND '33'""").fetchone()["n"]
        por_periodo = c.execute("""SELECT to_char(date_trunc('day', criado_em),'YYYY-MM-DD') AS dia, count(*) AS pesquisas
                                   FROM app.searches WHERE criado_em > now() - interval '30 days'
                                   GROUP BY 1 ORDER BY 1""").fetchall()
        carteira_uf = c.execute("""SELECT e.uf, count(DISTINCT li.cnpj) AS empresas FROM app.list_items li
                                   JOIN ref.estabelecimentos e ON e.cnpj=li.cnpj GROUP BY e.uf ORDER BY 2 DESC""").fetchall()
        carteira_cidades = c.execute("""SELECT m.nome AS municipio, e.uf, count(DISTINCT li.cnpj) AS empresas
                                        FROM app.list_items li JOIN ref.estabelecimentos e ON e.cnpj=li.cnpj
                                        LEFT JOIN ref.municipios m ON m.codigo_ibge=e.codigo_ibge
                                        GROUP BY 1,2 ORDER BY 3 DESC LIMIT 10""").fetchall()
        carteira_segmento = c.execute("""SELECT coalesce(s.nome,'Outros') AS segmento, count(DISTINCT li.cnpj) AS empresas
                                         FROM app.list_items li JOIN ref.estabelecimentos e ON e.cnpj=li.cnpj
                                         LEFT JOIN LATERAL (SELECT s.nome FROM ref.segmento_cnaes sc JOIN ref.segmentos s ON s.slug=sc.segmento_slug
                                                            WHERE e.cnae_principal LIKE sc.prefixo||'%%' ORDER BY length(sc.prefixo) DESC LIMIT 1) s ON true
                                         GROUP BY 1 ORDER BY 2 DESC LIMIT 12""").fetchall()
        carteira_porte = c.execute("""SELECT coalesce(emp.porte,'00') AS porte, count(DISTINCT li.cnpj) AS empresas
                                      FROM app.list_items li JOIN ref.estabelecimentos e ON e.cnpj=li.cnpj
                                      JOIN ref.empresas emp ON emp.cnpj_basico=e.cnpj_basico GROUP BY 1 ORDER BY 1""").fetchall()
        carteira_fat = c.execute("""SELECT f.classificacao, f.faturamento_min, f.faturamento_max, count(DISTINCT li.cnpj) AS empresas
                                    FROM app.list_items li JOIN ref.estabelecimentos e ON e.cnpj=li.cnpj
                                    JOIN ref.v_faturamento f ON f.cnpj_basico=e.cnpj_basico GROUP BY 1,2,3 ORDER BY 2 NULLS FIRST""").fetchall()
        recentes = c.execute("""SELECT modulo, filtros, total, criado_em FROM app.searches ORDER BY criado_em DESC LIMIT 8""").fetchall()
        base = c.execute("""SELECT referencia, finalizado_em, linhas_gravadas FROM ref.dataset_versions
                            WHERE fonte='receita_federal_cnpj' AND status='success' ORDER BY finalizado_em DESC LIMIT 1""").fetchone()
        saldo = balance(c, p.org_id)
    pend = {"valor": None, "status": "pendente"}
    return {
        "indicadores": {
            "pesquisas_realizadas": org["pesquisas"], "pesquisas_30d": org["pesquisas_30d"],
            "empresas_prospectadas": org["empresas_prospectadas"], "industrias_identificadas": industrias,
            "listas": org["listas"], "creditos_disponiveis": saldo,
            "executivos_identificados": {**pend, "fase": 2}, "compradores_identificados": {**pend, "fase": 2},
            "concorrentes_mapeados": {**pend, "fase": 3}, "leads_crm": {**pend, "fase": 4},
            "oportunidades": {**pend, "fase": 4}, "taxa_conversao": {**pend, "fase": 4},
            "alertas": {**pend, "fase": 4},
        },
        "graficos": {"pesquisas_por_dia": por_periodo, "carteira_por_uf": carteira_uf,
                     "principais_cidades": carteira_cidades, "carteira_por_segmento": carteira_segmento,
                     "carteira_por_porte": carteira_porte, "carteira_por_faturamento": carteira_fat},
        "pesquisas_recentes": recentes,
        "base_cadastral": base,
    }
