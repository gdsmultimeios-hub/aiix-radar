-- AIIX RADAR — Migration 0002
-- Dados PRIVADOS de cada cliente (schema "app"), isolados por organização com Row Level Security.
-- O backend conecta com o papel "aiix_app" (sem BYPASSRLS) e, em cada transação, executa
--   SELECT set_config('app.org_id', '<uuid>', true);
-- Rotinas do painel GDS usam set_config('app.platform_admin','on', true) e são auditadas.

CREATE SCHEMA IF NOT EXISTS app;

CREATE OR REPLACE FUNCTION app.current_org() RETURNS uuid LANGUAGE sql STABLE AS
$$ SELECT nullif(current_setting('app.org_id', true), '')::uuid $$;

CREATE OR REPLACE FUNCTION app.is_platform_admin() RETURNS boolean LANGUAGE sql STABLE AS
$$ SELECT coalesce(current_setting('app.platform_admin', true), '') = 'on' $$;

-- ---------------------------------------------------------------
-- Planos e assinaturas (valores editáveis pelo administrador GDS)
-- ---------------------------------------------------------------
CREATE TABLE app.plans (
    slug             text PRIMARY KEY,
    nome             text NOT NULL,
    preco_mensal     numeric(10,2) NOT NULL,
    moeda            char(3) NOT NULL DEFAULT 'BRL',
    max_usuarios     integer NOT NULL,
    creditos_mensais integer NOT NULL,
    modulos          text[] NOT NULL DEFAULT '{}',
    ativo            boolean NOT NULL DEFAULT true,
    ordem            integer NOT NULL DEFAULT 0,
    atualizado_em    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.organizations (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nome          text NOT NULL,
    cnpj          text,
    plan_slug     text NOT NULL REFERENCES app.plans(slug),
    status        text NOT NULL DEFAULT 'trial' CHECK (status IN ('trial','active','past_due','blocked','canceled')),
    trial_ate     date,
    limite_creditos_aprovacao integer NOT NULL DEFAULT 50, -- pesquisas acima disso pedem aprovação
    criado_em     timestamptz NOT NULL DEFAULT now()
);

-- Identidade global do usuário (um usuário pode pertencer a mais de uma organização)
CREATE TABLE app.users (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email           text NOT NULL UNIQUE CHECK (email = lower(email)),
    nome            text NOT NULL,
    senha_hash      text NOT NULL,
    mfa_secret      text,               -- TOTP (cifrado pela aplicação antes de gravar)
    mfa_ativo       boolean NOT NULL DEFAULT false,
    platform_role   text CHECK (platform_role IN ('gds_admin','gds_suporte')),
    bloqueado       boolean NOT NULL DEFAULT false,
    falhas_login    integer NOT NULL DEFAULT 0,
    ultimo_login    timestamptz,
    criado_em       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.memberships (
    org_id   uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id  uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
    papel    text NOT NULL CHECK (papel IN ('owner','admin','membro','leitor')),
    criado_em timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (org_id, user_id)
);
CREATE INDEX memberships_user ON app.memberships (user_id);

-- Sessões (permite revogação/controle de sessões) e recuperação de senha
CREATE TABLE app.sessions (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
    org_id      uuid REFERENCES app.organizations(id) ON DELETE CASCADE,
    ip          inet,
    user_agent  text,
    criado_em   timestamptz NOT NULL DEFAULT now(),
    expira_em   timestamptz NOT NULL,
    revogado_em timestamptz
);
CREATE INDEX sessions_user ON app.sessions (user_id);

CREATE TABLE app.password_resets (
    token_hash text PRIMARY KEY,
    user_id    uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
    expira_em  timestamptz NOT NULL,
    usado_em   timestamptz
);

-- ---------------------------------------------------------------
-- Créditos (razão contábil: saldo = soma dos lançamentos)
-- ---------------------------------------------------------------
CREATE TABLE app.credit_prices (
    operacao  text PRIMARY KEY,   -- 'consulta_cadastral_online','busca_avancada','geo_radar','exportacao',...
    creditos  integer NOT NULL CHECK (creditos >= 0),
    descricao text
);

CREATE TABLE app.credit_ledger (
    id          bigserial PRIMARY KEY,
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id     uuid REFERENCES app.users(id),
    operacao    text NOT NULL,
    quantidade  integer NOT NULL,           -- positivo = crédito, negativo = consumo
    referencia  text,                       -- ex.: CNPJ consultado (para cache e não cobrar duas vezes)
    custo_operacional numeric(12,4),         -- custo real estimado do provedor
    criado_em   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX credit_ledger_org ON app.credit_ledger (org_id, criado_em DESC);

-- ---------------------------------------------------------------
-- Pesquisas, modelos de pesquisa e listas comerciais
-- ---------------------------------------------------------------
CREATE TABLE app.searches (
    id          bigserial PRIMARY KEY,
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id     uuid REFERENCES app.users(id),
    modulo      text NOT NULL,              -- 'company_radar','geo_radar','cnpj'
    filtros     jsonb NOT NULL,
    total       integer,
    duracao_ms  integer,
    fontes      jsonb NOT NULL DEFAULT '[]',
    criado_em   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX searches_org ON app.searches (org_id, criado_em DESC);

CREATE TABLE app.saved_searches (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id    uuid REFERENCES app.users(id),
    nome       text NOT NULL,
    modulo     text NOT NULL,
    filtros    jsonb NOT NULL,
    criado_em  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.lists (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    criado_por uuid REFERENCES app.users(id),
    nome       text NOT NULL,
    descricao  text,
    criado_em  timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.list_items (
    list_id    uuid NOT NULL REFERENCES app.lists(id) ON DELETE CASCADE,
    org_id     uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    cnpj       text NOT NULL,               -- estabelecimento (distingue matriz/filiais)
    adicionado_por uuid REFERENCES app.users(id),
    observacao text,
    criado_em  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (list_id, cnpj)
);
CREATE INDEX list_items_org ON app.list_items (org_id);

-- ---------------------------------------------------------------
-- Integrações: status por provedor. Segredos NUNCA em texto puro (cifrados com chave do servidor).
-- ---------------------------------------------------------------
CREATE TABLE app.integration_settings (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid REFERENCES app.organizations(id) ON DELETE CASCADE,  -- NULL = configuração global GDS
    provedor    text NOT NULL,
    ativo       boolean NOT NULL DEFAULT false,
    segredo_cifrado bytea,
    config      jsonb NOT NULL DEFAULT '{}',
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    UNIQUE (org_id, provedor)
);

-- ---------------------------------------------------------------
-- Auditoria, LGPD (titulares, oposição/supressão) e correções
-- ---------------------------------------------------------------
CREATE TABLE app.audit_log (
    id          bigserial PRIMARY KEY,
    org_id      uuid,
    user_id     uuid,
    acao        text NOT NULL,
    alvo        text,
    detalhes    jsonb NOT NULL DEFAULT '{}',
    justificativa text,                     -- obrigatório para acesso administrativo a dados de clientes
    ip          inet,
    criado_em   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_org ON app.audit_log (org_id, criado_em DESC);

CREATE TABLE app.data_subject_requests (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nome         text NOT NULL,
    email        text NOT NULL,
    tipo         text NOT NULL CHECK (tipo IN ('acesso','correcao','exclusao','oposicao','portabilidade','informacao')),
    descricao    text,
    status       text NOT NULL DEFAULT 'aberta' CHECK (status IN ('aberta','em_analise','atendida','indeferida')),
    resposta     text,
    criado_em    timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now()
);

-- Lista de supressão global (oposição de titulares): nunca exibir/exportar o identificador suprimido
CREATE TABLE app.suppression_list (
    id          bigserial PRIMARY KEY,
    tipo        text NOT NULL CHECK (tipo IN ('nome_profissional','email','telefone','url_perfil')),
    valor_hash  text NOT NULL UNIQUE,       -- sha256 do valor normalizado
    motivo      text,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.correction_requests (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id     uuid REFERENCES app.users(id),
    entidade    text NOT NULL,
    entidade_id text NOT NULL,
    campo       text,
    descricao   text NOT NULL,
    status      text NOT NULL DEFAULT 'aberta',
    criado_em   timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['credit_ledger','searches','saved_searches','lists','list_items','correction_requests'] LOOP
    EXECUTE format('ALTER TABLE app.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE app.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format($p$CREATE POLICY tenant_isolation ON app.%I
                     USING (org_id = app.current_org() OR app.is_platform_admin())
                     WITH CHECK (org_id = app.current_org() OR app.is_platform_admin())$p$, t);
  END LOOP;
END $$;

ALTER TABLE app.organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.organizations FORCE ROW LEVEL SECURITY;
CREATE POLICY org_self ON app.organizations
  USING (id = app.current_org() OR app.is_platform_admin())
  WITH CHECK (id = app.current_org() OR app.is_platform_admin());

ALTER TABLE app.memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.memberships FORCE ROW LEVEL SECURITY;
CREATE POLICY membership_org ON app.memberships
  USING (org_id = app.current_org() OR app.is_platform_admin()
         OR user_id = nullif(current_setting('app.user_id', true), '')::uuid)
  WITH CHECK (org_id = app.current_org() OR app.is_platform_admin());

ALTER TABLE app.integration_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.integration_settings FORCE ROW LEVEL SECURITY;
CREATE POLICY integ_org ON app.integration_settings
  USING (org_id = app.current_org() OR app.is_platform_admin() OR org_id IS NULL)
  WITH CHECK (org_id = app.current_org() OR app.is_platform_admin());

ALTER TABLE app.audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.audit_log FORCE ROW LEVEL SECURITY;
CREATE POLICY audit_read ON app.audit_log FOR SELECT
  USING (org_id = app.current_org() OR app.is_platform_admin());
CREATE POLICY audit_insert ON app.audit_log FOR INSERT WITH CHECK (true);
