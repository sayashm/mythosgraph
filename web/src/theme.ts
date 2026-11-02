import { useEffect, useState } from "react";

export type Theme = "light" | "dark";

/** Colours for canvas-drawn graphs, which cannot read CSS variables. */
export const GRAPH_COLORS = {
  light: {
    text: "#09090b",
    muted: "#71717a",
    line: "#e4e4e7",
    line2: "#d4d4d8",
    panel: "#ffffff",
    sub: "#fafafa",
    accent: "#2563eb",
    accentSoft: "#eff4ff",
    accentLine: "#bfd3fe",
    accentText: "#1d4ed8",
  },
  dark: {
    text: "#fafafa",
    muted: "#a1a1aa",
    line: "#27272a",
    line2: "#3f3f46",
    panel: "#111114",
    sub: "#0f0f12",
    accent: "#3b82f6",
    accentSoft: "#172036",
    accentLine: "#1e3a8a",
    accentText: "#93c5fd",
  },
};

function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem("theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // storage blocked: fall back to the system setting
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

let current: Theme = initialTheme();
const listeners = new Set<(t: Theme) => void>();
document.documentElement.dataset.theme = current;

export function setTheme(t: Theme) {
  current = t;
  document.documentElement.dataset.theme = t;
  try {
    localStorage.setItem("theme", t);
  } catch {
    // ignore
  }
  listeners.forEach((l) => l(t));
}

export function useTheme(): Theme {
  const [t, setT] = useState(current);
  useEffect(() => {
    listeners.add(setT);
    return () => {
      listeners.delete(setT);
    };
  }, []);
  return t;
}
