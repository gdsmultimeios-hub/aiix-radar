def s(client, acc, **f):
    r = client.post("/api/companies/search", headers=acc["headers"], json=f)
    assert r.status_code == 200, r.text
    return r.json()


def cnpjs(res):
    return {x["cnpj"] for x in res["resultados"]}


def test_demo_excluido_por_padrao(client, account):
    res = s(client, account, situacoes=[])
    assert all(not r["demonstrativo"] for r in res["resultados"])
    assert res["total"] == 5
    demo = s(client, account, situacoes=[], incluir_demo=True, por_pagina=200)
    assert any(r["demonstrativo"] for r in demo["resultados"])


def test_busca_por_segmento_e_cnae(client, account):
    assert cnpjs(s(client, account, segmentos=["usinagem"])) == {"11222333000181", "11222333000262"}
    assert cnpjs(s(client, account, segmentos=["cosmeticos"])) == {"22333444000181"}
    # com CNAEs secundários, o varejista com atividade secundária de cosméticos entra
    assert "33444555000181" in cnpjs(s(client, account, segmentos=["cosmeticos"], incluir_cnaes_secundarios=True))
    # múltiplos CNAEs/prefixos
    assert cnpjs(s(client, account, cnaes=["2733300", "2063"])) == {"44555666000181", "22333444000181"}
    assert "11222333000181" in cnpjs(s(client, account, segmentos=["fundicao"], incluir_cnaes_secundarios=True))


def test_filtros_cadastrais_e_geograficos(client, account):
    assert cnpjs(s(client, account, ufs=["RS"])) == {"44555666000181"}
    assert cnpjs(s(client, account, cnpj_basico="11222333", matriz=False)) == {"11222333000262"}
    assert cnpjs(s(client, account, q="usinagem")) == {"11222333000181", "11222333000262"}
    assert cnpjs(s(client, account, anos_mercado_min=20)) == {"11222333000181", "44555666000181"}
    assert cnpjs(s(client, account, capital_min=1_000_000)) == {"11222333000181", "11222333000262", "44555666000181"}
    assert cnpjs(s(client, account, mei=True)) == {"33444555000181"}


def test_geo_radar_raio(client, account):
    # Origem Barueri (Alphaville), raio 150 km: SP, Barueri e Campinas sim; Porto Alegre não.
    res = s(client, account, origem={"codigo_ibge": 3505708}, raio_km=150, ordenar="distancia")
    assert cnpjs(res) == {"11222333000181", "11222333000262", "22333444000181", "33444555000181"}
    assert res["resultados"][0]["distancia_km"] == 0.0
    assert res["origem"]["raio_km"] == 150
    campinas = [r for r in res["resultados"] if r["cnpj"] == "11222333000262"][0]
    assert 60 < campinas["distancia_km"] < 90
    # raio pequeno + distância mínima
    assert cnpjs(s(client, account, origem={"lat": -23.5057, "lon": -46.879}, raio_km=150, distancia_min_km=50)) == {"11222333000262"}
    # origem por CNPJ
    assert "44555666000181" in cnpjs(s(client, account, origem={"cnpj": "44555666000181"}, raio_km=5))
    r = client.post("/api/companies/search", headers=account["headers"], json={"raio_km": 10})
    assert r.status_code == 422


def test_mapa_e_polos(client, account):
    r = client.post("/api/geo/map", headers=account["headers"], json={"origem": {"codigo_ibge": 3505708}, "raio_km": 150}).json()
    assert len(r["pontos"]) == 4
    assert {p["municipio"] for p in r["polos"]} == {"Barueri", "São Paulo", "Campinas"}


def test_faturamento_com_origem_e_confiabilidade(client, account):
    res = s(client, account, faturamento_min=10_000_000, faturamento_max=100_000_000)
    # Só porte "Demais" (>R$4,8 mi, sem teto conhecido) pode ter faturamento nessa faixa
    assert cnpjs(res) == {"11222333000181", "11222333000262", "44555666000181"}
    fat = res["resultados"][0]["faturamento"]
    assert fat["classificacao"] == "estimado" and fat["metodo"] == "faixa_porte_cadastral" and fat["confianca"] < 0.5
    assert any("não informa faturamento" in a for a in res["avisos"])
    assert cnpjs(s(client, account, faturamento_min=10_000_000, faturamento_somente_confirmado=True)) == set()
    epp = s(client, account, faturamento_max=1_000_000)
    assert "22333444000181" in cnpjs(epp) and "44555666000181" not in cnpjs(epp)


def test_privacidade_lgpd(client, account):
    res = {r["cnpj"]: r for r in s(client, account, situacoes=[], por_pagina=50)["resultados"]}
    mei = res["33444555000181"]
    assert mei["razao_social"] == "JOAO TESTE DA SILVA"   # CPF removido da razão social
    assert mei["telefone"] is None and mei["email"] is None
    assert res["11222333000262"]["email"] is None          # webmail não é exibido
    assert res["11222333000181"]["email"] == "comercial@usiteste.com.br"
    assert cnpjs(s(client, account, possui_email_corporativo=True)) == {"11222333000181", "22333444000181", "44555666000181"}


def test_ficha_360_local(client, account):
    r = client.get("/api/companies/11.222.333.0001-81", headers=account["headers"])
    assert r.status_code == 200
    d = r.json()
    assert d["razao_social"] == "TESTE USINAGEM DE PRECISAO LTDA"
    assert {e["cnpj"] for e in d["estabelecimentos_grupo"]} == {"11222333000181", "11222333000262"}
    assert {s["nome"] for s in d["socios"]} == {"MARIA TESTE SOCIA", "TESTE HOLDING PARTICIPACOES LTDA"}
    assert "Usinagem" in d["segmentos"] and "Fundição" in d["segmentos"]
    assert any(m["status"] == "pendente" for m in d["modulos"])
    assert d["consulta_online"] is None
    assert client.get("/api/companies/11222333000182", headers=account["headers"]).status_code == 422


def test_ficha_online_brasilapi_com_creditos_e_cache(client, account, monkeypatch):
    from app.services import brasilapi
    chamadas = []

    def fake(c):
        chamadas.append(c)
        return {"cnpj": "19131243000197", "razao_social": "EMPRESA ONLINE TESTE LTDA", "nome_fantasia": "ONLINE",
                "identificador_matriz_filial": 1, "situacao_cadastral": 2, "data_inicio_atividade": "2013-10-03",
                "cnae_fiscal": 6201501, "cnae_fiscal_descricao": "Desenvolvimento de programas de computador sob encomenda",
                "cnaes_secundarios": [{"codigo": 6311900, "descricao": "Tratamento de dados"}],
                "uf": "SP", "codigo_municipio": 7107, "codigo_municipio_ibge": 3550308, "cep": "01311000",
                "codigo_natureza_juridica": 2062, "natureza_juridica": "Sociedade Empresária Limitada",
                "capital_social": 10000, "codigo_porte": 5, "opcao_pelo_simples": False, "opcao_pelo_mei": False,
                "qsa": [{"nome_socio": "SOCIO ONLINE", "identificador_de_socio": 2, "cnpj_cpf_do_socio": "***111222**",
                         "codigo_qualificacao_socio": 49, "qualificacao_socio": "Sócio-Administrador"}]}
    monkeypatch.setattr(brasilapi, "fetch_cnpj", fake)
    h = account["headers"]
    antes = client.get("/api/auth/me", headers=h).json()["creditos"]
    d = client.get("/api/companies/19131243000197", headers=h).json()
    assert d["consulta_online"] == {"fonte": "brasilapi", "creditos_cobrados": 1}
    assert d["municipio"] == "São Paulo" and d["geo"]["precisao"] == "municipio"
    assert d["evidencias"][0]["fonte_slug"] == "brasilapi"
    assert client.get("/api/auth/me", headers=h).json()["creditos"] == antes - 1
    # atualização dentro de 30 dias: consulta de novo, mas não cobra outra vez
    d2 = client.get("/api/companies/19131243000197?atualizar=true", headers=h).json()
    assert d2["consulta_online"]["creditos_cobrados"] == 0 and len(chamadas) == 2
    # agora está na base local: não consulta a fonte online
    client.get("/api/companies/19131243000197", headers=h)
    assert len(chamadas) == 2


def test_fonte_online_indisponivel(client, account, monkeypatch):
    from app.services import brasilapi

    def down(c):
        raise brasilapi.ProviderUnavailable("timeout")
    monkeypatch.setattr(brasilapi, "fetch_cnpj", down)
    antes = client.get("/api/auth/me", headers=account["headers"]).json()["creditos"]
    r = client.get("/api/companies/06990590000123", headers=account["headers"])
    assert r.status_code == 503 and "indisponível" in r.json()["detail"]
    assert client.get("/api/auth/me", headers=account["headers"]).json()["creditos"] == antes  # nada cobrado


def test_pesquisa_em_lote(client, account):
    r = client.post("/api/companies/batch", headers=account["headers"],
                    json={"cnpjs": ["11.222.333/0001-81", "11222333000199", "45997418000153"]}).json()
    assert [x["cnpj"] for x in r["resultados"]] == ["11222333000181"]
    assert r["invalidos"] == ["11222333000199"]
    assert r["nao_encontrados_na_base"] == ["45997418000153"]
