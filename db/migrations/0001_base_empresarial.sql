-- AIIX RADAR — Migration 0001
-- Base empresarial COMPARTILHADA (schema "ref"): dados públicos/licenciados, iguais para todos os clientes.
-- Dados privados de cada cliente ficam no schema "app" (migration 0002) com Row Level Security.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS ref;

-- unaccent() não é IMMUTABLE; wrapper imutável para índices de busca textual
CREATE OR REPLACE FUNCTION ref.f_unaccent(text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT AS
$$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$;

-- ---------------------------------------------------------------
-- Controle de versões das cargas (ETL) — período de referência da base
-- ---------------------------------------------------------------
CREATE TABLE ref.dataset_versions (
    id              bigserial PRIMARY KEY,
    fonte           text NOT NULL,                 -- 'receita_federal_cnpj', 'ibge_municipios', 'demo'
    referencia      text NOT NULL,                 -- ex.: '2026-11' (pasta mensal da RF)
    status          text NOT NULL DEFAULT 'running' CHECK (status IN ('running','success','failed')),
    arquivos        jsonb NOT NULL DEFAULT '[]',   -- nome, tamanho, sha256, linhas, erros
    linhas_lidas    bigint NOT NULL DEFAULT 0,
    linhas_gravadas bigint NOT NULL DEFAULT 0,
    erros           bigint NOT NULL DEFAULT 0,
    iniciado_em     timestamptz NOT NULL DEFAULT now(),
    finalizado_em   timestamptz,
    log             text
);

-- ---------------------------------------------------------------
-- Tabelas de domínio da Receita Federal / IBGE / CONCLA
-- ---------------------------------------------------------------
CREATE TABLE ref.cnaes (
    codigo    text PRIMARY KEY,          -- 7 dígitos, ex.: '2539001'
    descricao text NOT NULL
);
CREATE INDEX cnaes_desc_trgm ON ref.cnaes USING gin (ref.f_unaccent(lower(descricao)) gin_trgm_ops);

CREATE TABLE ref.naturezas_juridicas (codigo text PRIMARY KEY, descricao text NOT NULL);
CREATE TABLE ref.qualificacoes      (codigo text PRIMARY KEY, descricao text NOT NULL);
CREATE TABLE ref.motivos_situacao   (codigo text PRIMARY KEY, descricao text NOT NULL);
CREATE TABLE ref.paises             (codigo text PRIMARY KEY, descricao text NOT NULL);

CREATE TABLE ref.estados (
    codigo_uf integer PRIMARY KEY,
    uf        char(2) UNIQUE NOT NULL,
    nome      text NOT NULL,
    regiao    text NOT NULL,
    centroide geography(Point,4326)
);

-- Municípios: a RF usa o código TOM/SIAFI; o IBGE usa outro código. Guardamos os dois.
CREATE TABLE ref.municipios (
    codigo_ibge integer PRIMARY KEY,
    codigo_siafi text UNIQUE,            -- código usado nos arquivos da Receita Federal
    nome        text NOT NULL,
    uf          char(2) NOT NULL REFERENCES ref.estados(uf),
    capital     boolean NOT NULL DEFAULT false,
    centroide   geography(Point,4326) NOT NULL
);
CREATE INDEX municipios_nome_trgm ON ref.municipios USING gin (ref.f_unaccent(lower(nome)) gin_trgm_ops);
CREATE INDEX municipios_centroide ON ref.municipios USING gist (centroide);

-- ---------------------------------------------------------------
-- Empresas (raiz do CNPJ, 8 caracteres) e Estabelecimentos (CNPJ completo, 14 caracteres)
-- CNPJ armazenado como TEXTO: suporta o formato numérico e o alfanumérico (IN RFB 2.229/2024).
-- ---------------------------------------------------------------
CREATE TABLE ref.empresas (
    cnpj_basico        text PRIMARY KEY CHECK (cnpj_basico ~ '^[0-9A-Z]{8}$'),
    razao_social       text NOT NULL,
    natureza_juridica  text REFERENCES ref.naturezas_juridicas(codigo) DEFERRABLE INITIALLY DEFERRED,
    qualificacao_resp  text,
    capital_social     numeric(18,2),
    porte              text,          -- '00' não informado, '01' ME, '03' EPP, '05' demais
    ente_federativo    text,
    opcao_simples      boolean,
    data_opcao_simples date,
    data_exclusao_simples date,
    opcao_mei          boolean,
    dataset            text NOT NULL DEFAULT 'receita_federal' CHECK (dataset IN ('receita_federal','demo')),
    dataset_version_id bigint REFERENCES ref.dataset_versions(id),
    atualizado_em      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX empresas_razao_trgm ON ref.empresas USING gin (ref.f_unaccent(lower(razao_social)) gin_trgm_ops);
CREATE INDEX empresas_porte ON ref.empresas (porte);
CREATE INDEX empresas_capital ON ref.empresas (capital_social);

CREATE TABLE ref.estabelecimentos (
    cnpj               text PRIMARY KEY CHECK (cnpj ~ '^[0-9A-Z]{12}[0-9]{2}$'),
    cnpj_basico        text NOT NULL REFERENCES ref.empresas(cnpj_basico) DEFERRABLE INITIALLY DEFERRED,
    cnpj_ordem         text NOT NULL,
    cnpj_dv            text NOT NULL,
    matriz             boolean NOT NULL,          -- identificador matriz/filial (1=matriz)
    nome_fantasia      text,
    situacao_cadastral text,                      -- 01 nula, 02 ativa, 03 suspensa, 04 inapta, 08 baixada
    data_situacao      date,
    motivo_situacao    text,
    cidade_exterior    text,
    pais               text,
    data_inicio        date,
    cnae_principal     text,
    tipo_logradouro    text,
    logradouro         text,
    numero             text,
    complemento        text,
    bairro             text,
    cep                text,
    uf                 char(2),
    municipio_siafi    text,
    codigo_ibge        integer REFERENCES ref.municipios(codigo_ibge),
    ddd1 text, telefone1 text, ddd2 text, telefone2 text,   -- telefones comerciais publicados no CNPJ
    email              text,                               -- e-mail informado no CNPJ (exibição controlada)
    situacao_especial  text,
    data_situacao_especial date,
    -- Geolocalização com indicação de precisão
    geo                geography(Point,4326),
    geo_precisao       text CHECK (geo_precisao IN ('endereco','cep','municipio')),
    geo_fonte          text,
    dataset            text NOT NULL DEFAULT 'receita_federal' CHECK (dataset IN ('receita_federal','demo')),
    dataset_version_id bigint REFERENCES ref.dataset_versions(id),
    atualizado_em      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX estab_basico       ON ref.estabelecimentos (cnpj_basico);
CREATE INDEX estab_cnae_pattern ON ref.estabelecimentos (cnae_principal text_pattern_ops);
CREATE INDEX estab_uf_mun       ON ref.estabelecimentos (uf, codigo_ibge);
CREATE INDEX estab_situacao     ON ref.estabelecimentos (situacao_cadastral);
CREATE INDEX estab_cep          ON ref.estabelecimentos (cep);
CREATE INDEX estab_inicio       ON ref.estabelecimentos (data_inicio);
CREATE INDEX estab_geo          ON ref.estabelecimentos USING gist (geo);
CREATE INDEX estab_fantasia_trgm ON ref.estabelecimentos USING gin (ref.f_unaccent(lower(coalesce(nome_fantasia,''))) gin_trgm_ops);

-- CNAEs (principal + secundários) normalizados para filtro por múltiplos CNAEs com prefixo
CREATE TABLE ref.estabelecimento_cnaes (
    cnpj      text NOT NULL REFERENCES ref.estabelecimentos(cnpj) ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED,
    cnae      text NOT NULL,
    principal boolean NOT NULL,
    PRIMARY KEY (cnpj, cnae)
);
CREATE INDEX estab_cnaes_cnae ON ref.estabelecimento_cnaes (cnae text_pattern_ops);

-- Sócios: a RF já mascara o CPF; por minimização (LGPD) NÃO armazenamos CPF/representante legal.
CREATE TABLE ref.socios (
    id                 bigserial PRIMARY KEY,
    cnpj_basico        text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED,
    tipo               text NOT NULL,        -- 1 PJ, 2 PF, 3 estrangeiro
    nome               text NOT NULL,
    cnpj_socio_pj      text,                 -- apenas quando o sócio é pessoa jurídica (dado empresarial)
    qualificacao       text,
    data_entrada       date,
    pais               text,
    faixa_etaria       text,
    dataset            text NOT NULL DEFAULT 'receita_federal',
    dataset_version_id bigint REFERENCES ref.dataset_versions(id)
);
CREATE INDEX socios_basico ON ref.socios (cnpj_basico);
CREATE INDEX socios_nome_trgm ON ref.socios USING gin (ref.f_unaccent(lower(nome)) gin_trgm_ops);
CREATE INDEX socios_pj ON ref.socios (cnpj_socio_pj) WHERE cnpj_socio_pj IS NOT NULL;

-- ---------------------------------------------------------------
-- Segmentação industrial (biblioteca vinculada à CNAE 2.3 oficial)
-- ---------------------------------------------------------------
CREATE TABLE ref.segmentos (
    slug       text PRIMARY KEY,
    nome       text NOT NULL,
    descricao  text,
    observacao text,                 -- ex.: "não há CNAE específico; busca complementar por termos"
    termos     text[] NOT NULL DEFAULT '{}',
    ordem      integer NOT NULL DEFAULT 0
);
CREATE TABLE ref.segmento_cnaes (
    segmento_slug text NOT NULL REFERENCES ref.segmentos(slug) ON DELETE CASCADE,
    prefixo       text NOT NULL CHECK (prefixo ~ '^[0-9]{2,7}$'),  -- divisão(2), grupo(3), classe(4), subclasse(7)
    nivel         text NOT NULL CHECK (nivel IN ('divisao','grupo','classe','subclasse')),
    PRIMARY KEY (segmento_slug, prefixo)
);

-- ---------------------------------------------------------------
-- Rastreabilidade: fontes e evidências de cada informação enriquecida
-- ---------------------------------------------------------------
CREATE TABLE ref.fontes (
    slug              text PRIMARY KEY,           -- 'receita_federal', 'brasilapi', 'cvm', 'demo'...
    nome              text NOT NULL,
    tipo              text NOT NULL CHECK (tipo IN ('governamental','licenciada','digital','interna','demo')),
    url               text,
    licenca           text,
    pode_armazenar    boolean NOT NULL DEFAULT true,
    pode_exportar     boolean NOT NULL DEFAULT true,
    pode_redistribuir boolean NOT NULL DEFAULT false,
    observacoes       text
);

CREATE TABLE ref.evidencias (
    id               bigserial PRIMARY KEY,
    entidade         text NOT NULL,    -- 'estabelecimento','empresa','profissional','vinculo','financeiro','concorrente'...
    entidade_id      text NOT NULL,
    campo            text NOT NULL,
    valor            jsonb,
    fonte_slug       text NOT NULL REFERENCES ref.fontes(slug),
    url_origem       text,
    tipo_informacao  text NOT NULL CHECK (tipo_informacao IN ('confirmada','fonte_identificada','estimada','nao_localizada','conflitante')),
    confianca        numeric(4,3) CHECK (confianca BETWEEN 0 AND 1),
    coletado_em      timestamptz NOT NULL DEFAULT now(),
    data_referencia  date,
    verificado_em    timestamptz,
    pode_armazenar   boolean NOT NULL DEFAULT true,
    pode_exportar    boolean NOT NULL DEFAULT true
);
CREATE INDEX evidencias_entidade ON ref.evidencias (entidade, entidade_id, campo);

-- Informações financeiras: SEMPRE com classificação confirmada/estimada e intervalo
CREATE TABLE ref.financeiro (
    id               bigserial PRIMARY KEY,
    cnpj_basico      text NOT NULL REFERENCES ref.empresas(cnpj_basico) ON DELETE CASCADE,
    ano_referencia   integer,
    faturamento_min  numeric(18,2),
    faturamento_max  numeric(18,2),
    faturamento_valor numeric(18,2),
    funcionarios_min integer,
    funcionarios_max integer,
    classificacao    text NOT NULL CHECK (classificacao IN ('confirmado','estimado','nao_identificado')),
    metodo           text NOT NULL,             -- 'demonstracao_publica_cvm','base_licenciada','faixa_porte_cadastral',...
    fonte_slug       text NOT NULL REFERENCES ref.fontes(slug),
    confianca        numeric(4,3),
    coletado_em      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX financeiro_basico ON ref.financeiro (cnpj_basico);
