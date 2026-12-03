"use client";
import { Bookmark } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Filters } from "./FilterPanel";
import { Modal, useToast } from "./ui";

export function SavedSearches({ modulo, filtros, onLoad }: { modulo: string; filtros: Filters; onLoad: (f: Filters) => void }) {
  const [list, setList] = useState<any[]>([]);
  const [nome, setNome] = useState("");
  const [open, setOpen] = useState(false);
  const toast = useToast();
  const load = () => api("/saved-searches").then((x: any[]) => setList(x.filter((s) => s.modulo === modulo))).catch(() => {});
  useEffect(() => { load(); }, []);
  const save = async () => {
    try { await api("/saved-searches", { body: { nome, modulo, filtros } }); toast({ tone: "ok", text: "Modelo de pesquisa salvo." }); setNome(""); setOpen(false); load(); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
  };
  return (
    <>
      <select className="input !w-48" value="" onChange={(e) => { const s = list.find((x) => x.id === e.target.value); if (s) onLoad(s.filtros); }} aria-label="Modelos salvos">
        <option value="">Modelos salvos ({list.length})</option>{list.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
      </select>
      <button className="btn-ghost" onClick={() => setOpen(true)}><Bookmark className="h-4 w-4" />Salvar modelo</button>
      <Modal open={open} onClose={() => setOpen(false)} title="Salvar pesquisa como modelo">
        <input className="input" placeholder="Nome do modelo" value={nome} onChange={(e) => setNome(e.target.value)} />
        <button className="btn-primary mt-3 w-full" disabled={nome.trim().length < 2} onClick={save}>Salvar</button>
      </Modal>
    </>
  );
}

