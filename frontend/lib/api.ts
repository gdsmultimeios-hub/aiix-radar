"use client";
// Cliente HTTP do frontend. Nenhuma chave de API externa fica no navegador: tudo passa pelo backend.

export class ApiError extends Error {
  status: number;
  data: unknown;
  constructor(status: number, message: string, data?: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

const TOKEN = "aiix_token";

export const auth = {
  get: () => (typeof window === "undefined" ? null : localStorage.getItem(TOKEN)),
  set: (t: string) => localStorage.setItem(TOKEN, t),
  clear: () => localStorage.removeItem(TOKEN),
};

function messageOf(data: any, status: number): string {
  const d = data?.detail;
  if (typeof d === "string") return d;
  if (d?.message) return d.message;
  if (Array.isArray(d)) return d.map((x: any) => x.msg?.replace("Value error, ", "")).join("; ");
  if (status === 0) return "Não foi possível conectar ao servidor.";
  return `Erro ${status}`;
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; raw?: boolean } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const t = auth.get();
  if (t) headers.Authorization = `Bearer ${t}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  let res: Response;
  try {
    res = await fetch(`/api${path}`, { method: opts.method || (opts.body !== undefined ? "POST" : "GET"), headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  } catch {
    throw new ApiError(0, "Não foi possível conectar ao servidor. Verifique sua conexão.");
  }
  if (opts.raw && res.ok) return res as unknown as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && t && !path.startsWith("/auth/login")) {
      auth.clear();
      if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) window.location.href = "/login?expirada=1";
    }
    throw new ApiError(res.status, messageOf(data, res.status), data);
  }
  return data as T;
}

export async function download(path: string, fallbackName: string) {
  const res = await api<Response>(path, { raw: true });
  const blob = await res.blob();
  const cd = res.headers.get("Content-Disposition") || "";
  const name = /filename="([^"]+)"/.exec(cd)?.[1] || fallbackName;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
  return { omitidas: Number(res.headers.get("X-Linhas-Omitidas") || 0) };
}
