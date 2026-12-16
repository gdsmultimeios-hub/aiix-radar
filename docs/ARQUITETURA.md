# AIIX RADAR — Arquitetura técnica

*Plataforma SaaS de inteligência comercial B2B · do Grupo GDS*
*Versão 0.1 (Fase 1: fundação e MVP) · dezembro de 2026*

---

## 1. Working Backwards: PR/FAQ resumido

### Press release (imaginando o lançamento)

**AIIX RADAR: sua equipe comercial encontra, em minutos, as indústrias certas para prospectar em qualquer raio do Brasil**

*Gestores comerciais B2B deixam de montar listas à mão em planilhas e passam a ter uma carteira qualificada, com fonte e confiabilidade de cada dado.*

**Problema.** Times de vendas B2B, principalmente os que vendem para indústrias, gastam horas por semana garimpando empresas em buscadores, planilhas e bases desatualizadas. O resultado são listas incompletas, sem critério territorial e com dados de origem duvidosa, o que gera abordagens frias e baixa conversão.

**Solução.** O AIIX RADAR reúne a base oficial do CNPJ, inteligência geográfica e (nas próximas fases) decisores, compradores e concorrentes numa única plataforma. O vendedor diz o que quer ("metalúrgicas num raio de 150 km de Alphaville, faturamento acima de R$ 10 milhões") e recebe a lista pronta, com mapa, ficha de cada empresa e exportação para Excel.

**Benefício.** Menos tempo montando lista e mais tempo vendendo. Cada informação mostra de onde veio, quando foi verificada e se é confirmada ou estimada.

**Experiência.** Cadastro em 1 minuto, sem cartão. O usuário escolhe segmentos industriais, um ponto no mapa e um raio; filtra por porte e faturamento; abre a Ficha 360° de cada empresa; salva em listas; exporta.

### FAQ essencial

| Pergunta | Resposta |
|---|---|
| Para quem é? | Gestores comerciais, SDRs e consultores que vendem B2B, com foco em quem vende para a indústria. |
| Qual problema resolve? | Tempo excessivo e baixa qualidade na montagem de listas de prospecção territoriais. |
| Como funciona? | Base pública do CNPJ carregada por ETL + busca avançada + raio geográfico (PostGIS) + listas e exportação. |
| Quais dados são necessários do cliente? | Nenhum para começar. Opcionalmente, lista de clientes atuais (Expansão de Mercado, Fase 3). |
| Quanto custa? | Planos sugeridos de R$ 97 a R$ 1.497/mês, editáveis pelo administrador (ver docs de Go to Market/Go to Money). |
| Prazo de implantação? | Imediato (SaaS). Carga inicial da base RF: horas, uma vez por mês. |
| Limitações? | Faturamento e funcionários não existem na base pública: sem fonte licenciada, só faixas estimadas. Geolocalização é aproximada (centro do município) até haver geocodificador autorizado. Decisores e compradores dependem de fontes autorizadas (Fase 2). |
| Riscos? | Licenciamento de fontes (LinkedIn não permite scraping), LGPD sobre dados de pessoas, custo de geocodificação em escala. |
| Diferencial? | Foco industrial (biblioteca CNAE curada), raio geográfico de verdade, transparência de fonte e confiança por campo, preço acessível a PMEs. |
| Por que comprar? | Porque substitui horas de pesquisa manual por minutos, com dados oficiais e auditáveis. |

**Pergunta central AIIX:** *Se eu fosse o cliente, pagaria?* Sim, se a lista que recebo for melhor e mais rápida do que a que monto sozinho. A Fase 1 entrega isso com dados oficiais; o valor percebido cresce muito com decisores e compradores (Fase 2), que é onde a disposição a pagar é maior. **Por isso, a validação comercial deve acontecer já com a Fase 1 nas mãos de 5 a 10 clientes-piloto.**

---

## 2. Recorte de MVP

| Versão | Escopo | Objetivo de negócio |
|---|---|---|
| **MVP (Fase 1, este incremento)** | Landing, cadastro/login/MFA, multi-tenant com RLS, dashboard, Radar de Empresas (filtros cadastrais, CNAE, segmentos, localização, faixas de faturamento com confiabilidade), Radar Geográfico (raio, mapa, calor, polos), Ficha 360° (RF, sócios, filiais), listas e exportação CSV/Excel, interpretador de comandos por regras, painel GDS básico, ETL Receita Federal | Validar se PMEs B2B pagam por listas territoriais qualificadas |
| **V2 (Fases 2 e 3)** | Agente AIIX com LLM, Radares de Pessoas, Compradores e Social com fontes autorizadas, Pontuação AIIX, Decisores, Radar de Concorrentes, Expansão de Mercado, Radar de Grupos, comparador | Aumentar ticket e retenção com decisores e inteligência competitiva |
| **V3 (Fases 4 e 5)** | CRM Kanban, campanhas com IA, alertas, analytics, assinaturas Asaas, créditos pagos, API Corporativa | Recorrência, expansão de receita e escala |

---

## 3. Visão geral da arquitetura

```
              Navegador (Next.js 16 / React 19 / Tailwind 4 / MapLibre)
                         │  HTTPS  (só /api do próprio domínio; nenhuma chave externa no browser)
                         ▼
   ┌──────────── Next.js server (proxy /api → backend, headers de segurança) ────────────┐
                         │
                         ▼
             FastAPI (Python 3.13) — app/main.py
   ┌──────────┬──────────┬──────────┬──────────┬──────────┬──────────┬──────────┐
   │  auth    │companies │  lists   │dashboard │  agent   │  meta    │  admin   │
   │ JWT+MFA  │busca/geo │export    │métricas  │regras→   │segmentos │ GDS      │
   │ sessões  │ficha 360 │CSV/XLSX  │          │filtros   │integr.   │ auditado │
   └────┬─────┴────┬─────┴──────────┴──────────┴──────────┴──────────┴──────────┘
        │          │ adaptadores de fonte (services/)
        │          ├── Base local Receita Federal (schema ref)
        │          ├── BrasilAPI (consulta pontual + cache + crédito)
        │          └── [pendentes] geocoder, LLM, LinkedIn/API, Google Places, provedor licenciado, Asaas
        ▼
   PostgreSQL 16 + PostGIS 3 + pg_trgm + unaccent
     schema ref  → base empresarial COMPARTILHADA (pública/licenciada)
     schema app  → dados PRIVADOS por organização, com Row Level Security
        ▲
        │  ETL mensal (app/etl/receita.py): zip oficial → COPY → upsert → geo → versão
   Dados Abertos do CNPJ (Receita Federal)
```

### Decisões e justificativas

| Tema | Decisão | Por quê |
|---|---|---|
| Autenticação | Implementação própria (bcrypt + JWT com sessão revogável + TOTP) em vez de Supabase Auth | O prompt aceita "Supabase Auth ou equivalente". Própria mantém a solução auto-hospedável, sem dependência de terceiro no MVP, e já cobre e-mail/senha, recuperação, MFA, controle e revogação de sessões e bloqueio por tentativas. Migrar para Supabase/Keycloak é possível trocando `security.py`. |
| Multi-tenancy | Banco único, schema `app` com RLS por `org_id` (`SET LOCAL app.org_id`) e papel de banco `aiix_app` sem BYPASSRLS | Isolamento garantido pelo banco, não só pela aplicação. Testes automatizados provam que outra org e uma conexão sem contexto não veem nada. |
| Base compartilhada × privada | `ref` (CNPJ, CNAE, municípios, fontes, evidências) separado de `app` | Requisito 33: separar base compartilhável dos dados de cada cliente. |
| Geografia | PostGIS `geography(Point)` + `ST_DWithin` com índice GiST; coluna `geo_precisao` (endereco/cep/municipio) | Raio real em metros na esfera; precisão sempre explícita. Sem geocodificador autorizado, usa centróide do município (IBGE↔SIAFI). |
| Faturamento | View `ref.v_faturamento`: confirmado (tabela `ref.financeiro`) ou faixa estimada pelo porte cadastral (ME ≤ 360 mil, EPP 360 mil a 4,8 mi, MEI ≤ 81 mil, Demais > 4,8 mi sem teto) com confiança 0,35 | A RF não publica faturamento. Nunca usa capital social. Filtro compara faixas por sobreposição e avisa o usuário. |
| CNPJ alfanumérico | `text` com `CHECK ^[0-9A-Z]{12}[0-9]{2}$` e validação módulo 11 com valor ASCII−48 | IN RFB 2.229/2024; validado com o exemplo oficial `12.ABC.345/01DE-35`. |
| Busca textual | `pg_trgm` + `f_unaccent` imutável, índices GIN | Busca por razão social/fantasia sem acento e por trechos. |
| Mapas | MapLibre GL + estilo configurável (padrão OpenFreeMap), fallback local se o provedor cair | Sem chave no frontend; uso comercial permitido; o mapa continua mostrando pontos e raio mesmo sem o mapa base. |
| IA | Fase 1: interpretador determinístico por regras, transparente. Fase 2: LLM com tool calling, saídas estruturadas e proteção contra prompt injection | "Não simular resultados": só aplicamos o que foi de fato entendido e listamos o que não foi atendido. |
| Filas/cache | Rate limit em memória no MVP; Redis previsto para workers, cache e rate limit distribuído | Simplicidade no MVP, sem bloquear a evolução. |

---

## 4. Modelo de dados (resumo)

Migrations em `db/migrations/` (aplicadas em ordem):

| Arquivo | Conteúdo |
|---|---|
| `0001_base_empresarial.sql` | Extensões; `ref.dataset_versions` (controle de versão do ETL); domínios RF (CNAEs, naturezas, qualificações, motivos, países); `ref.estados`, `ref.municipios` (IBGE + SIAFI + centróide); `ref.empresas` (raiz 8), `ref.estabelecimentos` (CNPJ 14, geo + precisão), `ref.estabelecimento_cnaes` (principal + secundários), `ref.socios` (sem CPF); `ref.segmentos` + `ref.segmento_cnaes` (39 segmentos → prefixos CNAE 2.3); `ref.fontes`, `ref.evidencias` (fonte, URL, tipo, confiança, datas, permissões); `ref.financeiro` |
| `0002_plataforma_multitenant.sql` | `app.plans`, `organizations`, `users`, `memberships` (owner/admin/membro/leitor), `sessions`, `password_resets`, `credit_prices`, `credit_ledger`, `searches`, `saved_searches`, `lists`, `list_items`, `integration_settings` (segredo cifrado), `audit_log`, `data_subject_requests`, `suppression_list`, `correction_requests` + políticas RLS |
| `0003_modelo_fases_2_a_5.sql` | Modelo já estabilizado para as próximas fases: departamentos, cargos (sinônimos PT/EN), profissionais, vínculos (atual/antigo/não confirmado), categorias de compra (com flag de inferência), canais corporativos, concorrentes (com justificativa; "confirmado" nunca só por CNAE), relações societárias (confirmada/potencial/não verificada), pipelines, leads (único por org+CNPJ), contatos, oportunidades, atividades, campanhas (aprovação obrigatória), alertas, relatórios, exportações, assinaturas, pagamentos, cupons + RLS |
| `0004_dados_referencia_e_papeis.sql` | Fontes, biblioteca de segmentos, view de faturamento, planos sugeridos, preços de créditos, permissões por papel, papéis de banco `aiix_app` (sem BYPASSRLS) e `aiix_etl` |
| `0005_contato_comercial.sql` | Contatos e pedidos de demonstração da landing page |

Tabelas do item 33 do escopo e onde estão: empresas, estabelecimentos, CNAEs, sócios, administradores (`ref.socios` com qualificação), localizações (colunas geo), financeiro, profissionais, vínculos, cargos, departamentos, compradores (vínculos + `comprador_categorias`), categorias de compra, redes sociais e canais (`canais_corporativos`), concorrentes, semelhantes (`app.similar_runs`), relações societárias, fontes, evidências, pesquisas, resultados (`searches` + `similar_runs`), listas, leads, oportunidades, atividades, funis (`pipelines`), campanhas, alertas, relatórios, usuários, organizações, permissões (`memberships` + `roles_permissions`), assinaturas, planos, pagamentos, créditos, consumo (`credit_ledger`), integrações, auditoria, solicitações de titulares.

---

## 5. Segurança e multi-tenancy

- **RLS forçado** (`FORCE ROW LEVEL SECURITY`) em todas as tabelas de cliente; o backend abre cada transação com `set_config('app.org_id', …, true)`. Rotinas GDS usam `app.platform_admin='on'`, sempre auditadas, e acesso a dados de um cliente exige justificativa.
- **RBAC** por papel na organização (`owner`, `admin`, `membro`, `leitor`) e papel de plataforma (`gds_admin`).
- **Sessões revogáveis**: o JWT referencia uma linha em `app.sessions`; logout, troca de senha e bloqueio revogam.
- **Senhas** bcrypt (custo 12), política mínima, bloqueio após 5 falhas, recuperação por token de uso único com hash e validade de 1 hora, sem enumeração de contas.
- **MFA TOTP** (RFC 6238).
- **SQL injection**: 100% das consultas parametrizadas (psycopg); filtros validados por Pydantic.
- **XSS**: React escapa por padrão; popups do mapa montados via DOM `textContent`; headers `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`.
- **Rate limiting** em login, cadastro, recuperação, canal LGPD e contato.
- **Segredos** só em variáveis de ambiente do servidor; nenhuma chave no frontend (o navegador só fala com `/api` do próprio domínio).
- **Créditos** com lock consultivo por organização (evita saldo negativo concorrente) e cobrança única por referência em 30 dias.
- **Pendentes para produção**: criptografia em repouso do volume (provedor de nuvem), cifragem de `mfa_secret` e `integration_settings` com KMS, Redis para rate limit distribuído, WAF, backups/DR automatizados, rotação de credenciais (ver INTEGRACOES-PENDENTES.md).

## 6. LGPD e governança

- Minimização: CPF de sócios descartado no ETL (nem coluna existe); representante legal não carregado; razão social de empresário individual/MEI tem o CPF removido na exibição; telefone e e-mail de MEI e e-mails de webmail não são exibidos nem exportados.
- Transparência: toda informação tem fonte; evidências guardam URL, data de coleta, tipo (confirmada, fonte identificada, estimada, não localizada, conflitante) e permissões de armazenar/exportar.
- Exportação respeita `ref.fontes.pode_exportar` (dados demonstrativos nunca saem).
- Canal do titular (`/api/public/titulares` e Central de Ajuda), lista de supressão, solicitações de correção, auditoria de consultas (`empresa.ficha`), registro de exportações.
- Política de Privacidade e Termos publicados como **minutas** para revisão jurídica.

## 7. Fontes de dados

Adaptadores independentes em `backend/app/services/` e status real em `/api/integrations`:

| Fonte | Status na Fase 1 |
|---|---|
| Dados Abertos do CNPJ (RF) | Implementado (ETL com validação, versões, deduplicação, upsert incremental, auditoria) |
| BrasilAPI | Implementado (consulta pontual, cache na base, evidência, 1 crédito) |
| IBGE municípios (código IBGE × SIAFI × centróide) | Implementado (seed MIT) |
| Geocodificador autorizado | Pendente |
| LLM | Pendente (interpretador por regras ativo) |
| LinkedIn / Google Places / redes sociais | Pendente (sem scraping; pesquisa direcionada na Ficha 360°) |
| Provedor licenciado de faturamento/funcionários; CVM | Pendente |
| Asaas, SMTP, Redis | Pendente |

## 8. Estrutura do código

```
aiix-radar/
├── backend/            FastAPI
│   ├── app/main.py     montagem da API, CORS, headers
│   ├── app/routers/    auth, companies, lists, dashboard, agent, meta, admin
│   ├── app/services/   companies (busca/geo/ficha), brasilapi, credits, privacy, notify
│   ├── app/etl/        receita.py (ETL oficial), demo_seed.py (dados fictícios, só dev)
│   └── tests/          38 testes (pytest) com PostgreSQL+PostGIS real
├── frontend/           Next.js (App Router)
│   ├── app/            landing, (auth), app/* (área logada), admin
│   └── components/     AppShell, FilterPanel, Results, MapView, ui…
├── db/migrations/      SQL versionado
├── db/seed/            municípios e estados (IBGE/SIAFI)
├── docker-compose.yml  db (PostGIS) + redis + api + web
└── docs/               este documento, instalação, integrações pendentes
```
