"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Badge, Notice, Spinner } from "@/components/ui";

export default function Integracoes() {
  const [d, setD] = useState<any[] | null>(null);
  const [erro, setErro] = useState("");
  useEffect(() => { api("/integrations").then(setD).catch((e) => setErro(e.message)); }, []);
  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-extrabold">Integrações e fontes de dados</h1><p className="text-sm text-slate-500">Status real de cada fonte e quais recursos dependem dela. Credenciais ficam só no servidor e são configuradas pelo administrador.</p></div>
      {erro && <Notice tone="error">{erro}</Notice>}
      {!d ? <Spinner /> : <div className="grid gap-3 md:grid-cols-2">{d.map((i) => (
        <div key={i.provedor} className="card p-4">
          <div className="flex items-start justify-between gap-2"><div><div className="font-bold">{i.nome}</div><div className="text-xs text-slate-500">{i.tipo}</div></div>
            <Badge kind={i.status === "ativo" ? "confirmado" : i.status === "configuravel" ? "fonte_identificada" : "pendente"} label={i.status === "ativo" ? "Ativa" : i.status === "configuravel" ? "Via ETL" : i.status === "desativado" ? "Desativada" : "Pendente"} /></div>
          <div className="mt-2 text-sm"><span className="text-slate-500">Recursos: </span>{i.recursos.join(" · ")}</div>
          {i.nota && <div className="mt-1 text-xs text-slate-500">{i.nota}</div>}
        </div>))}</div>}
    </div>
  );
}
