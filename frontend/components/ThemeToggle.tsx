"use client";
import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";

export function ThemeToggle() {
  const [dark, setDark] = useState(false);
  useEffect(() => setDark(document.documentElement.classList.contains("dark")), []);
  const toggle = () => {
    const d = !dark;
    setDark(d);
    document.documentElement.classList.toggle("dark", d);
    localStorage.setItem("aiix_theme", d ? "dark" : "light");
    window.dispatchEvent(new Event("aiix-theme"));
  };
  return (
    <button onClick={toggle} className="rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-white/10" aria-label={dark ? "Usar tema claro" : "Usar tema escuro"} title="Alternar tema">
      {dark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
    </button>
  );
}

// Script inline aplicado antes da pintura (evita "piscar" de tema)
export const themeScript = `try{var t=localStorage.getItem('aiix_theme');if(t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.classList.add('dark')}catch(e){}`;
