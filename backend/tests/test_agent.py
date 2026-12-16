def test_interpreta_comando_do_escopo(client, account):
    texto = ("Encontre 100 indústrias metalúrgicas em um raio de 150 km de Alphaville, com faturamento anual entre "
             "R$ 10 milhões e R$ 100 milhões. Identifique os CEOs, diretores comerciais e compradores. "
             "Apresente também os cinco principais concorrentes de cada empresa.")
    r = client.post("/api/agent/interpret", headers=account["headers"], json={"texto": texto}).json()
    f = r["filtros"]
    assert f["segmentos"] == ["metalurgia"]
    assert f["origem"] == {"codigo_ibge": 3505708} and f["raio_km"] == 150
    assert f["faturamento_min"] == 10_000_000 and f["faturamento_max"] == 100_000_000
    assert f["por_pagina"] == 100
    assert any("Fase 2" in x for x in r["nao_atendido"]) and any("Fase 3" in x for x in r["nao_atendido"])
    # os filtros gerados são aceitos pela busca
    assert client.post("/api/companies/search", headers=account["headers"], json=f).status_code == 200


def test_estado_e_cidade(client, account):
    r = client.post("/api/agent/interpret", headers=account["headers"],
                    json={"texto": "Encontre compradores de matéria-prima em indústrias de cosméticos no estado de São Paulo"}).json()
    assert r["filtros"]["segmentos"] == ["cosmeticos"] and r["filtros"]["ufs"] == ["SP"]
    r = client.post("/api/agent/interpret", headers=account["headers"],
                    json={"texto": "Identifique indústrias fabricantes de materiais elétricos em um raio de 200 km de Campinas"}).json()
    assert r["filtros"]["segmentos"] == ["materiais-eletricos"] and r["filtros"]["origem"] == {"codigo_ibge": 3509502}


# ---------------- Agente AIIX com IA (Fase 2) — a IA é simulada; nenhum teste chama a API real ----------------
import pytest

from app.services import llm


@pytest.fixture
def ia(monkeypatch):
    monkeypatch.setattr(llm, "disponivel", lambda: True)
    return monkeypatch


def test_sem_ia_usa_regras(client, account):
    r = client.post("/api/agent/interpret", headers=account["headers"], json={"texto": "metalúrgicas em SP"}).json()
    assert r["modo"] == "regras"
    assert client.get("/api/agent/status", headers=account["headers"]).json() == {"ia_disponivel": False}
    assert client.post("/api/agent/resumo/11222333000181", headers=account["headers"]).status_code == 503


def test_ia_interpreta_e_backend_confere(client, account, ia):
    recebido = {}

    def fake(texto, segmentos):
        recebido["texto"], recebido["slugs"] = texto, {s["slug"] for s in segmentos}
        return llm.IntencaoBusca(segmentos=["metalurgia", "slug-inventado"], cidade_origem="Alphaville", uf_cidade_origem="SP",
                                 raio_km=5000, ufs=["SP"], faturamento_min=100_000_000, faturamento_max=10_000_000,
                                 quantidade=500, somente_matrizes=True, nao_atendido=["Nomes de diretores (Fase 2)"])
    ia.setattr(llm, "interpretar", fake)
    r = client.post("/api/agent/interpret", headers=account["headers"],
                    json={"texto": "metalúrgicas perto de Alphaville"}).json()
    assert r["modo"] == "ia" and "metalurgia" in recebido["slugs"]
    f = r["filtros"]
    assert f["segmentos"] == ["metalurgia"]                       # slug inexistente descartado
    assert f["origem"] == {"codigo_ibge": 3505708}                # apelido Alphaville → Barueri
    assert f["raio_km"] == 1000                                   # limite máximo
    assert "ufs" not in f                                         # raio tem prioridade sobre estados
    assert f["faturamento_min"] == 10_000_000 and f["faturamento_max"] == 100_000_000  # faixa invertida corrigida
    assert f["por_pagina"] == 200 and f["matriz"] is True
    assert r["nao_atendido"] == ["Nomes de diretores (Fase 2)"]
    assert client.post("/api/companies/search", headers=account["headers"], json=f).status_code == 200


def test_falha_da_ia_volta_para_regras(client, account, ia):
    def falha(*a):
        raise llm.IAIndisponivel("Sem conexão com o provedor de IA.")
    ia.setattr(llm, "interpretar", falha)
    r = client.post("/api/agent/interpret", headers=account["headers"],
                    json={"texto": "indústrias de cosméticos no estado de São Paulo"}).json()
    assert r["modo"] == "regras" and r["filtros"]["ufs"] == ["SP"] and "Sem conexão" in r["aviso"]


def test_resumo_executivo_cobra_uma_vez_e_guarda(client, account, ia):
    chamadas = []

    def fake(detalhe):
        chamadas.append(detalhe["razao_social"])
        return llm.ResumoExecutivo(resumo="Indústria de usinagem.", pontos_comerciais=["a"], perguntas_para_abordagem=["b"],
                                   lacunas=["Faturamento real"])
    ia.setattr(llm, "resumir_empresa", fake)
    h = account["headers"]
    saldo = lambda: client.get("/api/auth/me", headers=h).json()["creditos"]
    antes = saldo()
    r = client.post("/api/agent/resumo/11.222.333.0001-81", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["resumo"] == "Indústria de usinagem." and r.json()["creditos_cobrados"] == 1
    assert saldo() == antes - 1
    r2 = client.post("/api/agent/resumo/11222333000181", headers=h).json()
    assert r2["do_cache"] is True and r2["creditos_cobrados"] == 0 and len(chamadas) == 1
    r3 = client.post("/api/agent/resumo/11222333000181?novo=true", headers=h).json()   # regerar: não cobra de novo em 30 dias
    assert r3["do_cache"] is False and r3["creditos_cobrados"] == 0 and len(chamadas) == 2
    assert saldo() == antes - 1
    # outra organização não vê o resumo guardado
    from tests.conftest import new_account
    outra = new_account(client, "Outra Org")
    assert client.post("/api/agent/resumo/11222333000181", headers=outra["headers"]).json()["do_cache"] is False
    assert any(m["aba"] == "Resumo executivo por IA" and m["status"] == "disponivel"
               for m in client.get("/api/companies/11222333000181", headers=h).json()["modulos"])
