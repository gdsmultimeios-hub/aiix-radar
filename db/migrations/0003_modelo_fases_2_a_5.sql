-- AIIX RADAR — Migration 0003
-- Modelo de dados das Fases 2 a 5 (pessoas, compradores, concorrência, CRM, campanhas, alertas,
-- assinaturas e pagamentos). As tabelas já existem para estabilizar o modelo; os módulos que as usam
-- ainda NÃO estão implementados na Fase 1 (ver docs/INTEGRACOES-PENDENTES.md).

-- =============================== BASE COMPARTILHADA (ref) ===============================

CREATE TABLE ref.departamentos (slug text PRIMARY KEY, nome text NOT NULL);
CREATE TABLE ref.cargos (
    id               serial PRIMARY KEY,
    nome             text NOT NULL,
    departamento_slug text REFERENCES ref.departamentos(slug),
    nivel            text CHECK (nivel IN ('conselho','c_level','diretoria','gerencia','coordenacao','supervisao','analista','comprador','socio')),
    sinonimos        text[] NOT NULL DEFAULT '{}'   -- equivalentes PT/EN para pesquisa
);

-- Profissionais: apenas dados PROFISSIONAIS públicos/autorizados. Sem CPF, endereço residencial,
-- telefone/e-mail particular ou dados sensíveis.
CREATE TABLE ref.profissionais (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nome_profissional text NOT NULL,
    biografia_resumo text,
    perfis_publicos  jsonb NOT NULL DEFAULT '[]',     -- [{rede, url, verificado_em}]
    fonte_slug      text REFERENCES ref.fontes(slug),
    criado_em       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ref.vinculos_profissionais (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profissional_id uuid NOT NULL REFERENCES ref.profissionais(id) ON DELETE CASCADE,
    cnpj_basico     text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    cargo_texto     text NOT NULL,
    cargo_id        integer REFERENCES ref.cargos(id),
    departamento_slug text REFERENCES ref.departamentos(slug),
    status          text NOT NULL CHECK (status IN ('atual','antigo','nao_confirmado')),
    canal_corporativo text,                -- somente canal corporativo divulgado
    confianca       numeric(4,3),
    fonte_slug      text REFERENCES ref.fontes(slug),
    url_origem      text,
    verificado_em   timestamptz
);
CREATE INDEX vinculos_empresa ON ref.vinculos_profissionais (cnpj_basico);

CREATE TABLE ref.categorias_compra (slug text PRIMARY KEY, nome text NOT NULL);
CREATE TABLE ref.comprador_categorias (
    vinculo_id     uuid NOT NULL REFERENCES ref.vinculos_profissionais(id) ON DELETE CASCADE,
    categoria_slug text NOT NULL REFERENCES ref.categorias_compra(slug),
    inferida       boolean NOT NULL,        -- true = inferência (sinalizar na interface)
    evidencia_id   bigint REFERENCES ref.evidencias(id),
    PRIMARY KEY (vinculo_id, categoria_slug)
);

CREATE TABLE ref.canais_corporativos (
    id           bigserial PRIMARY KEY,
    cnpj_basico  text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    tipo         text NOT NULL CHECK (tipo IN ('site','linkedin','instagram','facebook','youtube','telefone','whatsapp','email','contato','fornecedores','carreiras')),
    valor        text NOT NULL,
    fonte_slug   text REFERENCES ref.fontes(slug),
    verificado_em timestamptz,
    confianca    numeric(4,3),
    UNIQUE (cnpj_basico, tipo, valor)
);

CREATE TABLE ref.concorrentes (
    cnpj_basico_ref  text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    cnpj_basico_conc text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    tipo            text NOT NULL CHECK (tipo IN ('direto','indireto','regional','nacional','internacional','emergente','similaridade')),
    similaridade    numeric(5,2),
    justificativa   text NOT NULL,
    confirmado      boolean NOT NULL DEFAULT false,    -- mesmo CNAE, isoladamente, NUNCA confirma
    fontes          jsonb NOT NULL DEFAULT '[]',
    calculado_em    timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (cnpj_basico_ref, cnpj_basico_conc)
);

CREATE TABLE ref.relacoes_societarias (
    cnpj_basico_origem  text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    cnpj_basico_destino text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    tipo        text NOT NULL CHECK (tipo IN ('controladora','controlada','participacao','socio_em_comum','marca')),
    status      text NOT NULL CHECK (status IN ('confirmada','potencial','nao_verificada')),
    evidencia_id bigint REFERENCES ref.evidencias(id),
    PRIMARY KEY (cnpj_basico_origem, cnpj_basico_destino, tipo)
);

-- =============================== DADOS DO CLIENTE (app) ===============================

CREATE TABLE app.roles_permissions (
    papel     text NOT NULL,
    permissao text NOT NULL,
    PRIMARY KEY (papel, permissao)
);

CREATE TABLE app.similar_runs (                 -- Market Expansion
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    entrada     jsonb NOT NULL,
    resultados  jsonb NOT NULL DEFAULT '[]',      -- [{cnpj, similaridade, motivos}]
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.pipelines (
    id      uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id  uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    nome    text NOT NULL,
    etapas  jsonb NOT NULL                          -- [{slug, nome, ordem, probabilidade}]
);

CREATE TABLE app.leads (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    cnpj        text NOT NULL,                      -- estabelecimento
    responsavel uuid REFERENCES app.users(id),
    origem      text,
    criado_em   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (org_id, cnpj)                           -- impede duplicidade por CNPJ (por estabelecimento)
);

CREATE TABLE app.lead_contacts (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    lead_id     uuid NOT NULL REFERENCES app.leads(id) ON DELETE CASCADE,
    nome        text NOT NULL,
    cargo       text,
    email_corporativo text,
    telefone_corporativo text,
    perfil_url  text,
    vinculo_id  uuid                                 -- referência opcional a ref.vinculos_profissionais
);

CREATE TABLE app.opportunities (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    lead_id     uuid NOT NULL REFERENCES app.leads(id) ON DELETE CASCADE,
    pipeline_id uuid REFERENCES app.pipelines(id),
    etapa       text NOT NULL,
    valor       numeric(14,2),
    probabilidade integer CHECK (probabilidade BETWEEN 0 AND 100),
    previsao_fechamento date,
    motivo_perda text,
    responsavel uuid REFERENCES app.users(id),
    criado_em   timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.activities (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    opportunity_id uuid REFERENCES app.opportunities(id) ON DELETE CASCADE,
    lead_id     uuid REFERENCES app.leads(id) ON DELETE CASCADE,
    tipo        text NOT NULL CHECK (tipo IN ('tarefa','lembrete','ligacao','email','reuniao','nota','whatsapp')),
    descricao   text,
    vencimento  timestamptz,
    concluida   boolean NOT NULL DEFAULT false,
    usuario_id  uuid REFERENCES app.users(id),
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.campaigns (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    nome        text NOT NULL,
    canal       text NOT NULL CHECK (canal IN ('email','whatsapp','linkedin','telefone')),
    conteudo    jsonb NOT NULL DEFAULT '{}',
    status      text NOT NULL DEFAULT 'rascunho' CHECK (status IN ('rascunho','aprovada','enviando','pausada','concluida')),
    aprovado_por uuid REFERENCES app.users(id),   -- disparo só com aprovação explícita
    limite_diario integer NOT NULL DEFAULT 50,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.alerts (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    tipo_alvo   text NOT NULL CHECK (tipo_alvo IN ('empresa','segmento','regiao')),
    alvo        jsonb NOT NULL,
    frequencia  text NOT NULL CHECK (frequencia IN ('diaria','semanal','mensal')),
    ativo       boolean NOT NULL DEFAULT true,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.alert_events (
    id          bigserial PRIMARY KEY,
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    alert_id    uuid NOT NULL REFERENCES app.alerts(id) ON DELETE CASCADE,
    titulo      text NOT NULL,
    fonte       text NOT NULL,
    url_original text,
    data_evento date,
    lido        boolean NOT NULL DEFAULT false,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.reports (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    nome        text NOT NULL,
    definicao   jsonb NOT NULL,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.exports (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id     uuid REFERENCES app.users(id),
    formato     text NOT NULL CHECK (formato IN ('csv','xlsx','pdf')),
    origem      text NOT NULL,
    linhas      integer,
    campos_omitidos text[] NOT NULL DEFAULT '{}',  -- campos bloqueados por licença da fonte
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.subscriptions (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    plan_slug   text NOT NULL REFERENCES app.plans(slug),
    provedor    text NOT NULL DEFAULT 'asaas',
    provedor_id text,
    status      text NOT NULL CHECK (status IN ('trial','active','past_due','canceled')),
    inicio      date NOT NULL,
    proxima_cobranca date,
    cupom       text,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.payments (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    subscription_id uuid REFERENCES app.subscriptions(id),
    provedor_id text,
    metodo      text CHECK (metodo IN ('cartao','pix','boleto')),
    valor       numeric(10,2) NOT NULL,
    status      text NOT NULL CHECK (status IN ('pendente','pago','vencido','estornado','cancelado')),
    vencimento  date,
    pago_em     timestamptz,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.coupons (
    codigo      text PRIMARY KEY,
    desconto_percentual integer CHECK (desconto_percentual BETWEEN 1 AND 100),
    validade    date,
    usos_max    integer,
    ativo       boolean NOT NULL DEFAULT true
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['similar_runs','pipelines','leads','lead_contacts','opportunities','activities',
                           'campaigns','alerts','alert_events','reports','exports','subscriptions','payments'] LOOP
    EXECUTE format('ALTER TABLE app.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE app.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format($p$CREATE POLICY tenant_isolation ON app.%I
                     USING (org_id = app.current_org() OR app.is_platform_admin())
                     WITH CHECK (org_id = app.current_org() OR app.is_platform_admin())$p$, t);
  END LOOP;
END $$;
