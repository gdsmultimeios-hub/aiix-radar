"""Gera dados DEMONSTRATIVOS (FICTÍCIOS) para desenvolvimento e testes.

- dataset='demo' em todas as linhas; a API só os exibe com ALLOW_DEMO_DATA=true e incluir_demo=true.
- CNPJs alfanuméricos com raiz iniciada por 'DM' (válidos no algoritmo, claramente não reais).
- Razões sociais com o prefixo 'DEMO'. A fonte 'demo' tem pode_exportar=false.
NUNCA executar em produção.
"""
import os
from pathlib import Path
import random
import sys

import psycopg

from ..cnpj import compute_dv

CIDADES = [3505708, 3550308, 3509502, 3548708, 3552205, 3518800, 3106200, 4106902, 4314902, 3304557]  # Barueri, SP, Campinas...
CNAES = ["2539001", "2451200", "2063100", "2733300", "2722801", "2222600", "2949299", "2815101", "1091102", "2121101"]
NOMES = ["Metalúrgica", "Fundição", "Cosméticos", "Materiais Elétricos", "Componentes", "Embalagens Plásticas",
         "Autopeças", "Transmissões", "Alimentos", "Farmacêutica"]


def main(n: int = 300, url: str | None = None):
    if os.getenv("AIIX_ENV") == "production":
        sys.exit("Proibido carregar dados demonstrativos em produção.")
    url = url or os.getenv("ETL_DATABASE_URL") or os.getenv("DATABASE_URL")
    rnd = random.Random(42)
    with psycopg.connect(url) as c:
        if c.execute("SELECT count(*) FROM ref.municipios").fetchone()[0] == 0:
            # Banco recém-criado (ex.: Docker): carrega a tabela oficial de municípios antes dos dados demonstrativos.
            from .receita import load_ibge
            print("Carregando tabela de municípios IBGE/SIAFI…")
            load_ibge(c, Path(__file__).resolve().parents[3] / "db" / "seed")
        c.execute("DELETE FROM ref.estabelecimento_cnaes WHERE cnpj IN (SELECT cnpj FROM ref.estabelecimentos WHERE dataset='demo')")
        c.execute("DELETE FROM ref.estabelecimentos WHERE dataset='demo'")
        c.execute("DELETE FROM ref.socios WHERE dataset='demo'")
        c.execute("DELETE FROM ref.empresas WHERE dataset='demo'")
        for cn in CNAES:
            c.execute("INSERT INTO ref.cnaes (codigo, descricao) VALUES (%s,%s) ON CONFLICT DO NOTHING", (cn, f"[DEMO] Atividade {cn}"))
        for i in range(n):
            base8 = f"DM{i:06d}"
            k = i % len(CNAES)
            porte = rnd.choice(["01", "03", "05", "05"])
            c.execute("""INSERT INTO ref.empresas (cnpj_basico, razao_social, porte, capital_social, opcao_simples, opcao_mei, dataset)
                         VALUES (%s,%s,%s,%s,%s,false,'demo')""",
                      (base8, f"DEMO {NOMES[k]} Exemplo {i:03d} Ltda", porte, rnd.choice([50000, 200000, 1000000, 5000000, 20000000]),
                       porte != "05"))
            filiais = 1 + (i % 7 == 0)
            for f in range(filiais):
                base12 = f"{base8}{f + 1:04d}"
                cnpj = base12 + compute_dv(base12)
                ibge = rnd.choice(CIDADES)
                c.execute("""INSERT INTO ref.estabelecimentos (cnpj, cnpj_basico, cnpj_ordem, cnpj_dv, matriz, nome_fantasia,
                                 situacao_cadastral, data_inicio, cnae_principal, logradouro, numero, bairro, cep, uf, codigo_ibge,
                                 ddd1, telefone1, email, geo, geo_precisao, geo_fonte, dataset)
                             SELECT %s,%s,%s,%s,%s,%s,%s, current_date - (%s || ' days')::interval, %s, 'Rua Fictícia', '100',
                                    'Bairro Demo', '00000000', m.uf, m.codigo_ibge, '11', '00000000', %s,
                                    m.centroide, 'municipio', 'ibge_municipios', 'demo'
                             FROM ref.municipios m WHERE m.codigo_ibge=%s""",
                          (cnpj, base8, f"{f + 1:04d}", cnpj[12:], f == 0, f"DEMO {NOMES[k]} {i:03d}",
                           "02" if i % 10 else "08", rnd.randint(200, 12000), CNAES[k],
                           f"contato@demo-{i:03d}.example", ibge))
                c.execute("INSERT INTO ref.estabelecimento_cnaes (cnpj, cnae, principal) VALUES (%s,%s,true)", (cnpj, CNAES[k]))
                c.execute("INSERT INTO ref.estabelecimento_cnaes (cnpj, cnae, principal) VALUES (%s,%s,false) ON CONFLICT DO NOTHING",
                          (cnpj, CNAES[(k + 1) % len(CNAES)]))
            c.execute("INSERT INTO ref.socios (cnpj_basico, tipo, nome, qualificacao, dataset) VALUES (%s,'2',%s,'49','demo')",
                      (base8, f"SÓCIO DEMONSTRATIVO {i:03d}"))
    print(f"{n} empresas DEMONSTRATIVAS carregadas (dataset='demo').")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
