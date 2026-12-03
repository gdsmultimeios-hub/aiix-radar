-- AIIX RADAR — Migration 0005: contatos comerciais e pedidos de demonstração vindos da landing page
CREATE TABLE app.sales_contacts (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nome        text NOT NULL,
    email       text NOT NULL,
    empresa     text,
    telefone    text,
    interesse   text NOT NULL CHECK (interesse IN ('demonstracao','contato','enterprise')),
    mensagem    text,
    consentimento boolean NOT NULL,
    status      text NOT NULL DEFAULT 'novo',
    criado_em   timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE app.sales_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.sales_contacts FORCE ROW LEVEL SECURITY;
CREATE POLICY sales_admin ON app.sales_contacts USING (app.is_platform_admin()) WITH CHECK (app.is_platform_admin());
GRANT SELECT, INSERT, UPDATE ON app.sales_contacts TO aiix_app;
