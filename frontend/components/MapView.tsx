"use client";
// Mapa MapLibre: círculo do raio, marcadores agrupados (cluster), mapa de calor e seleção de ponto por clique.
import * as maplibregl from "maplibre-gl";
import type { GeoJSONSource, Map as MlMap } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";

export type MapPoint = { cnpj: string; nome: string; lat: number; lon: number; geo_precisao?: string; demonstrativo?: boolean };

const STYLE_LIGHT = process.env.NEXT_PUBLIC_MAP_STYLE_URL || "https://tiles.openfreemap.org/styles/positron";
const STYLE_DARK = process.env.NEXT_PUBLIC_MAP_STYLE_URL_DARK || "https://tiles.openfreemap.org/styles/dark";
// Worker servido de /public (copiado de node_modules no build) — evita falha de resolução de módulo do bundler
if (typeof window !== "undefined") maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
// Estilo mínimo usado quando o provedor de mapa base não responde: os pontos e o raio continuam visíveis
const fallbackStyle = (dark: boolean): any => ({ version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": dark ? "#0b1d36" : "#e8eef5" } }] });

function circle(lon: number, lat: number, km: number, steps = 96) {
  const coords: [number, number][] = [];
  const R = 6371;
  const d = km / R;
  const la = (lat * Math.PI) / 180, lo = (lon * Math.PI) / 180;
  for (let i = 0; i <= steps; i++) {
    const b = (i / steps) * 2 * Math.PI;
    const la2 = Math.asin(Math.sin(la) * Math.cos(d) + Math.cos(la) * Math.sin(d) * Math.cos(b));
    const lo2 = lo + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(la), Math.cos(d) - Math.sin(la) * Math.sin(la2));
    coords.push([(lo2 * 180) / Math.PI, (la2 * 180) / Math.PI]);
  }
  return { type: "Feature" as const, geometry: { type: "Polygon" as const, coordinates: [coords] }, properties: {} };
}

export default function MapView({ points = [], origin, radiusKm, heat = false, onPick, onSelect, height = 520 }: {
  points?: MapPoint[]; origin?: { lat: number; lon: number } | null; radiusKm?: number | null; heat?: boolean;
  onPick?: (lat: number, lon: number) => void; onSelect?: (cnpj: string) => void; height?: number;
}) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<MlMap | null>(null);
  const [ready, setReady] = useState(false);
  const [erro, setErro] = useState("");
  const pickRef = useRef(onPick); pickRef.current = onPick;
  const selRef = useRef(onSelect); selRef.current = onSelect;

  useEffect(() => {
    if (!el.current) return;
    const dark = document.documentElement.classList.contains("dark");
    const m = new maplibregl.Map({ container: el.current, style: dark ? STYLE_DARK : STYLE_LIGHT, center: [-51.9, -14.2], zoom: 3.2,
      attributionControl: { compact: true } });
    map.current = m;
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    let fallback = false;
    m.on("error", () => {
      if (!fallback && !m.isStyleLoaded()) {
        fallback = true;
        setErro("Mapa base indisponível no momento (provedor de mapas). Exibindo apenas empresas e raio.");
        m.setStyle(fallbackStyle(dark));
      }
    });
    m.on("load", () => {
      m.addSource("empresas", { type: "geojson", data: { type: "FeatureCollection", features: [] }, cluster: true, clusterRadius: 45, clusterMaxZoom: 13 });
      m.addSource("heat", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addSource("raio", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addLayer({ id: "raio-fill", type: "fill", source: "raio", paint: { "fill-color": "#0066FF", "fill-opacity": 0.08 } });
      m.addLayer({ id: "raio-line", type: "line", source: "raio", paint: { "line-color": "#0066FF", "line-width": 2, "line-dasharray": [2, 1] } });
      m.addLayer({ id: "heat", type: "heatmap", source: "heat", layout: { visibility: "none" },
        paint: { "heatmap-radius": 28, "heatmap-intensity": 1.2, "heatmap-opacity": 0.8,
          "heatmap-color": ["interpolate", ["linear"], ["heatmap-density"], 0, "rgba(0,0,0,0)", 0.2, "#00D4FF", 0.5, "#0066FF", 0.8, "#F59E0B", 1, "#EF4444"] } });
      m.addLayer({ id: "clusters", type: "circle", source: "empresas", filter: ["has", "point_count"],
        paint: { "circle-color": ["step", ["get", "point_count"], "#00D4FF", 20, "#0066FF", 100, "#071426"], "circle-stroke-color": "#fff", "circle-stroke-width": 2,
          "circle-radius": ["step", ["get", "point_count"], 16, 20, 22, 100, 30] } });
      if (m.getStyle().glyphs) m.addLayer({ id: "cluster-count", type: "symbol", source: "empresas", filter: ["has", "point_count"],
        layout: { "text-field": ["get", "point_count_abbreviated"], "text-size": 12, "text-font": ["Noto Sans Bold"] }, paint: { "text-color": "#fff" } });
      m.addLayer({ id: "pontos", type: "circle", source: "empresas", filter: ["!", ["has", "point_count"]],
        paint: { "circle-radius": 7, "circle-stroke-width": 2, "circle-stroke-color": "#fff",
          "circle-color": ["case", ["get", "demonstrativo"], "#d946ef", ["==", ["get", "geo_precisao"], "municipio"], "#F59E0B", "#0066FF"] } });
      m.on("click", "clusters", async (e: any) => {
        const f = m.queryRenderedFeatures(e.point, { layers: ["clusters"] })[0];
        const z = await (m.getSource("empresas") as GeoJSONSource).getClusterExpansionZoom(f.properties.cluster_id);
        m.easeTo({ center: (f.geometry as any).coordinates, zoom: z });
      });
      m.on("click", "pontos", (e: any) => {
        const f = e.features?.[0];
        if (!f) return;
        const p = f.properties as any;
        const box = document.createElement("div");
        box.style.cssText = "font:13px system-ui;color:#111827;max-width:220px";
        const b = document.createElement("b"); b.textContent = p.nome; box.appendChild(b);
        const info = document.createElement("div"); info.style.cssText = "margin:4px 0;font-size:11px;color:#64748b";
        info.textContent = p.demonstrativo ? "DEMONSTRATIVO (fictício)" : p.geo_precisao === "municipio" ? "Localização aproximada (centro do município)" : `Precisão: ${p.geo_precisao}`;
        box.appendChild(info);
        const a = document.createElement("a"); a.href = `/app/empresa/${encodeURIComponent(p.cnpj)}`; a.textContent = "Abrir ficha 360°";
        a.style.cssText = "color:#0066FF;font-weight:600"; box.appendChild(a);
        new maplibregl.Popup({ offset: 10 }).setLngLat((f.geometry as any).coordinates).setDOMContent(box).addTo(m);
        selRef.current?.(p.cnpj);
      });
      for (const l of ["clusters", "pontos"]) {
        m.on("mouseenter", l, () => (m.getCanvas().style.cursor = "pointer"));
        m.on("mouseleave", l, () => (m.getCanvas().style.cursor = ""));
      }
      m.on("click", (e: any) => {
        if (m.queryRenderedFeatures(e.point, { layers: ["clusters", "pontos"] }).length) return;
        pickRef.current?.(e.lngLat.lat, e.lngLat.lng);
      });
      setReady(true);
    });
    return () => { m.remove(); map.current = null; };
  }, []);

  useEffect(() => {
    const m = map.current;
    if (!m || !ready) return;
    const fc = { type: "FeatureCollection" as const, features: points.map((p) => ({ type: "Feature" as const,
      geometry: { type: "Point" as const, coordinates: [p.lon, p.lat] }, properties: { cnpj: p.cnpj, nome: p.nome, geo_precisao: p.geo_precisao || "", demonstrativo: !!p.demonstrativo } })) };
    (m.getSource("empresas") as GeoJSONSource).setData(fc);
    (m.getSource("heat") as GeoJSONSource).setData(fc);
    m.setLayoutProperty("heat", "visibility", heat ? "visible" : "none");
    for (const l of ["clusters", "cluster-count", "pontos"]) if (m.getLayer(l)) m.setLayoutProperty(l, "visibility", heat ? "none" : "visible");
    (m.getSource("raio") as GeoJSONSource).setData(origin && radiusKm ? { type: "FeatureCollection", features: [circle(origin.lon, origin.lat, radiusKm)] } : { type: "FeatureCollection", features: [] });
    if (origin && radiusKm) {
      const d = radiusKm / 111;
      m.fitBounds([[origin.lon - d / Math.cos((origin.lat * Math.PI) / 180), origin.lat - d], [origin.lon + d / Math.cos((origin.lat * Math.PI) / 180), origin.lat + d]], { padding: 30, duration: 600 });
    } else if (points.length) {
      const b = new maplibregl.LngLatBounds();
      points.forEach((p) => b.extend([p.lon, p.lat]));
      m.fitBounds(b, { padding: 50, maxZoom: 10, duration: 600 });
    }
  }, [points, origin, radiusKm, heat, ready]);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-slate-200 dark:border-white/10" style={{ height }}>
      <div ref={el} className="h-full w-full" aria-label="Mapa de empresas" role="region" />
      {erro && <div className="absolute inset-x-3 top-3 mr-10 rounded-lg bg-estimate/90 px-3 py-2 text-xs text-navy">{erro}</div>}
      <div className="absolute bottom-2 left-2 flex gap-2 rounded-lg bg-white/90 px-2 py-1 text-[11px] text-slate-700 shadow">
        <span className="flex items-center gap-1"><i className="inline-block h-2.5 w-2.5 rounded-full bg-electric" />Endereço/CEP</span>
        <span className="flex items-center gap-1"><i className="inline-block h-2.5 w-2.5 rounded-full bg-estimate" />Aproximada (município)</span>
      </div>
    </div>
  );
}
