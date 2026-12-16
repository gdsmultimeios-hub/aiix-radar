-- AIIX RADAR — Migration 0006
-- Interface 100% em português: nomes de planos e descrições exibidas ao usuário.
-- (Os identificadores internos — slugs — continuam iguais para não quebrar integrações.)

UPDATE app.plans SET nome = 'Essencial'    WHERE slug = 'starter'      AND nome = 'Starter';
UPDATE app.plans SET nome = 'Profissional' WHERE slug = 'professional' AND nome = 'Professional';
UPDATE app.plans SET nome = 'Empresarial'  WHERE slug = 'business'     AND nome = 'Business';
UPDATE app.plans SET nome = 'Corporativo'  WHERE slug = 'enterprise'   AND nome = 'Enterprise';

UPDATE app.credit_prices SET descricao = 'Expansão de Mercado (Fase 3)'
 WHERE operacao = 'empresas_semelhantes' AND descricao = 'Market Expansion (Fase 3)';
