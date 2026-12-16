import pyotp

from tests.conftest import new_account


def test_cadastro_login_me(client):
    acc = new_account(client, "Indústria Alfa")
    me = client.get("/api/auth/me", headers=acc["headers"]).json()
    assert me["organizacao"]["nome"] == "Indústria Alfa"
    assert me["user"]["papel"] == "owner"
    assert me["creditos"] == 50
    r = client.post("/api/auth/login", json={"email": acc["email"], "senha": "SenhaForte123"})
    assert r.status_code == 200 and r.json()["access_token"]


def test_senha_fraca_e_termos(client):
    r = client.post("/api/auth/register", json={"nome": "X Y", "email": "fraca@ex.com.br", "senha": "abcdefghijk",
                                                 "empresa": "Org", "aceite_termos": True})
    assert r.status_code == 422
    r = client.post("/api/auth/register", json={"nome": "X Y", "email": "termos@ex.com.br", "senha": "SenhaForte123",
                                                 "empresa": "Org", "aceite_termos": False})
    assert r.status_code == 422


def test_email_duplicado(client, account):
    r = client.post("/api/auth/register", json={"nome": "X Y", "email": account["email"], "senha": "SenhaForte123",
                                                 "empresa": "Org", "aceite_termos": True})
    assert r.status_code == 409


def test_bloqueio_apos_tentativas(client, account):
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": account["email"], "senha": "errada12345"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": account["email"], "senha": "SenhaForte123"}).status_code == 423


def test_logout_revoga_sessao(client, account):
    assert client.post("/api/auth/logout", headers=account["headers"]).status_code == 200
    assert client.get("/api/auth/me", headers=account["headers"]).status_code == 401


def test_recuperacao_de_senha(client, account):
    r = client.post("/api/auth/password/forgot", json={"email": account["email"]}).json()
    assert "dev_token" in r  # sem SMTP em ambiente de teste
    assert client.post("/api/auth/password/reset", json={"token": r["dev_token"], "nova_senha": "NovaSenha456"}).status_code == 200
    assert client.post("/api/auth/password/reset", json={"token": r["dev_token"], "nova_senha": "NovaSenha789"}).status_code == 400
    assert client.post("/api/auth/login", json={"email": account["email"], "senha": "NovaSenha456"}).status_code == 200
    # e-mail inexistente: mesma resposta (sem enumeração)
    assert client.post("/api/auth/password/forgot", json={"email": "naoexiste@ex.com.br"}).json() == {"ok": True}


def test_mfa_totp(client, account):
    s = client.post("/api/auth/mfa/setup", headers=account["headers"]).json()["secret"]
    assert client.post("/api/auth/mfa/enable", headers=account["headers"], json={"codigo": "000000"}).status_code == 400
    assert client.post("/api/auth/mfa/enable", headers=account["headers"], json={"codigo": pyotp.TOTP(s).now()}).status_code == 200
    r = client.post("/api/auth/login", json={"email": account["email"], "senha": "SenhaForte123"})
    assert r.status_code == 401 and r.json()["detail"]["mfa_required"]
    r = client.post("/api/auth/login", json={"email": account["email"], "senha": "SenhaForte123", "codigo_mfa": pyotp.TOTP(s).now()})
    assert r.status_code == 200


def test_sem_token(client):
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/dashboard", headers={"Authorization": "Bearer xyz"}).status_code == 401


def test_erros_de_validacao_em_portugues(client):
    r = client.post("/api/auth/register", json={"nome": "X Y", "email": "nao-e-email", "senha": "SenhaForte123", "aceite_termos": True})
    assert r.status_code == 422
    msgs = " | ".join(e["msg"] for e in r.json()["detail"])
    assert "E-mail: não é um e-mail válido" in msgs
    assert "Empresa: é obrigatório" in msgs
    assert "Field required" not in msgs and "valid email" not in msgs
