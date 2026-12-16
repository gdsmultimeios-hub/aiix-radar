import Link from "next/link";
import { Logo, RadarMark } from "@/components/Logo";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="radar-bg relative hidden flex-col justify-between p-10 text-white lg:flex">
        <Link href="/"><Logo dark /></Link>
        <div>
          <div className="mb-6"><RadarMark size={96} animated /></div>
          <h1 className="text-4xl font-extrabold leading-tight">Sua próxima oportunidade de negócio está no radar.</h1>
          <p className="mt-4 max-w-md text-slate-300">Encontre empresas. Identifique compradores. Conheça concorrentes. Conecte-se com quem decide.</p>
        </div>
        <div className="text-xs text-slate-400">AIIX RADAR — do Grupo GDS</div>
      </div>
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <div className="mb-8 lg:hidden"><Link href="/"><Logo /></Link></div>
          {children}
        </div>
      </div>
    </div>
  );
}
