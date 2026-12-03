"use client";
import { ChevronsLeft, ChevronsRight, LogOut, Menu, Search, Shield } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { FormEvent, ReactNode, useEffect, useState } from "react";
import { api, auth } from "@/lib/api";
import { cnpjDigits, num } from "@/lib/format";
import { Logo, RadarMark } from "./Logo";
import { NAV } from "./nav";
import { SessionProvider, useSession } from "./Session";
import { ThemeToggle } from "./ThemeToggle";
import { Onboarding } from "./Onboarding";

function Sidebar({ collapsed, setCollapsed, mobileOpen, setMobileOpen }: any) {
  const path = usePathname();
  const { me } = useSession();
  return (
    <>
      {mobileOpen && <div className="fixed inset-0 z-30 bg-black/40 lg:hidden" onClick={() => setMobileOpen(false)} />}
      <aside className={`fixed inset-y-0 left-0 z-40 flex flex-col bg-navy text-slate-300 transition-all ${collapsed ? "w-[72px]" : "w-64"} ${mobileOpen ? "translate-x-0" : "-translate-x-full"} lg:translate-x-0`}
        aria-label="Menu principal">
        <div className="flex h-16 items-center justify-between px-4">
          {collapsed ? <RadarMark /> : <Logo dark />}
        </div>
        <nav className="flex-1 overflow-y-auto px-2 pb-4">
          {NAV.map((it) => {
            const base = it.href.split("?")[0];
            const active = it.href === "/app" ? path === "/app" : ["exports", "financial"].includes(it.slug) ? false : path.startsWith(base);
            const Icon = it.icon;
            return (
              <Link key={it.slug} href={it.href} onClick={() => setMobileOpen(false)} title={collapsed ? it.label : undefined}
                className={`mb-0.5 flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition ${active ? "bg-electric text-white" : "hover:bg-white/5 hover:text-white"}`}>
                <Icon className="h-[18px] w-[18px] shrink-0" />
                {!collapsed && <span className="flex-1 truncate">{it.label}</span>}
                {!collapsed && it.fase && <span className="rounded-md bg-white/10 px-1.5 text-[10px] font-semibold text-slate-400">Fase {it.fase}</span>}
              </Link>
            );
          })}
          {me?.user.platform_role === "gds_admin" && (
            <Link href="/admin" className="mt-3 flex items-center gap-3 rounded-xl border border-cyan/30 px-3 py-2 text-sm font-semibold text-cyan hover:bg-cyan/10">
              <Shield className="h-[18px] w-[18px]" />{!collapsed && "Painel GDS"}
            </Link>
          )}
        </nav>
        <button onClick={() => setCollapsed(!collapsed)} className="hidden items-center gap-2 border-t border-white/10 px-5 py-3 text-xs text-slate-400 hover:text-white lg:flex" aria-label={collapsed ? "Expandir menu" : "Recolher menu"}>
          {collapsed ? <ChevronsRight className="h-4 w-4" /> : <><ChevronsLeft className="h-4 w-4" />Recolher menu</>}
        </button>
      </aside>
    </>
  );
}

function Topbar({ onMenu }: { onMenu: () => void }) {
  const { me } = useSession();
  const router = useRouter();
  const [q, setQ] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const v = q.trim();
    if (!v) return;
    const d = cnpjDigits(v);
    if (d.length === 14) router.push(`/app/empresa/${d}`);
    else router.push(`/app/empresas?q=${encodeURIComponent(v)}`);
  };
  const logout = async () => {
    try { await api("/auth/logout", { method: "POST" }); } catch {}
    auth.clear();
    router.replace("/login");
  };
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-slate-200 bg-white/80 px-4 backdrop-blur dark:border-white/10 dark:bg-navy/80">
      <button className="rounded-lg p-2 lg:hidden" onClick={onMenu} aria-label="Abrir menu"><Menu className="h-5 w-5" /></button>
      <form onSubmit={submit} className="relative max-w-xl flex-1" role="search">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
        <input value={q} onChange={(e) => setQ(e.target.value)} className="input pl-9" placeholder="Pesquisar CNPJ, razão social ou nome fantasia…" aria-label="Pesquisa global" />
      </form>
      <div className="ml-auto flex items-center gap-2">
        {me && <Link href="/app/assinatura" className="hidden rounded-xl bg-electric/10 px-3 py-1.5 text-xs font-semibold text-electric dark:text-cyan sm:block" title="Créditos disponíveis">{num(me.creditos)} créditos</Link>}
        <ThemeToggle />
        {me && <div className="hidden text-right text-xs leading-tight md:block"><div className="font-semibold">{me.user.nome}</div><div className="text-slate-500">{me.organizacao.nome}</div></div>}
        <button onClick={logout} className="rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-white/10" aria-label="Sair" title="Sair"><LogOut className="h-5 w-5" /></button>
      </div>
    </header>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  useEffect(() => { setCollapsed(localStorage.getItem("aiix_menu") === "1"); }, []);
  const setC = (v: boolean) => { setCollapsed(v); localStorage.setItem("aiix_menu", v ? "1" : "0"); };
  return (
    <SessionProvider>
      <Sidebar collapsed={collapsed} setCollapsed={setC} mobileOpen={mobileOpen} setMobileOpen={setMobileOpen} />
      <div className={`min-h-screen transition-all ${collapsed ? "lg:pl-[72px]" : "lg:pl-64"}`}>
        <Topbar onMenu={() => setMobileOpen(true)} />
        <TrialBanner />
        <main className="mx-auto max-w-[1600px] p-4 md:p-6">{children}</main>
      </div>
      <Onboarding />
    </SessionProvider>
  );
}

function TrialBanner() {
  const { me } = useSession();
  if (!me || me.organizacao.status !== "trial") return null;
  return <div className="bg-electric/10 px-6 py-1.5 text-center text-xs text-blue-900 dark:text-cyan">Período de demonstração do plano {me.organizacao.plano} até {me.organizacao.trial_ate ? new Date(me.organizacao.trial_ate + "T12:00").toLocaleDateString("pt-BR") : "—"}. <Link className="font-semibold underline" href="/app/assinatura">Ver assinatura</Link></div>;
}
