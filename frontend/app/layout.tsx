import type { Metadata } from "next";
import { ToastProvider } from "@/components/ui";
import { themeScript } from "@/components/ThemeToggle";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "AIIX RADAR — Inteligência Comercial B2B", template: "%s · AIIX RADAR" },
  description: "Sua próxima oportunidade de negócio está no radar. Encontre empresas, identifique compradores, conheça concorrentes. By Grupo GDS.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head>
      <body><ToastProvider>{children}</ToastProvider></body>
    </html>
  );
}
