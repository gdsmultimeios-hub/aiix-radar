# AIIX RADAR — O que está pronto e o que está pendente

Situação ao fim do incremento 1 (Fase 1). "Pronto" = implementado, com comportamento real e coberto por teste automatizado ou verificado no navegador.

## Pronto (Fase 1)
| Recurso | Observações |
|---|---|
| Identidade visual, tema claro/escuro, menu retrátil, responsivo, tutorial de 1º acesso | Paleta do escopo; acessibilidade básica (rótulos ARIA, foco visível, redução de movimento) |
| Landing page comercial | Seções do item 36; sem depoimentos ou números fictícios; formulário de contato/demonstração gravando no banco |
| Cadastro, login, logout, recuperação de senha, MFA TOTP, sessões revogáveis, bloqueio por tentativas | Sem SMTP, a recuperação só funciona em desenvolvimento |
| Multi-tenancy com RLS e RBAC | Testado: outra organização e conexão sem contexto não veem dados |
| Dashboard com indicadores reais | Indicadores de módulos futuros aparecem como "Fase N", nunca com números inventados |
| Radar de Empresas | Filtros cadastrais, CNAE (múltiplos, prefixo, secundários), 39 segmentos industriais, localização (UF, município, bairro, CEP), capital social, faixas de faturamento com confiabilidade, canais cadastrais, ordenação, paginação, busca em lote, modelos salvos |
| Radar Geográfico | Origem por cidade, CNPJ, coordenadas, clique no mapa ou localização do navegador; raios de 5 a 1.000 km e personalizado; distância mínima; círculo, clusters, mapa de calor, polos |
| Radar Financeiro (básico) | 11 faixas do escopo + valores personalizados; classificação confirmado/estimado/não identificado |
| Ficha 360° | Dados RF, financeiro, localização, atividades, sócios, matriz/filiais/participações, pesquisa direcionada (Google/LinkedIn), status de cada aba, relatório para impressão/PDF, reportar erro |
| Consulta de CNPJ em fonte real | Base local RF + BrasilAPI on-line com cache, evidência e cobrança de 1 crédito sem repetição por 30 dias |
| Listas comerciais e exportação CSV/Excel | Só campos autorizados; demonstrativos bloqueados |
| Interpretador de comandos (Painel) | Por regras, sem LLM; mostra o que entendeu e o que não pode atender |
| **Agente AIIX com IA (Fase 2)** | Com `LLM_PROVIDER=anthropic` e `LLM_API_KEY`: pedidos livres viram filtros (conferidos pelo backend) e a Ficha 360° ganha o resumo executivo (1 crédito por empresa a cada 30 dias, guardado por organização). Sem chave ou se a IA falhar, volta ao interpretador por regras |
| Créditos | Razão contábil, preços por operação editáveis, saldo, bloqueio por saldo |
| Painel GDS básico | Visão geral (orgs, status, MRR/ARR contratado, consumo), clientes (status, plano, créditos com justificativa), planos editáveis, preços de créditos, integrações, auditoria, LGPD |
| ETL Receita Federal | Validação, sha256, versões, deduplicação, upsert, geolocalização por município, auditoria; testado com arquivos no layout oficial |
| LGPD | Minimização, canal do titular, correções, auditoria, minutas de política e termos |

## Pendente: depende de credenciais, contratos ou próxima fase
| Recurso | Depende de | Fase |
|---|---|---|
| Geolocalização precisa (endereço/CEP) e distância rodoviária | Contrato com geocodificador (ex.: Google Geocoding, HERE, Mapbox, ou Nominatim próprio) → `GEOCODER_PROVIDER`/`GEOCODER_API_KEY` | 2 |
| Decisores (recomendação por produto vendido) | Depende do Radar de Pessoas e Compradores | 2 |
| Radar de Pessoas e Radar de Compradores | API/parceria oficial (LinkedIn Marketing/Sales Navigator, provedores licenciados de contatos B2B). Sem scraping | 2 |
| Radar Social (site, redes, telefone) | Google Places API e APIs oficiais das redes | 2 |
| Faturamento confirmado e número de funcionários | Provedor licenciado de dados empresariais e/ou ingestão das demonstrações da CVM | 2 |
| Pontuação AIIX | Fase 2 (precisa de decisores, compradores e canais para os pesos do item 20) | 2 |
| Radar de Concorrentes, comparador, Expansão de Mercado, Radar de Grupos (grafo), Organograma | Desenvolvimento | 3 |
| CRM Kanban, Campanhas, Alertas, Analytics, gestão de equipes e convites | Desenvolvimento (modelo de dados já existe) | 4 |
| Assinaturas, Pix/cartão, cupons, inadimplência, compra de créditos | Conta Asaas → `ASAAS_API_KEY` | 5 |
| E-mails transacionais | SMTP → `SMTP_*` | 5 (pode antecipar) |
| Redis (filas, workers, rate limit distribuído) | Infra → `REDIS_URL` | 5 |
| Criptografia de segredos com KMS, WAF, backups/DR, monitoramento, CI/CD de deploy | Infra de produção | 5 |
| Revisão jurídica (LIA, política, termos) | Jurídico/DPO Grupo GDS | antes do lançamento |

## Limitações conhecidas
- Sem geocodificador, todas as empresas de um município ficam no mesmo ponto; o raio é calculado a partir do centro do município.
- O "porte Demais" significa apenas que a empresa não se declarou ME/EPP; a faixa "acima de R$ 4,8 milhões" é uma estimativa de baixa confiança.
- O rate limit em memória não é compartilhado entre múltiplas instâncias da API.
- Token de sessão guardado no `localStorage` (MVP). Para produção, recomenda-se migrar para cookie `HttpOnly` + `SameSite`.
