import Link from "next/link";
import { BarChart3, Bot, Building2, Coins, Kanban, MapPinned, Radar, ShieldCheck, ShoppingCart, Swords, UserSearch } from "lucide-react";
import { Logo, RadarMark } from "@/components/Logo";
import { ThemeToggle } from "@/components/ThemeToggle";
import { ContactForm, LandingDemo, PlansSection } from "./landing-client";

const BENEFICIOS = [
  [Radar, "Prospecção inteligente", "Filtros combinados por segmento, CNAE, porte, situação e localização na base oficial do CNPJ.", "Disponível"],
  [Building2, "Pesquisa em todo o Brasil", "Todos os estabelecimentos da base pública da Receita Federal, com matriz e filiais.", "Disponível"],
  [MapPinned, "Busca por raio geográfico", "De 5 a 1.000 km a partir de uma cidade, CNPJ, coordenada ou ponto no mapa.", "Disponível"],
  [Coins, "Filtros de faturamento", "Faixas de faturamento com indicação clara de origem e confiabilidade.", "Disponível"],
  [ShoppingCart, "Identificação de compradores", "Profissionais de compras e suprimentos por fontes autorizadas.", "Em desenvolvimento"],
  [UserSearch, "Identificação de decisores", "CEOs, diretores e gerentes, com fonte e data de verificação.", "Em desenvolvimento"],
  [Swords, "Inteligência competitiva", "Concorrentes com justificativa e comparador de até cinco empresas.", "Em desenvolvimento"],
  [Bot, "Agente de inteligência artificial", "Peça em linguagem natural e receba a pesquisa pronta.", "Em desenvolvimento"],
  [Kanban, "CRM integrado", "Da lista de prospecção ao fechamento, sem duplicar empresas.", "Em desenvolvimento"],
] as const;

const SEGMENTOS = ["Metalurgia", "Usinagem", "Fundição", "Autopeças", "Materiais elétricos", "Máquinas e equipamentos", "Plásticos", "Embalagens", "Cosméticos", "Farmacêutica", "Química", "Alimentos", "Bebidas", "Têxtil", "Construção civil", "Agroindústria", "Mineração", "Energia", "Equipamentos médicos", "Aeroespacial", "e outros 19 segmentos"];

const FAQ = [
  ["De onde vêm os dados?", "Da base de Dados Abertos do CNPJ da Receita Federal e de fontes autorizadas ou licenciadas. Cada informação mostra a fonte e a data."],
  ["O faturamento é real?", "A Receita Federal não publica faturamento. Mostramos se o valor é confirmado (fonte pública ou licenciada) ou estimado (faixa calculada), sempre com o nível de confiança."],
  ["Vocês fazem scraping do LinkedIn?", "Não. Perfis profissionais vêm de integrações autorizadas. Quando não for possível localizar automaticamente, oferecemos uma pesquisa direcionada que você abre na própria plataforma."],
  ["Como fica a LGPD?", "Priorizamos dados empresariais e profissionais do contexto B2B. Não coletamos CPF, endereço residencial, contatos pessoais nem dados sensíveis. Titulares têm um canal próprio."],
  ["Preciso de cartão para testar?", "Não. O período de demonstração começa com o cadastro."],
];

export default function Landing() {
  return (
    <div className="bg-white text-graphite dark:bg-navy dark:text-slate-100">
      <header className="sticky top-0 z-30 border-b border-white/10 bg-navy/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-6 px-4">
          <Logo dark />
          <nav className="ml-6 hidden gap-5 text-sm text-slate-300 md:flex" aria-label="Seções">
            <a href="#como-funciona" className="hover:text-white">Como funciona</a><a href="#funcionalidades" className="hover:text-white">Funcionalidades</a>
            <a href="#planos" className="hover:text-white">Planos</a><a href="#seguranca" className="hover:text-white">Segurança</a><a href="#faq" className="hover:text-white">FAQ</a></nav>
          <div className="ml-auto flex items-center gap-2 text-white"><ThemeToggle /><Link href="/login" className="btn text-white hover:bg-white/10">Entrar</Link><Link href="/cadastro" className="btn-primary">Começar agora</Link></div>
        </div>
      </header>

      <section className="radar-bg text-white">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 py-20 md:grid-cols-[1.2fr_1fr] md:py-28">
          <div>
            <div className="mb-4 inline-block rounded-full border border-cyan/30 bg-cyan/10 px-3 py-1 text-xs font-semibold text-cyan">Inteligência comercial B2B para todo o Brasil</div>
            <h1 className="text-4xl font-extrabold leading-tight md:text-6xl">Sua próxima oportunidade de negócio está no radar.</h1>
            <p className="mt-5 max-w-xl text-lg text-slate-300">Encontre empresas, identifique decisores e compradores, descubra concorrentes e transforme inteligência de mercado em novas vendas.</p>
            <div className="mt-8 flex flex-wrap gap-3"><Link href="/cadastro" className="btn-primary px-6 py-3 text-base">Criar conta</Link><a href="#contato" className="btn border border-white/30 px-6 py-3 text-base text-white hover:bg-white/10">Agendar demonstração</a></div>
          </div>
          <div className="flex justify-center"><RadarMark size={340} animated /></div>
        </div>
      </section>

      <section id="como-funciona" className="mx-auto max-w-7xl px-4 py-20">
        <h2 className="text-3xl font-extrabold">Como funciona</h2>
        <div className="mt-8 grid gap-6 md:grid-cols-4">
          {[["1", "Defina seu cliente ideal", "Segmentos industriais, CNAEs, porte, faturamento e região."], ["2", "Escolha o território", "Estado, cidade ou um raio em quilômetros a partir de um ponto."], ["3", "Analise cada empresa", "Ficha 360° com dados oficiais, sócios, matriz, filiais e fontes."], ["4", "Monte sua carteira", "Salve em listas, exporte para Excel e leve para o seu processo comercial."]].map(([n, t, d]) => (
            <div key={n} className="card p-5"><div className="flex h-9 w-9 items-center justify-center rounded-full bg-electric font-bold text-white">{n}</div><div className="mt-3 font-bold">{t}</div><p className="mt-1 text-sm text-slate-500">{d}</p></div>))}
        </div>
        <div className="mt-10"><LandingDemo /></div>
      </section>

      <section id="funcionalidades" className="bg-cloud py-20 dark:bg-navy-2">
        <div className="mx-auto max-w-7xl px-4">
          <h2 className="text-3xl font-extrabold">Principais funcionalidades</h2>
          <p className="mt-2 text-slate-500">Mostramos com transparência o que já está disponível e o que está em desenvolvimento.</p>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {BENEFICIOS.map(([Icon, t, d, s]) => (
              <div key={t} className="card p-5"><div className="flex items-center justify-between"><Icon className="h-7 w-7 text-electric" />
                <span className={`chip ${s === "Disponível" ? "bg-ok/15 text-green-700 dark:text-green-300" : "bg-slate-200 text-slate-600 dark:bg-white/10 dark:text-slate-300"}`}>{s}</span></div>
                <div className="mt-3 font-bold">{t}</div><p className="mt-1 text-sm text-slate-500">{d}</p></div>))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20">
        <h2 className="text-3xl font-extrabold">Segmentos atendidos</h2>
        <p className="mt-2 text-slate-500">Biblioteca de segmentos industriais ligada à classificação oficial CNAE, sem restringir os demais setores da economia.</p>
        <div className="mt-6 flex flex-wrap gap-2">{SEGMENTOS.map((s) => <span key={s} className="chip border border-slate-300 px-3 py-1 text-sm dark:border-white/15">{s}</span>)}</div>
      </section>

      <section id="planos" className="bg-cloud py-20 dark:bg-navy-2"><div className="mx-auto max-w-7xl px-4"><h2 className="text-3xl font-extrabold">Planos e preços</h2><PlansSection /></div></section>

      <section id="seguranca" className="mx-auto max-w-7xl px-4 py-20">
        <div className="grid gap-8 md:grid-cols-2">
          <div><ShieldCheck className="h-10 w-10 text-electric" /><h2 className="mt-3 text-3xl font-extrabold">Segurança e privacidade</h2>
            <p className="mt-3 text-slate-500">Cada empresa contratante tem seu ambiente lógico isolado no banco de dados. Autenticação em dois fatores, controle de sessões, auditoria de acessos e minimização de dados pessoais em conformidade com a LGPD.</p></div>
          <ul className="space-y-2 text-sm">{["Isolamento entre clientes com Row Level Security", "Autenticação multifator (TOTP)", "Nenhuma chave de API exposta no navegador", "Fonte, data e confiança em cada informação", "Sem CPF, endereço residencial ou contatos pessoais", "Canal de atendimento ao titular de dados", "Sem scraping não autorizado"].map((x) => <li key={x} className="card px-4 py-3">✓ {x}</li>)}</ul>
        </div>
      </section>

      <section id="faq" className="bg-cloud py-20 dark:bg-navy-2"><div className="mx-auto max-w-3xl px-4"><h2 className="text-3xl font-extrabold">Perguntas frequentes</h2>
        <div className="card mt-6 divide-y divide-slate-100 dark:divide-white/5">{FAQ.map(([q, a]) => <details key={q} className="p-5"><summary className="cursor-pointer font-semibold">{q}</summary><p className="mt-2 text-sm text-slate-500">{a}</p></details>)}</div></div></section>

      <section id="contato" className="mx-auto max-w-3xl px-4 py-20"><h2 className="text-3xl font-extrabold">Fale com a equipe comercial</h2><p className="mt-2 text-slate-500">Agende uma demonstração ou peça uma proposta para o plano Corporativo.</p><ContactForm /></section>

      <footer className="bg-navy py-10 text-sm text-slate-400"><div className="mx-auto flex max-w-7xl flex-wrap items-center gap-6 px-4">
        <Logo dark /><div className="ml-auto flex gap-4"><Link href="/privacidade" className="hover:text-white">Privacidade</Link><Link href="/termos" className="hover:text-white">Termos</Link><Link href="/login" className="hover:text-white">Entrar</Link></div>
        <div className="w-full text-xs">AIIX RADAR — do Grupo GDS · Inteligência que encontra negócios.</div></div></footer>
    </div>
  );
}
