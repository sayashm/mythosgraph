import { questions } from "../data";
import type { PilotQuestion } from "../types";

const STOP = new Set(
  "a an and are as at be by did do does for from had has have he her his how in is it its of on or she that the their them they this to was were what when where which who whom why with would according".split(
    " ",
  ),
);

export function words(text: string): string[] {
  return (text.toLowerCase().match(/[a-z]+/g) ?? []).filter((w) => w.length > 2 && !STOP.has(w));
}

/**
 * Finds the pilot question closest to free text by word overlap. The static
 * demo can only answer the 24 pilot questions; anything else needs the API.
 */
export function matchQuestion(text: string): { q: PilotQuestion; score: number } | null {
  const asked = new Set(words(text));
  if (!asked.size) return null;
  let best: { q: PilotQuestion; score: number } | null = null;
  for (const q of questions) {
    const qw = new Set(words(q.question));
    let hit = 0;
    asked.forEach((w) => {
      if (qw.has(w)) hit += 1;
    });
    const score = hit / Math.max(asked.size, qw.size);
    if (!best || score > best.score) best = { q, score };
  }
  return best;
}

export interface Segment {
  text: string;
  mark: boolean;
}

/**
 * Splits a passage into sentences and marks the ones that share the most
 * content words with the answer sentences citing it. This is a lexical
 * approximation of "the supporting text", not a stored evidence span.
 */
export function highlightSupport(passage: string, answer: string, label: string): Segment[] {
  // Text before a run of [C#] markers is the claim those markers support.
  const parts = answer.split(/((?:\s*\[C\d+\])+)/);
  let citing = "";
  for (let i = 1; i < parts.length; i += 2) {
    if (parts[i].includes(`[${label}]`)) citing += ` ${parts[i - 1]}`;
  }
  const target = new Set(words(citing.trim() || answer));
  const sentences = passage.match(/[^.!?;]+[.!?;]*["”’)]?\s*/g) ?? [passage];
  const scored = sentences.map((s) => {
    const ws = words(s);
    const hit = ws.filter((w) => target.has(w)).length;
    return { s, hit, ratio: ws.length ? hit / ws.length : 0 };
  });
  const top = Math.max(...scored.map((x) => x.hit));
  return scored.map(({ s, hit, ratio }) => ({
    text: s,
    mark: top >= 2 && (hit >= Math.max(2, top * 0.6) || (hit >= 2 && ratio >= 0.3)),
  }));
}
