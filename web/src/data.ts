import questionsJson from "./data/questions.json";
import sourcesJson from "./data/sources.json";
import claimsJson from "./data/claims.json";
import statsJson from "./data/stats.json";
import type { Claim, PilotQuestion, Source } from "./types";

export const questions = questionsJson as PilotQuestion[];
export const sources = sourcesJson as Source[];
export const claims = claimsJson as Claim[];
export const stats = statsJson;

export const sourceById = Object.fromEntries(sources.map((s) => [s.source_id, s]));

export const TYPE_COLORS: Record<string, string> = {
  Deity: "#3b82f6",
  Titan: "#ef4444",
  Hero: "#f59e0b",
  MythologicalBeing: "#8b5cf6",
  Person: "#10b981",
};

export const TYPE_LABELS: Record<string, string> = {
  Deity: "Deity",
  Titan: "Titan",
  Hero: "Hero",
  MythologicalBeing: "Being",
  Person: "Person",
};

export function sourceShort(sourceId: string): string {
  const s = sourceById[sourceId];
  if (!s) return sourceId;
  const who = s.translator ? s.translator.split(" ").slice(-1)[0] : s.author;
  return `${s.work} · ${who} ${s.year} · ${s.format.toUpperCase()}`;
}
