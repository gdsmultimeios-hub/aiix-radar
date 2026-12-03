import Link from "next/link";
import { Logo } from "@/components/Logo";

export const metadata = { title: "Termos de Uso" };

export default function Termos() {
  return (
    <div className="mx-auto max-w-3xl space-y-4 p-6 text-sm leading-relaxed">
      <Link href="/"><Logo /></Link>
      <div className="rounded-xl border border-estimate/40 bg-estimate/10 p-3 text-amber-900 dark:text-amber-100">MINUTA para revisão jurídica. Não publicar em produção sem validação do jurídico do Grupo GDS.</div>
      <h1 className="text-2xl font-extrabold">Termos de Uso — AIIX RADAR</h1>
      <h2 className="font-bold">1. Objeto</h2><p>Licença de uso, por assinatura, da plataforma AIIX RADAR para inteligência comercial B2B.</p>
      <h2 className="font-bold">2. Uso permitido</h2><p>Prospecção e análise de mercado no contexto empresarial. É proibido usar a plataforma para assédio, discriminação, spam, revenda de dados sem autorização, ou qualquer finalidade incompatível com a LGPD e com as licenças das fontes.</p>
      <h2 className="font-bold">3. Responsabilidades do cliente</h2><p>O cliente é controlador dos dados que importa e das comunicações que envia, devendo respeitar bases legais, opt-out e listas de supressão.</p>
      <h2 className="font-bold">4. Dados e estimativas</h2><p>Informações estimadas são identificadas como tal e não constituem garantia. Disponibilidade de fontes de terceiros pode variar.</p>
      <h2 className="font-bold">5. Créditos, planos e pagamentos</h2><p>Planos, créditos e preços vigentes são os exibidos na plataforma. [Definir regras de cancelamento, reembolso e reajuste.]</p>
      <h2 className="font-bold">6. Exportação</h2><p>Somente campos autorizados pela licença de cada fonte podem ser exportados.</p>
      <h2 className="font-bold">7. Foro</h2><p>[Definir.]</p>
    </div>
  );
}
