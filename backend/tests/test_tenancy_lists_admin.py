import psycopg

from tests.conftest import APP_URL, new_account


def test_listas_e_isolamento_entre_organizacoes(client):
    a, b = new_account(client, "Org A"), new_account(client, "Org B")
    lst = client.post("/api/lists", headers=a["headers"], json={"nome": "Usinagens SP"}).json()
    r = client.post(f"/api/lists/{lst['id']}/items", headers=a["headers"],
                    json={"cnpjs": ["11222333000181", "22333444000181", "99999999000191"]}).json()
    assert r["adicionados"] == 2 and r["ignorados_nao_encontrados"] == ["99999999000191"]
    assert client.get(f"/api/lists/{lst['id']}", headers=a["headers"]).json()["total"] == 2
    # Org B não vê, não lê, não altera
    assert client.get("/api/lists", headers=b["headers"]).json() == []
    assert client.get(f"/api/lists/{lst['id']}", headers=b["headers"]).status_code == 404
    assert client.post(f"/api/lists/{lst['id']}/items", headers=b["headers"], json={"cnpjs": ["44555666000181"]}).status_code == 404
    assert client.delete(f"/api/lists/{lst['id']}", headers=b["headers"]).status_code == 404
    # Dashboard reflete somente a própria org
    assert client.get("/api/dashboard", headers=a["headers"]).json()["indicadores"]["empresas_prospectadas"] == 2
    assert client.get("/api/dashboard", headers=b["headers"]).json()["indicadores"]["empresas_prospectadas"] == 0


def test_rls_no_banco_sem_contexto_nao_ve_nada(client):
    a = new_account(client, "Org RLS")
    client.post("/api/lists", headers=a["headers"], json={"nome": "Secreta"})
    with psycopg.connect(APP_URL) as c:
        assert c.execute("SELECT count(*) FROM app.lists").fetchone()[0] == 0           # sem org no contexto
        assert c.execute("SELECT count(*) FROM app.organizations").fetchone()[0] == 0
        c.execute("SELECT set_config('app.org_id', gen_random_uuid()::text, false)")
        assert c.execute("SELECT count(*) FROM app.lists").fetchone()[0] == 0           # org errada


def test_exportacao_csv_e_xlsx(client, account):
    h = account["headers"]
    lst = client.post("/api/lists", headers=h, json={"nome": "Exportar"}).json()
    client.post(f"/api/lists/{lst['id']}/items", headers=h, json={"cnpjs": ["11222333000181", "33444555000181"]})
    r = client.get(f"/api/lists/{lst['id']}/export?formato=csv", headers=h)
    assert r.status_code == 200
    txt = r.content.decode("utf-8-sig")
    assert "11.222.333/0001-81" in txt and "estimado" in txt
    assert "12345678901" not in txt and "hotmail" not in txt
    x = client.get(f"/api/lists/{lst['id']}/export?formato=xlsx", headers=h)
    assert x.status_code == 200 and x.content[:2] == b"PK"


def test_dados_demo_nao_sao_exportados(client, account):
    h = account["headers"]
    demo = client.post("/api/companies/search", headers=h, json={"incluir_demo": True, "q": "DEMO"}).json()["resultados"][0]
    lst = client.post("/api/lists", headers=h, json={"nome": "Demo"}).json()
    client.post(f"/api/lists/{lst['id']}/items", headers=h, json={"cnpjs": [demo["cnpj"]]})
    r = client.get(f"/api/lists/{lst['id']}/export", headers=h)
    assert r.headers["X-Linhas-Omitidas"] == "1" and demo["cnpj_formatado"] not in r.content.decode("utf-8-sig")


def test_modelos_de_pesquisa(client, account):
    h = account["headers"]
    r = client.post("/api/saved-searches", headers=h, json={"nome": "Metal 150km", "modulo": "geo_radar",
                                                             "filtros": {"segmentos": ["metalurgia"], "origem": {"codigo_ibge": 3505708}, "raio_km": 150}})
    assert r.status_code == 200
    assert [x["nome"] for x in client.get("/api/saved-searches", headers=h).json()] == ["Metal 150km"]


def test_painel_gds(client, database):
    comum = new_account(client, "Cliente X")
    assert client.get("/api/admin/overview", headers=comum["headers"]).status_code == 403
    adm = new_account(client, "Grupo GDS")
    with psycopg.connect(database) as c:
        c.execute("UPDATE app.users SET platform_role='gds_admin' WHERE email=%s", (adm["email"],))
    ov = client.get("/api/admin/overview", headers=adm["headers"]).json()
    assert ov["organizacoes"] >= 2 and "mrr_contratado" in ov
    orgs = client.get("/api/admin/orgs?q=Cliente X", headers=adm["headers"]).json()
    oid = orgs[0]["id"]
    assert client.patch(f"/api/admin/orgs/{oid}", headers=adm["headers"], json={"status": "blocked"}).status_code == 422  # sem justificativa
    assert client.patch(f"/api/admin/orgs/{oid}", headers=adm["headers"],
                        json={"status": "blocked", "justificativa": "Teste de bloqueio"}).status_code == 200
    assert client.get("/api/dashboard", headers=comum["headers"]).status_code == 403
    assert client.post(f"/api/admin/orgs/{oid}/credits", headers=adm["headers"],
                       json={"quantidade": 100, "justificativa": "Bônus comercial"}).status_code == 200
    log = client.get("/api/admin/audit", headers=adm["headers"]).json()
    assert any(x["acao"] == "admin.org.alterar" and x["justificativa"] == "Teste de bloqueio" for x in log)
    assert client.put("/api/admin/plans/starter", headers=adm["headers"],
                      json={"nome": "Starter", "preco_mensal": 117, "max_usuarios": 1, "creditos_mensais": 120, "modulos": ["company_radar"]}).status_code == 200
    assert [p for p in client.get("/api/public/plans").json() if p["slug"] == "starter"][0]["preco_mensal"] == 117


def test_canal_titular_lgpd(client):
    r = client.post("/api/public/titulares", json={"nome": "Fulano", "email": "fulano@ex.com.br", "tipo": "oposicao",
                                                   "descricao": "Não desejo ter meu perfil profissional exibido."})
    assert r.status_code == 200 and r.json()["protocolo"]


def test_integracoes_status(client, account):
    st = {i["provedor"]: i["status"] for i in client.get("/api/integrations", headers=account["headers"]).json()}
    assert st["llm"] == "pendente" and st["linkedin"] == "pendente" and st["brasilapi"] == "ativo"


def test_contato_comercial(client):
    r = client.post("/api/public/contact", json={"nome": "Ana", "email": "ana@industria.com.br", "empresa": "Ind",
                                                 "interesse": "demonstracao", "consentimento": True})
    assert r.status_code == 200
    assert client.post("/api/public/contact", json={"nome": "Ana", "email": "ana@industria.com.br", "interesse": "contato",
                                                    "consentimento": False}).status_code == 422
