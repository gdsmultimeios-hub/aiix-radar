"use client";
import { useRouter } from "next/navigation";
import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { api, auth } from "@/lib/api";

export type Me = {
  user: { id: string; nome: string; email: string; papel: string; platform_role: string | null; mfa_ativo: boolean };
  organizacao: { id: string; nome: string; status: string; trial_ate: string | null; plano: string; plan_slug: string; modulos: string[]; creditos_mensais: number; max_usuarios: number };
  creditos: number;
};

const Ctx = createContext<{ me: Me | null; refresh: () => Promise<void> }>({ me: null, refresh: async () => {} });
export const useSession = () => useContext(Ctx);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const router = useRouter();
  const refresh = useCallback(async () => {
    try { setMe(await api<Me>("/auth/me")); } catch { /* api() já redireciona em 401 */ }
  }, []);
  useEffect(() => {
    if (!auth.get()) { router.replace("/login"); return; }
    refresh();
  }, [refresh, router]);
  return <Ctx.Provider value={{ me, refresh }}>{children}</Ctx.Provider>;
}
