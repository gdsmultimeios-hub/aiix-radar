"use client";
import { useEffect, useState } from "react";
import { Modal } from "./ui";

const STEPS = [
  ["Bem-vindo ao AIIX RADAR", "Sua próxima oportunidade de negócio está no radar. Este tour rápido mostra o que já está disponível."],
  ["Radar de Empresas", "Busca avançada na base oficial do CNPJ: segmentos industriais por CNAE, situação, porte, capital, localização e faixas de faturamento com indicação de confiabilidade."],
  ["Radar Geográfico", "Escolha um ponto de origem (cidade, CNPJ, coordenadas ou clique no mapa) e um raio em km. Veja as empresas, polos e mapa de calor."],
  ["Ficha 360° e Listas", "Abra qualquer empresa para ver dados cadastrais, sócios, matriz e filiais. Salve empresas em listas e exporte para Excel ou CSV."],
  ["Transparência", "Cores indicam a confiabilidade: verde confirmado, azul fonte identificada, amarelo estimado, cinza não localizado. Módulos que dependem de integrações aparecem como 'Fase' no menu."],
];

export function Onboarding() {
  const [i, setI] = useState(-1);
  useEffect(() => { if (!localStorage.getItem("aiix_onboarding")) setI(0); }, []);
  const close = () => { localStorage.setItem("aiix_onboarding", "1"); setI(-1); };
  if (i < 0) return null;
  return (
    <Modal open onClose={close} title={STEPS[i][0]}>
      <p className="text-sm text-slate-600 dark:text-slate-300">{STEPS[i][1]}</p>
      <div className="mt-5 flex items-center justify-between">
        <span className="text-xs text-slate-500">{i + 1} de {STEPS.length}</span>
        <div className="flex gap-2">
          <button className="btn-ghost" onClick={close}>Pular</button>
          {i < STEPS.length - 1 ? <button className="btn-primary" onClick={() => setI(i + 1)}>Próximo</button> : <button className="btn-primary" onClick={close}>Começar</button>}
        </div>
      </div>
    </Modal>
  );
}
