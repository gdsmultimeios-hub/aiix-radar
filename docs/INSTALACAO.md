# AIIX RADAR — Instalação e implantação

## Requisitos
- PostgreSQL 16 com PostGIS 3 (extensões `postgis`, `pg_trgm`, `unaccent`, `pgcrypto`)
- Python 3.12+ (testado em 3.13) e Node.js 22+
- Opcional: Docker e Docker Compose

## Opção A — Docker Compose (mais rápido)
```bash
cp backend/.env.example backend/.env       # ajuste JWT_SECRET e demais variáveis
docker compose up -d --build               # db (aplica migrations na 1ª subida) + redis + api + web
```
Acesse http://localhost:3000. A API fica em http://localhost:8000/api (documentação em /docs apenas em development).

Para testar sem a base da Receita Federal, com dados FICTÍCIOS de demonstração:
```bash
# em backend/.env troque ALLOW_DEMO_DATA=false por ALLOW_DEMO_DATA=true e rode:
docker compose up -d                                       # recarrega a configuração
docker compose exec api python -m app.etl.demo_seed 300    # carrega municípios + 300 empresas DEMO
```
Depois crie sua conta em http://localhost:3000/cadastro e marque "Incluir dados demonstrativos" nas buscas.
Para parar: `docker compose down` (os dados ficam guardados). Para apagar tudo: `docker compose down -v`.

## Opção B — Manual
```bash
# 1) Banco
createdb aiix
python db/migrate.py postgresql://postgres:SENHA@localhost:5432/aiix
psql aiix -c "ALTER ROLE aiix_app PASSWORD 'SENHA_APP'; ALTER ROLE aiix_etl PASSWORD 'SENHA_ETL';"

# 2) Backend
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env    # preencha
uvicorn app.main:app --reload --port 8000

# 3) Frontend
cd ../frontend
npm install             # copia o worker do MapLibre para public/
cp .env.example .env.local
npm run dev             # ou: npm run build && npm start
```

## Carga da base da Receita Federal (ETL)
A Receita publica os Dados Abertos do CNPJ mensalmente (página oficial: https://dados.gov.br/dados/conjuntos-dados/cadastro-nacional-da-pessoa-juridica---cnpj).

```bash
cd backend
# a partir da URL da pasta mensal (baixa os .zip para ETL_CACHE_DIR):
python -m app.etl.receita --fonte https://arquivos.receitafederal.gov.br/dados/cnpj/dados_abertos_cnpj/2026-11/ --referencia 2026-11
# ou a partir de uma pasta local com os .zip já baixados:
python -m app.etl.receita --fonte /dados/cnpj/2026-11 --referencia 2026-11
# somente alguns tipos:
python -m app.etl.receita --fonte /dados/cnpj/2026-11 --referencia 2026-11 --somente empresas,simples
```
- Ordem: domínios → Empresas → Simples → Estabelecimentos (+CNAEs secundários e geolocalização por município) → Sócios.
- Cada carga gera uma linha em `ref.dataset_versions` (arquivos, sha256, linhas, erros, log). O status aparece no painel GDS e no Dashboard.
- Reprocessar o mesmo mês é idempotente (upsert).
- Volume da base completa: dezenas de milhões de estabelecimentos. Reserve ~150 GB de disco para dados + índices e algumas horas de processamento. Agende mensalmente (cron/systemd timer ou job do orquestrador).
- Se a RF mudar o endereço de publicação, baixe os .zip manualmente e use `--fonte <pasta>`.

## Dados demonstrativos (somente desenvolvimento)
```bash
ETL_DATABASE_URL=postgresql://... python -m app.etl.demo_seed 300
```
Cria empresas FICTÍCIAS (CNPJ alfanumérico iniciado por `DM`, razão social "DEMO …", `dataset='demo'`). Só aparecem com `ALLOW_DEMO_DATA=true` e a opção "Incluir dados demonstrativos" marcada; nunca são exportadas. O script se recusa a rodar com `AIIX_ENV=production`.

## Primeiro administrador Grupo GDS
Cadastre-se pela tela de cadastro e promova o usuário:
```sql
UPDATE app.users SET platform_role = 'gds_admin' WHERE email = 'admin@grupogds.com.br';
```

## Testes
```bash
cd backend
TEST_PG_ADMIN_URL="postgresql://postgres:SENHA@localhost:5432/postgres" pytest -q
```
Os testes criam o banco `aiix_pytest`, aplicam as migrations, rodam o ETL com arquivos no layout oficial e exercitam a API (38 testes). Frontend: `npm run lint && npm run build`. O workflow `.github/workflows/ci.yml` roda tudo em cada push.

## Ambientes
| Ambiente | AIIX_ENV | ALLOW_DEMO_DATA | Observações |
|---|---|---|---|
| Desenvolvimento | development | true | /docs habilitado; recuperação de senha devolve o código se não houver SMTP |
| Homologação | staging | true/false | Base RF real; SMTP de teste |
| Produção | production | false | JWT_SECRET obrigatório; HTTPS; backups; sem /docs |

## Checklist de produção
- [ ] HTTPS (proxy reverso/CDN) e HSTS
- [ ] `JWT_SECRET` forte e rotação planejada
- [ ] Senhas dos papéis `aiix_app` e `aiix_etl` fortes; acesso ao banco só pela rede privada
- [ ] Criptografia em repouso do volume/instância de banco e backups diários com teste de restauração
- [ ] SMTP transacional configurado (recuperação de senha)
- [ ] Redis para rate limit distribuído e filas
- [ ] Monitoramento (logs estruturados, métricas, alertas de erro) e auditoria revisada periodicamente
- [ ] Revisão jurídica da Política de Privacidade, Termos e avaliação de legítimo interesse (LIA)
- [ ] Carga mensal do ETL agendada

## Ativar o Agente AIIX (IA, Fase 2)

1. Crie uma conta em https://platform.claude.com, adicione créditos e gere uma chave em **API Keys**.
2. No arquivo `backend/.env`, preencha:
   ```
   LLM_PROVIDER=anthropic
   LLM_API_KEY=sua-chave
   LLM_MODEL=claude-opus-5-5
   ```
3. Reinicie a API: `docker compose up -d --build api`.

Sem a chave, tudo continua funcionando com o interpretador por regras. A chave fica só no servidor, nunca no navegador.
Custo estimado: centavos por pedido interpretado; o resumo executivo cobra 1 crédito do cliente por empresa a cada 30 dias.
