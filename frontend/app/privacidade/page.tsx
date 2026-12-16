import Link from "next/link";
import { Logo } from "@/components/Logo";

export const metadata = { title: "Política de Privacidade" };

export default function Privacidade() {
  return (
    <div className="mx-auto max-w-3xl space-y-4 p-6 text-sm leading-relaxed">
      <Link href="/"><Logo /></Link>
      <div className="rounded-xl border border-estimate/40 bg-estimate/10 p-3 text-amber-900 dark:text-amber-100">MINUTA para revisão jurídica. Não publicar em produção sem validação do encarregado (DPO) e do jurídico do Grupo GDS.</div>
      <h1 className="text-2xl font-extrabold">Política de Privacidade — AIIX RADAR</h1>
      <h2 className="font-bold">1. Quem somos</h2><p>O AIIX RADAR é uma plataforma de inteligência comercial B2B do Grupo GDS. [Inserir razão social, CNPJ, endereço e contato do encarregado.]</p>
      <h2 className="font-bold">2. Dados que tratamos</h2><p>(a) Dados de clientes e usuários da plataforma: nome, e-mail, empresa, registros de acesso e uso. (b) Dados empresariais de fontes públicas e licenciadas, como os Dados Abertos do CNPJ da Receita Federal. (c) Dados profissionais públicos pertinentes ao contexto B2B (nome profissional, cargo, empresa), quando obtidos por fontes autorizadas.</p>
      <h2 className="font-bold">3. O que não coletamos</h2><p>CPF, RG, endereço residencial, telefone ou e-mail pessoal, informações familiares, dados sensíveis, credenciais ou informações obtidas por acesso não autorizado. Telefones e e-mails de MEI e e-mails de provedores pessoais não são exibidos nem exportados.</p>
      <h2 className="font-bold">4. Finalidades e bases legais</h2><p>Execução de contrato com clientes; cumprimento de obrigação legal; legítimo interesse para prospecção B2B, com avaliação documentada (LIA), minimização e direito de oposição. [Revisar com o jurídico.]</p>
      <h2 className="font-bold">5. Fontes e transparência</h2><p>Cada informação exibida indica a fonte, a data de coleta e o nível de confiança. A existência de uma informação em fonte pública não autoriza, por si só, qualquer tratamento ou revenda.</p>
      <h2 className="font-bold">6. Direitos do titular</h2><p>Confirmação, acesso, correção, anonimização, portabilidade, eliminação, informação sobre compartilhamento e oposição. Solicitações pelo <Link className="text-electric underline" href="/app/ajuda#titular">canal do titular</Link>. Pedidos de oposição alimentam uma lista de supressão.</p>
      <h2 className="font-bold">7. Segurança e retenção</h2><p>Isolamento lógico entre clientes, criptografia em trânsito e em repouso, verificação em duas etapas, auditoria de acessos e backups. Prazos de retenção: [definir por categoria].</p>
      <h2 className="font-bold">8. Incidentes</h2><p>Incidentes de segurança são tratados conforme plano de resposta e comunicados à ANPD e aos titulares quando exigido.</p>
    </div>
  );
}
