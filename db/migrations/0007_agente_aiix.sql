-- AIIX RADAR — Migration 0007 (Fase 2: Agente AIIX)
-- Resumos executivos gerados por IA, guardados por organização para não cobrar nem chamar a IA de novo
-- enquanto o resumo estiver válido (30 dias).

CREATE TABLE app.resumos_ia (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      uuid NOT NULL REFERENCES app.organizations(id) ON DELETE CASCADE,
    user_id     uuid REFERENCES app.users(id),
    cnpj        text NOT NULL,
    conteudo    jsonb NOT NULL,
    modelo      text NOT NULL,
    criado_em   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX resumos_ia_org_cnpj ON app.resumos_ia (org_id, cnpj, criado_em DESC);

ALTER TABLE app.resumos_ia ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.resumos_ia FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON app.resumos_ia
  USING (org_id = app.current_org() OR app.is_platform_admin())
  WITH CHECK (org_id = app.current_org() OR app.is_platform_admin());

DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'aiix_app') THEN
    GRANT SELECT, INSERT, DELETE ON app.resumos_ia TO aiix_app;
  END IF;
END $$;

UPDATE app.credit_prices SET descricao = 'Resumo executivo de empresa por IA (Agente AIIX)' WHERE operacao = 'analise_ia';
