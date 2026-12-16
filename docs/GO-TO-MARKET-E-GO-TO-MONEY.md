# AIIX RADAR — Go to Market e Go to Money

*By Grupo GDS · dezembro de 2026 · versão 0.1*

> Todos os números financeiros abaixo são **premissas para decisão**, não fatos. Eles devem ser recalibrados com os pilotos.

---

## 1. Diagnóstico AIIX (resumo)

| | |
|---|---|
| **Cliente** | PMEs B2B (10 a 200 funcionários) que vendem para a indústria: fornecedores industriais, distribuidores, representantes comerciais, consultorias, agências de marketing industrial e softwares B2B regionais. |
| **Problema** | Montar listas de prospecção territoriais e qualificadas consome horas por semana do gestor/SDR e gera listas incompletas, sem critério de região e com dados de origem duvidosa. |
| **Resultado desejado (KPI)** | Reduzir em pelo menos 70% o tempo para montar uma lista de 100 empresas qualificadas num território, e aumentar a taxa de reuniões por lista abordada. |
| **Onde a IA gera valor** | Traduzir o pedido do vendedor em filtros (Fase 1 por regras, Fase 2 com LLM), recomendar decisores por produto vendido e resumir cada empresa. O núcleo de valor da Fase 1 é **dado oficial + geografia**, não IA. |
| **Concorrência** | Mercado concorrido: Econodata, Speedio, Leads2b, Casa dos Dados, CNPJá, EmpresAqui, Apollo.io e LinkedIn Sales Navigator, entre outros. Preços dos concorrentes **precisam ser levantados** na validação (não foram confirmados nesta versão). |

### AIIX Opportunity Score: **76/100**

| Critério | Peso | Nota | Motivo |
|---|---|---|---|
| Dor do cliente | 20 | 16 | Prospecção é dor recorrente e reconhecida em vendas B2B |
| Impacto financeiro | 20 | 14 | Afeta o topo do funil; impacto direto, mas difícil de atribuir |
| Frequência | 10 | 8 | Uso semanal por SDRs e gestores |
| Facilidade de implementação | 15 | 10 | Fase 1 pronta; Fase 2 depende de fontes licenciadas e contratos |
| Potencial de escala | 15 | 13 | SaaS nacional, base pública reaproveitável por todos os clientes |
| Disposição para pagar | 10 | 6 | Existe, mas o mercado tem muitas alternativas baratas de "lista de CNPJ" |
| Receita recorrente | 10 | 9 | Assinatura mensal + créditos |

**O que mais pesou:** dor e escala altas; a nota cai na disposição a pagar porque a Fase 1, sozinha, compete com ferramentas baratas de consulta de CNPJ. O valor que justifica o ticket vem do recorte industrial + raio + decisores (Fase 2).

### AIIX Product Score: **74/100**
Problema relevante 11/12,5 · Mercado 10/12,5 · Disposição de pagamento 7/12,5 · ROI 9/12,5 · Facilidade de implantação 10/12,5 · Recorrência 11/12,5 · Escalabilidade 10/12,5 · Diferenciação 6/12,5.

**Classificação de produtização:** Produto AIIX, com caminho claro para Plataforma AIIX (base compartilhada + API Corporativa).

### Recomendação: **VALIDAR PRIMEIRO**
O MVP (Fase 1) já está construído e funcional. Antes de investir nas Fases 2 a 5, colocar em 10 pilotos e responder: *"o cliente realmente pagaria por isso?"*. Se a resposta for sim para ao menos 3 dos 10, avançar para a Fase 2 priorizando decisores e compradores (onde está a disposição a pagar).

---

## 2. Go to Market

### 2.1 ICP e personas
**ICP prioritário (lançamento):** empresas de 10 a 200 funcionários, faturamento de R$ 2 milhões a R$ 100 milhões, que vendem produtos ou serviços **para indústrias** e têm ao menos 1 pessoa dedicada a vendas/prospecção.

| Persona | Dor | O que ela compra |
|---|---|---|
| Dono / diretor comercial de PME industrial | "Meus vendedores não sabem quem abordar fora da carteira atual." | Mapa do mercado na região + listas prontas |
| Gestor de vendas / SDR | "Perco a manhã montando planilha." | Lista em minutos, exportável |
| Representante comercial autônomo | "Preciso cobrir meu território com eficiência." | Radar Geográfico por raio + listas por rota |
| Consultor / agência de marketing industrial | "Preciso de inteligência de mercado para propostas." | Contagens por segmento/região, fichas e relatórios |

### 2.2 Segmento e território de entrada
Fornecedores da indústria no **estado de São Paulo** (Grande SP, Alphaville/Barueri, Campinas, Sorocaba, ABC, Vale do Paraíba): maior densidade industrial do país, o que maximiza o valor da busca por raio e reduz o custo de visita para os pilotos.

### 2.3 Posicionamento
> **Para** empresas que vendem para a indústria, **o AIIX RADAR é** a plataforma de prospecção por território **que** encontra as indústrias certas num raio de quilômetros, com dados oficiais e fonte em cada informação. **Diferente de** listas genéricas de CNPJ, **nós** combinamos biblioteca industrial por CNAE, inteligência geográfica e transparência de confiabilidade, a um preço acessível a PMEs.

Mensagem central: **"Sua próxima oportunidade de negócio está no radar."**

### 2.4 Proposta de valor e argumento comercial
- Lista de 100 indústrias qualificadas num raio em minutos, não em horas.
- Dado oficial (Receita Federal), com fonte, data e nível de confiança: nada de caixa-preta.
- Recorte industrial pronto (39 segmentos mapeados para CNAE).
- Exporta para Excel e (Fase 4) leva direto ao CRM.

Venda baseada no **resultado**: "quantas reuniões a mais sua equipe faz quando para de montar planilha?"

### 2.5 Pitch de 30 segundos
"Sua equipe perde horas montando listas de empresas para prospectar. O AIIX RADAR, do Grupo GDS, encontra em minutos todas as indústrias do seu segmento-alvo num raio de quilômetros da sua base, com dados oficiais da Receita Federal e a fonte de cada informação. Você filtra por porte, faturamento estimado e região, salva a lista e exporta. Quer ver as metalúrgicas num raio de 100 km da sua empresa agora?"

### 2.6 Pitch de 2 minutos
1. **Contexto (20 s):** "Quem vende para indústria sabe: o difícil não é vender, é saber quem abordar."
2. **Dor (20 s):** "Hoje isso é feito em buscador, planilha e indicação. Demora, deixa empresas de fora e ninguém sabe de onde veio o dado."
3. **Demonstração (50 s):** abrir o Radar Geográfico ao vivo com a cidade do cliente, raio de 100 km, segmento dele; mostrar mapa, polos, ficha 360° e exportação.
4. **Diferenciais (20 s):** recorte industrial, raio real, fonte e confiança em cada campo, LGPD.
5. **Fechamento (10 s):** "Começa grátis. Se em 14 dias sua equipe não montar listas mais rápido, você não paga nada."

### 2.7 Objeções e respostas
| Objeção | Resposta |
|---|---|
| "Já uso [Econodata/Speedio/Casa dos Dados]." | "Ótimo, então você já valoriza dado. Compare lado a lado uma busca por raio no seu segmento industrial e veja qual lista é mais útil para o seu território." |
| "Os dados de CNPJ são públicos, por que pagar?" | "Os dados são públicos; o trabalho de cruzar, georreferenciar, classificar por segmento e manter atualizado todo mês não é. Você paga pelo tempo da sua equipe." |
| "Não tem o telefone do decisor." | "Na Fase 1 trazemos os canais cadastrais e os sócios; decisores e compradores por fontes autorizadas estão no roadmap. Pilotos têm preço de fundador e influenciam a prioridade." |
| "O faturamento é estimado." | "E dizemos isso em cada empresa. Preferimos mostrar uma faixa honesta a inventar um número." |
| "Tenho receio com LGPD." | "Priorizamos dados empresariais, não guardamos CPF nem contatos pessoais, e temos canal do titular e auditoria." |
| "Está caro." | "Quanto custa uma hora do seu vendedor? Se a plataforma economizar 2 horas por mês, o Essencial já se paga." |

### 2.8 Canais de aquisição (em ordem de prioridade)
1. **Rede e carteira do Grupo GDS (founder-led sales):** clientes atuais e ex-clientes da consultoria comercial. Menor CAC e maior confiança.
2. **Bundle com consultoria comercial industrial:** AIIX RADAR incluído nos projetos de estruturação comercial (vende serviço + recorrência).
3. **Outbound usando o próprio AIIX RADAR (dogfooding):** listas de fornecedores industriais em SP, abordagem por LinkedIn e e-mail corporativo, com demonstração na cidade do prospect.
4. **Parcerias:** associações e entidades industriais regionais, redes de representantes comerciais, agências de marketing industrial (programa de indicação com comissão recorrente).
5. **Conteúdo e SEO programático:** páginas "Mapa de indústrias [segmento] em [cidade]" com contagens agregadas da base aberta (sem expor dados individuais), artigos sobre prospecção industrial.
6. **Feiras e eventos industriais:** demonstrações ao vivo do Radar Geográfico.

### 2.9 Plano de lançamento
| Etapa | Prazo | Meta | Critério para avançar |
|---|---|---|---|
| **Validação com pilotos** | Semanas 0 a 6 | 10 empresas do ICP usando grátis, com entrevista semanal | ≥ 6 usam toda semana e ≥ 3 aceitam pagar |
| **Beta pago (preço fundador)** | Semanas 6 a 12 | 20 a 30 clientes pagantes com 30% a 50% de desconto vitalício no plano anual | Churn < 5%/mês e NPS ≥ 30 |
| **Fase 2 (decisores, IA)** | Meses 3 a 6 | Lançar Radar de Pessoas e Compradores com fonte autorizada e Agente AIIX | Aumento do ticket médio e da ativação |
| **Lançamento público** | Mês 6 | Landing, conteúdo, parcerias e eventos | CAC payback < 6 meses |

### 2.10 Métricas de GTM
- Ativação: % de contas que exportam a 1ª lista em até 24 horas.
- Uso: usuários ativos por semana; pesquisas e listas por conta.
- Conversão trial → pago.
- Churn mensal de logos e de receita; NRR (receita líquida retida).
- CAC por canal e payback.

---

## 3. Go to Money

### 3.1 Modelo de receita (SETUP + MENSALIDADE + SERVIÇOS)
| Fonte | Como cobra | Observação |
|---|---|---|
| **Mensalidade** | Planos Essencial R$ 97, Profissional R$ 297, Empresarial R$ 597, Corporativo a partir de R$ 1.497 (editáveis no painel GDS) | Desconto de 2 meses no plano anual para reduzir churn |
| **Créditos adicionais** | Pacotes para operações com custo (consultas online, enriquecimento, decisores, geocodificação) | Margem sobre o custo do provedor; não cobra duas vezes a mesma informação |
| **Setup / onboarding** | R$ 1.500 a R$ 5.000 para Empresarial e Corporativo (importação de carteira, configuração de ICP, treinamento) | Opcional nos planos menores |
| **Serviços adicionais** | Consultoria comercial industrial do Grupo GDS, estudos de mercado sob demanda, integração com CRM/ERP | Alta margem e diferencial difícil de copiar |
| **API Corporativa** | Por volume de chamadas | Fase 5 |

**Recomendação de preço:** manter os valores sugeridos no beta, mas **testar o Profissional como plano-âncora** (é onde está a busca avançada + exportação). O Essencial a R$ 97 serve de porta de entrada; quando houver decisores (Fase 2), essas consultas devem ser cobradas em créditos para proteger a margem.

### 3.2 Unit economics (premissas)
| Premissa | Valor | Base |
|---|---|---|
| Mix de planos | 40% Essencial, 40% Profissional, 15% Empresarial, 5% Corporativo | Premissa de beta |
| **Receita média por conta (ARPA)** | **≈ R$ 322/mês** | 0,4×97 + 0,4×297 + 0,15×597 + 0,05×1.497 |
| Margem bruta alvo | 80% | Fase 1 usa dado público; cai quando entrarem fontes licenciadas |
| Churn mensal | 5% | Típico de SaaS para PMEs; validar |
| **LTV** | **≈ R$ 5.150** | 322 × 0,8 ÷ 0,05 |
| CAC (founder-led + outbound) | R$ 600 a R$ 1.200 | Premissa |
| **LTV/CAC** | **≈ 4,3 a 8,6** | Meta mínima: 3 |
| **Payback do CAC** | **≈ 2,3 a 4,7 meses** | CAC ÷ (ARPA × margem) |

### 3.3 Custos operacionais a acompanhar
- **Infraestrutura (fixo):** banco PostgreSQL/PostGIS com ~150 GB (base completa da RF + índices), API, frontend, backups e monitoramento. Orçar e confirmar com o provedor de nuvem escolhido.
- **Variáveis por uso (Fase 2+):** geocodificação, LLM por pesquisa, dados licenciados de decisores e faturamento. Cada operação já registra `custo_operacional` no razão de créditos para medir margem por cliente no painel GDS.
- **Pessoas:** desenvolvimento das Fases 2 a 5, suporte e vendas.

### 3.4 Metas de MRR em 12 meses (três cenários)
| Cenário | Clientes pagantes no mês 12 | MRR (ARPA R$ 322) | ARR |
|---|---|---|---|
| Conservador | 40 | ≈ R$ 12,9 mil | ≈ R$ 155 mil |
| Provável | 100 | ≈ R$ 32,2 mil | ≈ R$ 386 mil |
| Otimista | 250 | ≈ R$ 80,5 mil | ≈ R$ 966 mil |

*Sem contar setup e serviços, que no bundle com consultoria podem representar receita relevante já no primeiro semestre.*

### 3.5 Ponto de equilíbrio (fórmula)
Clientes necessários = custos fixos mensais ÷ (ARPA × margem bruta).
Exemplo: com custos fixos de R$ 40 mil/mês, são necessários ≈ 155 clientes (40.000 ÷ 257,6). **Os custos fixos reais precisam ser definidos pelo Grupo GDS** para fechar essa conta.

### 3.6 Alavancas de receita
1. **Expansão:** upgrade por usuários (Essencial → Profissional → Empresarial) e por créditos.
2. **Anual pré-pago:** melhora caixa e reduz churn.
3. **Bundle com consultoria:** aumenta ticket e diferencia do concorrente puramente de dados.
4. **Indicação de parceiros** com comissão recorrente.
5. **Corporativo/API** para empresas com time comercial grande ou que queiram integrar ao CRM.

---

## 4. Validação: próximos passos (semanas 0 a 6)
1. Subir o AIIX RADAR em homologação com a base completa da Receita Federal (ETL pronto).
2. Selecionar 10 pilotos do ICP na carteira do Grupo GDS.
3. Roteiro de entrevista: como montam listas hoje, quanto tempo levam, o que pagariam, o que falta (decisores? telefone? CRM?).
4. Medir: tempo para a 1ª lista útil, uso semanal, listas exportadas, reuniões geradas.
5. Levantar preços e planos atuais dos concorrentes para calibrar o posicionamento.
6. Decisão no fim da semana 6: **avançar para Fase 2**, **reformular** (ex.: foco em representantes comerciais) ou **pausar**.

> **Pergunta central AIIX:** *Se eu fosse o cliente, pagaria?* Pagaria pelo Profissional se economizasse ao menos algumas horas por mês da equipe e encontrasse indústrias que eu não conhecia no meu território. A validação existe para confirmar isso com dinheiro, não com opinião.
