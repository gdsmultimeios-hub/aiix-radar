export function RadarMark({ size = 32, animated = false }: { size?: number; animated?: boolean }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <defs>
        <linearGradient id="rg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#00D4FF" /><stop offset="1" stopColor="#0066FF" />
        </linearGradient>
        <linearGradient id="sw" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#00D4FF" stopOpacity="0" /><stop offset="1" stopColor="#00D4FF" stopOpacity=".75" />
        </linearGradient>
      </defs>
      <circle cx="32" cy="32" r="29" fill="#071426" stroke="url(#rg)" strokeWidth="3" />
      <circle cx="32" cy="32" r="19" fill="none" stroke="#0066FF" strokeOpacity=".55" strokeWidth="1.5" />
      <circle cx="32" cy="32" r="9" fill="none" stroke="#0066FF" strokeOpacity=".55" strokeWidth="1.5" />
      <g className={animated ? "radar-sweep" : ""} style={{ transformOrigin: "32px 32px" }}>
        <path d="M32 32 L32 4 A28 28 0 0 1 56 18 Z" fill="url(#sw)" />
      </g>
      <circle cx="44" cy="22" r="3" fill="#22C55E" />
      <circle cx="32" cy="32" r="2.5" fill="#00D4FF" />
    </svg>
  );
}

export function Logo({ dark = false, sub = true }: { dark?: boolean; sub?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <RadarMark />
      <div className="leading-tight">
        <div className={`text-[15px] font-extrabold tracking-wide ${dark ? "text-white" : "text-navy dark:text-white"}`}>
          AIIX <span className="text-electric dark:text-cyan">RADAR</span>
        </div>
        {sub && <div className="text-[10px] font-medium uppercase tracking-[0.18em] text-slate-400">by Grupo GDS</div>}
      </div>
    </div>
  );
}
