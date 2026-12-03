"""Fixtures: cria um banco PostgreSQL+PostGIS isolado, aplica as migrations, carrega municípios,
um lote sintético no LAYOUT OFICIAL da Receita Federal (via ETL real) e dados demonstrativos.

Variáveis: TEST_PG_ADMIN_URL (superusuário, padrão postgresql://postgres@/postgres?host=/tmp)."""
import io
import os
import zipfile
from pathlib import Path

import psycopg
import pytest

ADMIN_URL = os.getenv("TEST_PG_ADMIN_URL", "postgresql://postgres@/postgres?host=/tmp")
DB = "aiix_pytest"
ROOT = Path(__file__).resolve().parents[2]


from psycopg.conninfo import make_conninfo

APP_PASSWORD = "aiix-app-test"
APP_URL = make_conninfo(ADMIN_URL, dbname=DB, user="aiix_app", password=APP_PASSWORD)
ETL_URL = make_conninfo(ADMIN_URL, dbname=DB)
os.environ["DATABASE_URL"] = APP_URL
os.environ["AIIX_ENV"] = "test"
os.environ["ALLOW_DEMO_DATA"] = "true"
os.environ.setdefault("BRASILAPI_ENABLED", "true")


def rf_zip(path: Path, name: str, rows: list[list[str]]) -> None:
    buf = io.StringIO()
    for r in rows:
        buf.write(";".join(f'"{c}"' for c in r) + "\n")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, buf.getvalue().encode("latin-1"))


def build_rf_fixture(d: Path) -> None:
    """Arquivos sintéticos no layout oficial (dados fictícios, apenas para testar o ETL)."""
    rf_zip(d / "Cnaes.zip", "F.K03200$Z.D61108.CNAECSV", [
        ["2539001", "Serviços de usinagem, tornearia e solda"], ["2063100", "Fabricação de cosméticos, produtos de perfumaria e de higiene pessoal"],
        ["2733300", "Fabricação de fios, cabos e condutores elétricos isolados"], ["4789099", "Comércio varejista de outros produtos não especificados anteriormente"],
        ["2451200", "Fundição de ferro e aço"]])
    rf_zip(d / "Naturezas.zip", "F.K03200$Z.D61108.NATJUCSV", [["2062", "Sociedade Empresária Limitada"], ["2135", "Empresário (Individual)"]])
    rf_zip(d / "Qualificacoes.zip", "F.K03200$Z.D61108.QUALSCSV", [["49", "Sócio-Administrador"], ["22", "Sócio"]])
    rf_zip(d / "Motivos.zip", "F.K03200$Z.D61108.MOTICSV", [["00", "Sem motivo"]])
    rf_zip(d / "Paises.zip", "F.K03200$Z.D61108.PAISCSV", [["105", "Brasil"]])
    rf_zip(d / "Empresas0.zip", "K3241.K03200Y0.D61108.EMPRECSV", [
        ["11222333", "TESTE USINAGEM DE PRECISAO LTDA", "2062", "49", "1500000,00", "05", ""],
        ["22333444", "TESTE COSMETICOS INDUSTRIA LTDA", "2062", "49", "300000,00", "03", ""],
        ["33444555", "JOAO TESTE DA SILVA 12345678901", "2135", "50", "5000,00", "01", ""],
        ["44555666", "TESTE CABOS ELETRICOS SUL LTDA", "2062", "49", "8000000,00", "05", ""],
        ["55666777", "LINHA COM LAYOUT ERRADO", "2062"],
    ])
    rf_zip(d / "Simples.zip", "F.K03200$W.SIMPLES.CSV.D61108", [
        ["22333444", "S", "20200101", "00000000", "N", "00000000", "00000000"],
        ["33444555", "S", "20190101", "00000000", "S", "20190101", "00000000"],
    ])

    def est(basico, ordem, dv, matriz, fantasia, sit, inicio, cnae, sec, uf, mun_siafi, tel, email):
        return [basico, ordem, dv, "1" if matriz else "2", fantasia, sit, "20200101", "00", "", "", inicio, cnae, sec,
                "RUA", "TESTE", "100", "", "CENTRO", "06454000", uf, mun_siafi, "11", tel, "", "", "", "", email, "", ""]
    # SIAFI: Barueri=6213, São Paulo=7107, Campinas=6291, Porto Alegre=8801
    rf_zip(d / "Estabelecimentos0.zip", "K3241.K03200Y0.D61108.ESTABELE", [
        est("11222333", "0001", "81", True, "USITESTE", "02", "20050310", "2539001", "2451200", "SP", "6213", "40041234", "comercial@usiteste.com.br"),
        est("11222333", "0002", "62", False, "USITESTE FILIAL", "02", "20150310", "2539001", "", "SP", "6291", "40045678", "fulano@gmail.com"),
        est("22333444", "0001", "81", True, "BELEZA TESTE", "02", "20180601", "2063100", "", "SP", "7107", "33334444", "vendas@belezateste.ind.br"),
        est("33444555", "0001", "81", True, "", "02", "20190101", "4789099", "2063100", "SP", "7107", "999999999", "joao@hotmail.com"),
        est("44555666", "0001", "81", True, "CABOSUL", "02", "19990101", "2733300", "", "RS", "8801", "32223333", "contato@cabosul.com.br"),
    ])
    rf_zip(d / "Socios0.zip", "K3241.K03200Y0.D61108.SOCIOCSV", [
        ["11222333", "2", "MARIA TESTE SOCIA", "***123456**", "49", "20050310", "", "***000000**", "", "00", "5"],
        ["11222333", "1", "TESTE HOLDING PARTICIPACOES LTDA", "99888777000166", "22", "20100101", "", "***000000**", "", "00", "0"],
    ])


@pytest.fixture(scope="session")
def database(tmp_path_factory):
    with psycopg.connect(ADMIN_URL, autocommit=True) as c:
        c.execute(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)")
        c.execute(f"CREATE DATABASE {DB}")
    with psycopg.connect(ETL_URL, autocommit=True) as c:
        for f in sorted((ROOT / "db" / "migrations").glob("*.sql")):
            c.execute(f.read_text())
        c.execute(f"ALTER ROLE aiix_app PASSWORD '{APP_PASSWORD}'")
    from app.etl import demo_seed, receita
    d = tmp_path_factory.mktemp("rf")
    build_rf_fixture(d)
    receita.main(["--fonte", str(d), "--referencia", "2026-11-teste", "--database-url", ETL_URL])
    demo_seed.main(40, ETL_URL)
    yield ETL_URL
    from app.db import close_pool
    close_pool()


@pytest.fixture(scope="session")
def client(database):
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_limits():
    from app.security import reset_rate_limits
    reset_rate_limits()


_n = [0]


def new_account(client, empresa="Org Teste"):
    _n[0] += 1
    email = f"user{_n[0]}_{os.getpid()}@exemplo-teste.com.br"
    r = client.post("/api/auth/register", json={"nome": "Usuário Teste", "email": email, "senha": "SenhaForte123",
                                                 "empresa": empresa, "aceite_termos": True})
    assert r.status_code == 200, r.text
    return {"email": email, "headers": {"Authorization": f"Bearer {r.json()['access_token']}"}}


@pytest.fixture
def account(client):
    return new_account(client)
