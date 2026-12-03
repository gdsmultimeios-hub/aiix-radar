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
