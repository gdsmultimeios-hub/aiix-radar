-- AIIX RADAR — Migration 0004: dados de referência, views e papéis de banco

-- ---------------------------------------------------------------
-- Fontes de dados (status de licenciamento/armazenamento/exportação)
-- ---------------------------------------------------------------
INSERT INTO ref.fontes (slug, nome, tipo, url, licenca, pode_armazenar, pode_exportar, pode_redistribuir, observacoes) VALUES
 ('receita_federal','Dados Abertos do CNPJ — Receita Federal','governamental',
  'https://dados.gov.br/dados/conjuntos-dados/cadastro-nacional-da-pessoa-juridica---cnpj',
  'Dados abertos (Lei 12.527/2011, Decreto 8.777/2016)', true, true, true,
  'Não contém faturamento nem número de funcionários. CPF de sócios é mascarado na origem e não é armazenado.'),
 ('brasilapi','BrasilAPI — CNPJ (consulta pontual)','governamental','https://brasilapi.com.br/docs#tag/CNPJ',
  'Projeto aberto que redistribui os dados públicos da RF', true, true, false,
  'Usada para consulta individual em tempo real quando o CNPJ ainda não está na base local.'),
 ('ibge_municipios','Municípios e coordenadas (IBGE, compilado kelvins/municipios-brasileiros, MIT)','governamental',
  'https://github.com/kelvins/municipios-brasileiros','MIT', true, true, true,
  'Centróide do município: geolocalização APROXIMADA.'),
 ('estimativa_porte','Estimativa AIIX por porte cadastral','interna',null,'Metodologia própria', true, true, false,
  'Faixa derivada do porte declarado (ME/EPP/Demais) e limites da LC 123/2006. Confiança baixa.'),
 ('demo','Dados DEMONSTRATIVOS (fictícios)','demo',null,'Somente desenvolvimento', true, false, false,
  'Empresas fictícias para testes. Nunca usar em produção.');

-- ---------------------------------------------------------------
-- Biblioteca de segmentos industriais → prefixos CNAE 2.3 (CONCLA/IBGE)
-- ---------------------------------------------------------------
INSERT INTO ref.segmentos (slug, nome, ordem, observacao, termos) VALUES
 ('metalurgia','Metalurgia',1,null,'{}'),
 ('siderurgia','Siderurgia',2,null,'{}'),
 ('usinagem','Usinagem',3,null,'{}'),
 ('fundicao','Fundição',4,null,'{}'),
 ('caldeiraria','Caldeiraria',5,null,'{}'),
 ('automotiva','Indústria automotiva',6,null,'{}'),
 ('autopecas','Autopeças',7,null,'{}'),
 ('materiais-eletricos','Materiais elétricos',8,null,'{}'),
 ('eletroeletronicos','Eletroeletrônicos',9,null,'{}'),
 ('maquinas-equipamentos','Máquinas e equipamentos',10,null,'{}'),
 ('automacao-industrial','Automação industrial',11,'Não há divisão CNAE exclusiva; usa instrumentos de controle e equipamentos de distribuição/controle de energia.','{automacao}'),
 ('plasticos','Plásticos',12,null,'{}'),
 ('borrachas','Borrachas',13,null,'{}'),
 ('embalagens','Embalagens',14,null,'{}'),
 ('cosmeticos','Cosméticos',15,null,'{}'),
 ('farmaceutica','Farmacêutica',16,null,'{}'),
 ('quimica','Química',17,null,'{}'),
 ('petroquimica','Petroquímica',18,null,'{}'),
 ('alimentos','Alimentos',19,null,'{}'),
 ('bebidas','Bebidas',20,null,'{}'),
 ('textil','Têxtil',21,null,'{}'),
 ('vestuario','Vestuário',22,null,'{}'),
 ('grafica','Gráfica',23,null,'{}'),
 ('papel-celulose','Papel e celulose',24,null,'{}'),
 ('construcao-civil','Construção civil',25,null,'{}'),
 ('materiais-construcao','Materiais de construção',26,null,'{}'),
 ('ceramica','Cerâmica',27,null,'{}'),
 ('vidro','Vidro',28,null,'{}'),
 ('moveis','Móveis',29,null,'{}'),
 ('madeira','Madeira',30,null,'{}'),
 ('agronegocio','Agronegócio',31,null,'{}'),
 ('agroindustria','Agroindústria',32,null,'{}'),
 ('equipamentos-medicos','Equipamentos médicos',33,null,'{}'),
 ('energia','Energia',34,null,'{}'),
 ('mineracao','Mineração',35,null,'{}'),
 ('equipamentos-seguranca','Equipamentos de segurança',36,null,'{}'),
 ('componentes-industriais','Componentes industriais',37,'Agrupamento AIIX: válvulas, compressores, transmissão, trefilados.','{}'),
 ('aeroespacial','Indústria aeroespacial',38,null,'{}'),
 ('impressao-3d','Impressão 3D e manufatura aditiva',39,'Não existe CNAE específico. Busca complementar por termos na razão social/nome fantasia; resultados devem ser validados.','{"impressao 3d","3d print","manufatura aditiva","additive"}');

INSERT INTO ref.segmento_cnaes (segmento_slug, prefixo, nivel) VALUES
 ('metalurgia','24','divisao'), ('metalurgia','25','divisao'),
 ('siderurgia','241','grupo'), ('siderurgia','242','grupo'), ('siderurgia','243','grupo'),
 ('usinagem','2539','classe'),
 ('fundicao','245','grupo'),
 ('caldeiraria','2513','classe'), ('caldeiraria','252','grupo'),
 ('automotiva','291','grupo'), ('automotiva','292','grupo'), ('automotiva','293','grupo'),
 ('autopecas','294','grupo'), ('autopecas','295','grupo'),
 ('materiais-eletricos','27','divisao'),
 ('eletroeletronicos','26','divisao'), ('eletroeletronicos','275','grupo'),
 ('maquinas-equipamentos','28','divisao'),
 ('automacao-industrial','2651','classe'), ('automacao-industrial','2732','classe'),
 ('plasticos','222','grupo'),
 ('borrachas','221','grupo'),
 ('embalagens','1731','classe'), ('embalagens','1732','classe'), ('embalagens','1733','classe'),
 ('embalagens','2222','classe'), ('embalagens','2312','classe'), ('embalagens','2591','classe'),
 ('cosmeticos','2063','classe'),
 ('farmaceutica','21','divisao'),
 ('quimica','20','divisao'),
 ('petroquimica','192','grupo'), ('petroquimica','2021','classe'), ('petroquimica','203','grupo'),
 ('alimentos','10','divisao'),
 ('bebidas','11','divisao'),
 ('textil','13','divisao'),
 ('vestuario','14','divisao'),
 ('grafica','181','grupo'), ('grafica','182','grupo'),
 ('papel-celulose','17','divisao'),
 ('construcao-civil','41','divisao'), ('construcao-civil','42','divisao'), ('construcao-civil','43','divisao'),
 ('materiais-construcao','232','grupo'), ('materiais-construcao','233','grupo'), ('materiais-construcao','2342','classe'), ('materiais-construcao','2512','classe'),
 ('ceramica','234','grupo'),
 ('vidro','231','grupo'),
 ('moveis','31','divisao'),
 ('madeira','16','divisao'),
 ('agronegocio','01','divisao'), ('agronegocio','02','divisao'), ('agronegocio','03','divisao'),
 ('agroindustria','101','grupo'), ('agroindustria','103','grupo'), ('agroindustria','104','grupo'),
 ('agroindustria','105','grupo'), ('agroindustria','106','grupo'), ('agroindustria','107','grupo'),
 ('agroindustria','108','grupo'), ('agroindustria','1931','classe'),
 ('equipamentos-medicos','266','grupo'), ('equipamentos-medicos','325','grupo'),
 ('energia','35','divisao'),
 ('mineracao','05','divisao'), ('mineracao','06','divisao'), ('mineracao','07','divisao'),
 ('mineracao','08','divisao'), ('mineracao','09','divisao'),
 ('equipamentos-seguranca','3292','classe'),
 ('componentes-industriais','2813','classe'), ('componentes-industriais','2814','classe'),
 ('componentes-industriais','2815','classe'), ('componentes-industriais','2592','classe'),
 ('aeroespacial','304','grupo');

-- ---------------------------------------------------------------
-- Faturamento: confirmado (quando houver fonte) ou estimado por faixa do porte cadastral.
-- NUNCA usa capital social como faturamento.
-- ---------------------------------------------------------------
CREATE OR REPLACE VIEW ref.v_faturamento AS
SELECT e.cnpj_basico,
       coalesce(f.classificacao,
         CASE WHEN e.opcao_mei OR e.porte IN ('01','03','05') THEN 'estimado' ELSE 'nao_identificado' END) AS classificacao,
       coalesce(f.faturamento_min,
         CASE WHEN e.opcao_mei THEN 0
              WHEN e.porte = '01' THEN 0
              WHEN e.porte = '03' THEN 360000
              WHEN e.porte = '05' THEN 4800000 END) AS faturamento_min,
       coalesce(f.faturamento_max,
         CASE WHEN e.opcao_mei THEN 81000
              WHEN e.porte = '01' THEN 360000
              WHEN e.porte = '03' THEN 4800000 END) AS faturamento_max,   -- NULL = sem limite superior conhecido
       f.faturamento_valor,
       coalesce(f.metodo, CASE WHEN e.opcao_mei OR e.porte IN ('01','03','05') THEN 'faixa_porte_cadastral' END) AS metodo,
       coalesce(f.fonte_slug, CASE WHEN e.opcao_mei OR e.porte IN ('01','03','05') THEN 'estimativa_porte' END) AS fonte_slug,
       coalesce(f.confianca, CASE WHEN e.opcao_mei OR e.porte IN ('01','03','05') THEN 0.35 END) AS confianca,
       f.ano_referencia
FROM ref.empresas e
LEFT JOIN LATERAL (
    SELECT * FROM ref.financeiro x WHERE x.cnpj_basico = e.cnpj_basico
    ORDER BY (x.classificacao = 'confirmado') DESC, x.ano_referencia DESC NULLS LAST LIMIT 1
) f ON true;

-- ---------------------------------------------------------------
-- Planos sugeridos (editáveis no painel GDS) e custo de créditos
-- ---------------------------------------------------------------
INSERT INTO app.plans (slug, nome, preco_mensal, max_usuarios, creditos_mensais, modulos, ordem) VALUES
 ('starter','Starter',97,1,100,'{company_radar,geo_radar,listas,crm_basico,people_radar_limitado,buyer_radar_limitado}',1),
 ('professional','Professional',297,3,500,'{company_radar,geo_radar,listas,financial_radar,people_radar,buyer_radar,competitor_radar,agent,crm,exportacoes}',2),
 ('business','Business',597,10,2000,'{company_radar,geo_radar,listas,financial_radar,people_radar,buyer_radar,competitor_radar,agent,crm,exportacoes,market_expansion,alertas,analytics,integracoes,equipes}',3),
 ('enterprise','Enterprise',1497,30,6000,'{*}',4);

INSERT INTO app.credit_prices (operacao, creditos, descricao) VALUES
 ('consulta_cadastral_online',1,'Consulta de CNPJ em fonte online (não cobra novamente se já consultado nos últimos 30 dias)'),
 ('consulta_cadastral_local',0,'Consulta de CNPJ na base local da Receita Federal'),
 ('busca_avancada',0,'Busca avançada na base local'),
 ('geo_radar',0,'Busca por raio na base local'),
 ('enriquecimento',2,'Enriquecimento empresarial (Fase 2)'),
 ('pesquisa_decisores',3,'Pesquisa de decisores (Fase 2)'),
 ('pesquisa_compradores',3,'Pesquisa de compradores (Fase 2)'),
 ('pesquisa_concorrentes',2,'Pesquisa de concorrentes (Fase 3)'),
 ('empresas_semelhantes',2,'Market Expansion (Fase 3)'),
 ('analise_ia',1,'Análise por IA'),
 ('geocodificacao',1,'Geocodificação precisa por endereço'),
 ('exportacao',0,'Exportação de lista (CSV/Excel) com campos autorizados'),
 ('exportacao_especial',5,'Exportações especiais');

INSERT INTO app.roles_permissions (papel, permissao) VALUES
 ('owner','*'),
 ('admin','listas.*'),('admin','pesquisas.*'),('admin','usuarios.gerenciar'),('admin','integracoes.gerenciar'),
 ('membro','listas.*'),('membro','pesquisas.*'),
 ('leitor','listas.ler'),('leitor','pesquisas.executar');

-- ---------------------------------------------------------------
-- Papéis de banco. A senha do aiix_app é definida na implantação (ALTER ROLE ... PASSWORD).
-- ---------------------------------------------------------------
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'aiix_app') THEN
    CREATE ROLE aiix_app LOGIN NOSUPERUSER NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'aiix_etl') THEN
    CREATE ROLE aiix_etl LOGIN NOSUPERUSER;
  END IF;
END $$;

GRANT USAGE ON SCHEMA ref, app TO aiix_app, aiix_etl;
GRANT SELECT ON ALL TABLES IN SCHEMA ref TO aiix_app;
GRANT INSERT, UPDATE ON ref.evidencias, ref.financeiro, ref.empresas, ref.estabelecimentos,
      ref.estabelecimento_cnaes, ref.socios, ref.dataset_versions, ref.cnaes, ref.naturezas_juridicas,
      ref.qualificacoes TO aiix_app;                                          -- cache de consultas online
GRANT DELETE ON ref.estabelecimento_cnaes, ref.socios TO aiix_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA app TO aiix_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA app, ref TO aiix_app;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA ref TO aiix_etl;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA ref TO aiix_etl;
GRANT EXECUTE ON FUNCTION ref.f_unaccent(text) TO aiix_app, aiix_etl;
