import psycopg


def q(url, sql, *a):
    with psycopg.connect(url) as c:
        return c.execute(sql, a).fetchall()


def test_carga_receita_layout_oficial(database):
    v = q(database, "SELECT status, linhas_lidas, erros, referencia FROM ref.dataset_versions WHERE fonte='receita_federal_cnpj'")[0]
    assert v[0] == "success" and v[3] == "2026-11-teste"
    assert v[2] == 1  # a linha com layout inválido foi rejeitada e contabilizada
    assert q(database, "SELECT count(*) FROM ref.estabelecimentos WHERE dataset='receita_federal'")[0][0] == 5


def test_georreferenciamento_aproximado_por_municipio(database):
    r = q(database, "SELECT codigo_ibge, geo_precisao, geo IS NOT NULL FROM ref.estabelecimentos WHERE cnpj='11222333000181'")[0]
    assert r == (3505708, "municipio", True)  # SIAFI 6213 -> Barueri


def test_cnaes_secundarios_e_simples(database):
    cn = q(database, "SELECT cnae, principal FROM ref.estabelecimento_cnaes WHERE cnpj='11222333000181' ORDER BY cnae")
    assert cn == [("2451200", False), ("2539001", True)]
    assert q(database, "SELECT opcao_mei, opcao_simples FROM ref.empresas WHERE cnpj_basico='33444555'")[0] == (True, True)


def test_cpf_de_socio_nao_e_armazenado(database):
    rows = q(database, "SELECT nome, tipo, cnpj_socio_pj FROM ref.socios WHERE cnpj_basico='11222333' ORDER BY tipo")
    assert ("TESTE HOLDING PARTICIPACOES LTDA", "1", "99888777000166") in rows
    pf = [r for r in rows if r[1] == "2"][0]
    assert pf[2] is None
    cols = [r[0] for r in q(database, "SELECT column_name FROM information_schema.columns WHERE table_schema='ref' AND table_name='socios'")]
    assert not any("cpf" in c for c in cols)


def test_reprocessamento_e_idempotente(database, tmp_path):
    from app.etl import receita
    from tests.conftest import build_rf_fixture
    build_rf_fixture(tmp_path)
    receita.main(["--fonte", str(tmp_path), "--referencia", "2026-11-teste-b", "--database-url", database])
    assert q(database, "SELECT count(*) FROM ref.estabelecimentos WHERE dataset='receita_federal'")[0][0] == 5
    assert q(database, "SELECT count(*) FROM ref.socios WHERE cnpj_basico='11222333'")[0][0] == 2
