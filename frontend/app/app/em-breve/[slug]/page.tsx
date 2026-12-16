"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { NAV } from "@/components/nav";
import { Notice } from "@/components/ui";

export default function EmBreve() {
  const { slug } = useParams<{ slug: string }>();
  const it = NAV.find((n) => n.slug === slug);
  if (!it) return <Notice tone="error">Módulo não encontrado.</Notice>;
  const Icon = it.icon;
  return (
    <div className="mx-auto max-w-2xl py-10 text-center">
      <Icon className="mx-auto h-12 w-12 text-electric" />
      <h1 className="mt-4 text-2xl font-extrabold">{it.label}</h1>
      <div className="mt-2 inline-block rounded-full bg-slate-200 px-3 py-1 text-xs font-semibold dark:bg-white/10">Previsto para a Fase {it.fase}</div>
      <p className="mt-4 text-slate-600 dark:text-slate-300">{it.desc}</p>
      <p className="mt-4 text-sm text-slate-500">Este módulo ainda não está implementado. Não exibimos telas sem funcionamento real nem resultados simulados.</p>
      <div className="mt-6 flex justify-center gap-2"><Link href="/app/empresas" className="btn-primary">Ir para o Radar de Empresas</Link><Link href="/app/integracoes" className="btn-ghost">Ver integrações</Link></div>
    </div>
  );
}
