export const brl = (v: number | null | undefined, compact = true) =>
  v == null ? "—" : new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", notation: compact ? "compact" : "standard", maximumFractionDigits: compact ? 1 : 2 }).format(v);

export const num = (v: number | null | undefined) => (v == null ? "—" : new Intl.NumberFormat("pt-BR").format(v));

export const dateBR = (v?: string | null) => (v ? new Date(v.length === 10 ? v + "T12:00:00" : v).toLocaleDateString("pt-BR") : "—");

export const cnpjDigits = (v: string) => v.replace(/[^0-9A-Za-z]/g, "").toUpperCase();

export function faixaFaturamento(f: { classificacao: string; min: number | null; max: number | null; valor?: number | null }) {
  if (f.classificacao === "nao_identificado") return "Não identificado";
  if (f.valor != null) return brl(f.valor);
  if (f.max == null) return `Acima de ${brl(f.min)}`;
  if (!f.min) return `Até ${brl(f.max)}`;
  return `${brl(f.min)} a ${brl(f.max)}`;
}

export const RAIOS = [5, 10, 25, 50, 75, 100, 150, 200, 250, 300, 500, 750, 1000];

export const UFS = ["AC","AL","AM","AP","BA","CE","DF","ES","GO","MA","MG","MS","MT","PA","PB","PE","PI","PR","RJ","RN","RO","RR","RS","SC","SE","SP","TO"];

export const PORTES: [string, string][] = [["01", "Microempresa (ME)"], ["03", "Pequeno porte (EPP)"], ["05", "Demais"], ["00", "Não informado"]];
export const SITUACOES: [string, string][] = [["02", "Ativa"], ["03", "Suspensa"], ["04", "Inapta"], ["08", "Baixada"], ["01", "Nula"]];

// Rótulos em português para códigos internos de status (os códigos continuam em inglês no banco).
const STATUS_PT: Record<string, string> = {
  trial: "Em demonstração", active: "Ativa", past_due: "Inadimplente", blocked: "Bloqueada", canceled: "Cancelada",
  running: "Em andamento", success: "Concluída", failed: "Falhou",
  configuravel: "Configurável", ativo: "Ativo", desativado: "Desativado", pendente: "Pendente",
};
export const statusPT = (s?: string | null) => (s ? STATUS_PT[s] || s : "—");
export const ORG_STATUS: [string, string][] = [["trial", "Em demonstração"], ["active", "Ativa"], ["past_due", "Inadimplente"], ["blocked", "Bloqueada"], ["canceled", "Cancelada"]];
