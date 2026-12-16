import { BarChart3, Bell, Bot, Building2, Building, Coins, Download, Globe2, HelpCircle, Kanban, LayoutDashboard, ListChecks,
  Megaphone, Network, Plug, Radar, Settings, ShoppingCart, Swords, UserSearch, Users } from "lucide-react";

export type NavItem = { slug: string; label: string; href: string; icon: any; fase?: number; desc?: string };

// Itens com "fase" ainda não estão implementados: levam a uma página que explica o que falta, sem simular a tela.
export const NAV: NavItem[] = [
  { slug: "dashboard", label: "Painel", href: "/app", icon: LayoutDashboard },
  { slug: "agent", label: "Agente AIIX", href: "/app/em-breve/agent", icon: Bot, fase: 2, desc: "Agente de IA com ferramentas de consulta à base, geografia e CRM. Depende de provedor de LLM configurado. Hoje o campo de comando do Painel já interpreta pedidos por regras e abre a busca filtrada." },
  { slug: "company", label: "Radar de Empresas", href: "/app/empresas", icon: Building2 },
  { slug: "geo", label: "Radar Geográfico", href: "/app/geo", icon: Radar },
  { slug: "financial", label: "Radar Financeiro", href: "/app/empresas?painel=financeiro", icon: Coins },
  { slug: "people", label: "Radar de Pessoas", href: "/app/em-breve/people", icon: UserSearch, fase: 2, desc: "Identificação de decisores por fontes autorizadas (API/parceria LinkedIn, sites institucionais, provedores licenciados). Sem scraping. Sócios e administradores da Receita Federal já aparecem na Ficha 360°." },
  { slug: "buyer", label: "Radar de Compradores", href: "/app/em-breve/buyer", icon: ShoppingCart, fase: 2, desc: "Compradores e profissionais de suprimentos, com categoria de compra só quando houver evidência. Depende das mesmas fontes autorizadas do Radar de Pessoas." },
  { slug: "competitor", label: "Radar de Concorrentes", href: "/app/em-breve/competitor", icon: Swords, fase: 3, desc: "Concorrentes por similaridade de CNAE, porte, região e portfólio, com justificativa. Mesmo CNAE, sozinho, nunca confirma concorrência." },
  { slug: "social", label: "Radar Social", href: "/app/em-breve/social", icon: Globe2, fase: 2, desc: "Presença digital (site, LinkedIn, Instagram, Google Places) por APIs autorizadas. Até lá, a Ficha 360° oferece botões de pesquisa direcionada." },
  { slug: "expansion", label: "Expansão de Mercado", href: "/app/em-breve/expansion", icon: Network, fase: 3, desc: "Empresas semelhantes aos seus melhores clientes, com nota de similaridade 0–100." },
  { slug: "group", label: "Radar de Grupos", href: "/app/em-breve/group", icon: Building, fase: 3, desc: "Grupos econômicos com grafo de relações confirmadas/potenciais. Hoje a Ficha 360° já mostra matriz, filiais e participações de PJ." },
  { slug: "lists", label: "Minhas Listas", href: "/app/listas", icon: ListChecks },
  { slug: "crm", label: "CRM", href: "/app/em-breve/crm", icon: Kanban, fase: 4, desc: "Quadro com etapas, tarefas, valores e motivos de perda. O modelo de dados já existe." },
  { slug: "campaigns", label: "Campanhas", href: "/app/em-breve/campaigns", icon: Megaphone, fase: 4, desc: "Abordagens por e-mail, WhatsApp e LinkedIn geradas por IA, sem disparo automático sem aprovação, com supressão e descadastro." },
  { slug: "alerts", label: "Alertas", href: "/app/em-breve/alerts", icon: Bell, fase: 4, desc: "Monitoramento de empresas, segmentos e regiões a cada atualização da base da Receita Federal e fontes de notícias." },
  { slug: "analytics", label: "Relatórios", href: "/app/em-breve/analytics", icon: BarChart3, fase: 4, desc: "Relatórios gerenciais e de mercado exportáveis em PDF, Excel e CSV." },
  { slug: "exports", label: "Exportações", href: "/app/listas", icon: Download },
  { slug: "integrations", label: "Integrações", href: "/app/integracoes", icon: Plug },
  { slug: "subscription", label: "Minha Assinatura", href: "/app/assinatura", icon: Users },
  { slug: "settings", label: "Configurações", href: "/app/configuracoes", icon: Settings },
  { slug: "help", label: "Central de Ajuda", href: "/app/ajuda", icon: HelpCircle },
];
