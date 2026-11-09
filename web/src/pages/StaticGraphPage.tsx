import { useMemo, useState } from "react";
import type { ElementDefinition, LayoutOptions, Stylesheet } from "cytoscape";
import CyGraph from "../components/CyGraph";
import { TYPE_COLORS, TYPE_LABELS, claims, sourceShort } from "../data";
import { GRAPH_COLORS, useTheme } from "../theme";
import type { Claim } from "../types";

const PRED_COLORS: Record<Claim["predicate"], string> = {
  PARENT_OF: "#2563eb",
  SPOUSE_OF: "#f59e0b",
  SIBLING_OF: "#10b981",
};

function graphStyle(c: (typeof GRAPH_COLORS)["light"]): Stylesheet[] {
  return [
    {
      selector: "node",
      style: {
        label: "data(label)",
        "background-color": "data(color)",
        width: 16,
        height: 16,
        color: c.text,
        "font-family": "Inter, sans-serif",
        "font-size": 11,
        "text-valign": "bottom",
        "text-margin-y": 5,
      },
    },
    {
      selector: "edge",
      style: {
        width: 1.5,
        "line-color": "data(color)",
        "target-arrow-color": "data(color)",
        "curve-style": "bezier",
        label: "data(short)",
        "font-size": 9,
        "font-family": "JetBrains Mono, monospace",
        color: c.muted,
        "text-rotation": "autorotate",
        "text-background-color": c.sub,
        "text-background-opacity": 1,
        "text-background-padding": "2px",
      },
    },
    { selector: "edge[pred = 'PARENT_OF']", style: { "target-arrow-shape": "triangle", "arrow-scale": 0.8 } },
    { selector: "edge[pred = 'SPOUSE_OF']", style: { "line-style": "dashed" } },
    { selector: ".faded", style: { opacity: 0.12 } },
    { selector: "node.path", style: { "border-width": 3, "border-color": c.text } },
    { selector: "edge.path", style: { width: 4, opacity: 1 } },
    { selector: "node.hot", style: { "border-width": 3, "border-color": c.text } },
  ];
}

/** Breadth-first shortest path over claims, ignoring direction. */
function shortestPath(from: string, to: string): Claim[] | null {
  const adj = new Map<string, { next: string; claim: Claim }[]>();
  for (const c of claims) {
    if (!adj.has(c.subject)) adj.set(c.subject, []);
    if (!adj.has(c.object)) adj.set(c.object, []);
    adj.get(c.subject)!.push({ next: c.object, claim: c });
    adj.get(c.object)!.push({ next: c.subject, claim: c });
  }
  const prev = new Map<string, { node: string; claim: Claim }>();
  const seen = new Set([from]);
  const queue = [from];
  while (queue.length) {
    const n = queue.shift()!;
    if (n === to) break;
    for (const { next, claim } of adj.get(n) ?? []) {
      if (seen.has(next)) continue;
      seen.add(next);
      prev.set(next, { node: n, claim });
      queue.push(next);
    }
  }
  if (!seen.has(to) || from === to) return null;
  const path: Claim[] = [];
  let cur = to;
  while (cur !== from) {
    const p = prev.get(cur)!;
    path.unshift(p.claim);
    cur = p.node;
  }
  return path;
}

function describe(c: Claim) {
  const verb = c.predicate === "PARENT_OF" ? "is a parent of" : c.predicate === "SPOUSE_OF" ? "is the spouse of" : "is a sibling of";
  return `${c.subject} ${verb} ${c.object}`;
}

function highlightQuote(text: string, words: string[]) {
  const re = new RegExp(`\\b(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})\\b`, "g");
  return text.split(re).map((part, i) =>
    words.includes(part) ? (
      <mark key={i} style={{ background: "var(--hl)", color: "var(--hl-text)", borderRadius: 3, padding: "0 2px" }}>
        {part}
      </mark>
    ) : (
      part
    ),
  );
}

export default function GraphPage() {
  const [selected, setSelected] = useState<number | null>(0);
  const [from, setFrom] = useState("Alcmena");
  const [to, setTo] = useState("Hephaestus");

  const names = useMemo(() => [...new Set(claims.flatMap((c) => [c.subject, c.object]))].sort(), []);
  const path = useMemo(() => shortestPath(from, to), [from, to]);

  const elements = useMemo(() => {
    const els: ElementDefinition[] = [];
    const types = new Map<string, string>();
    claims.forEach((c) => {
      types.set(c.subject, c.subject_type);
      types.set(c.object, c.object_type);
    });
    for (const [name, t] of types) els.push({ data: { id: name, label: name, color: TYPE_COLORS[t] } });
    claims.forEach((c, i) =>
      els.push({
        data: {
          id: `c${i}`,
          idx: i,
          source: c.subject,
          target: c.object,
          pred: c.predicate,
          color: PRED_COLORS[c.predicate],
          short: c.predicate.replace("_OF", "").toLowerCase(),
        },
      }),
    );
    return els;
  }, []);

  const claim = selected !== null ? claims[selected] : null;
  const pathIds = new Set((path ?? []).map((c) => `c${claims.indexOf(c)}`));

  return (
    <div className="container">
      <div className="page-head">
        <div className="eyebrow">Recorded extraction pilot · static graph</div>
        <h1>The family graph</h1>
        <p className="lead">
          Every edge here is an extracted <b>pilot claim</b>, not an approved Neo4j relationship or an independently established fact.
          These 22 pilot claims were checked against their passages and resolved to canonical names (Hercules → Heracles, Sky → Uranus, Earth → Gaia).
          The deployed graph has no approved family claims.
        </p>
      </div>

      <div className="graph-layout">
        <div>
          <div className="graph-panel">
            <div className="graph-box tall">
              <PathGraph elements={elements} pathIds={pathIds} onTap={(d) => typeof d.idx === "number" && setSelected(d.idx)} />
              <div className="graph-hint">click an edge to see its evidence</div>
            </div>
            <div className="graph-legend">
              {Object.entries(PRED_COLORS).map(([p, c]) => (
                <span key={p}>
                  <i className="dot" style={{ background: c, borderRadius: 2 }} /> {p}
                </span>
              ))}
              {Object.entries(TYPE_LABELS).map(([t, l]) => (
                <span key={t}>
                  <i className="dot" style={{ background: TYPE_COLORS[t] }} /> {l}
                </span>
              ))}
            </div>
          </div>
        </div>

        <aside style={{ display: "grid", gap: 16 }}>
          <div className="card">
            <div className="eyebrow">Multi-hop path</div>
            <p className="small muted" style={{ marginTop: 0 }}>
              How are two figures connected? The same idea as the Phase 6 traversal queries, run here in the browser.
            </p>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              <select className="search" value={from} onChange={(e) => setFrom(e.target.value)}>
                {names.map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
              <select className="search" value={to} onChange={(e) => setTo(e.target.value)}>
                {names.map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </div>
            {path ? (
              <ol style={{ paddingLeft: 18, margin: "8px 0 0", fontSize: ".9rem" }}>
                {path.map((c) => (
                  <li key={claims.indexOf(c)} style={{ marginBottom: 6 }}>
                    <a href="#evidence" onClick={(event) => { event.preventDefault(); setSelected(claims.indexOf(c)); document.getElementById("evidence")?.scrollIntoView(); }}>
                      {describe(c)}
                    </a>{" "}
                    <span className="muted small">({c.reference})</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="small muted" style={{ marginBottom: 0 }}>
                {from === to ? "Pick two different figures." : "No path in the pilot claims. The graph has disconnected families, which is honest: the sources were not mined for every link yet."}
              </p>
            )}
          </div>

          {claim && (
            <div className="card fade-in" id="evidence" key={selected}>
              <div className="eyebrow">Claim evidence</div>
              <h3 style={{ marginBottom: 6 }}>
                {claim.subject} <span style={{ color: PRED_COLORS[claim.predicate], fontFamily: "var(--mono)", fontSize: ".8rem" }}>{claim.predicate}</span>{" "}
                {claim.object}
              </h3>
              <div className="small muted" style={{ marginBottom: 10 }}>
                {claim.reference} · {sourceShort(claim.source_id)}
                {(claim.subject_surface !== claim.subject || claim.object_surface !== claim.object) && (
                  <>
                    <br />
                    Text says: “{claim.subject_surface}”, “{claim.object_surface}” → resolved
                  </>
                )}
              </div>
              {claim.passage_text && (
                <div className="passage-text" style={{ maxHeight: 220 }}>
                  {highlightQuote(claim.passage_text, [claim.subject_surface, claim.object_surface])}
                </div>
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}

function PathGraph({ elements, pathIds, onTap }: { elements: ElementDefinition[]; pathIds: Set<string>; onTap: (d: Record<string, unknown>) => void }) {
  const theme = useTheme();
  // Encode the path as a highlight key the wrapper can apply.
  return (
    <CyGraph
      elements={elements}
      key={theme}
      style={graphStyle(GRAPH_COLORS[theme])}
      layout={{ name: "cose", animate: false, randomize: false, nodeRepulsion: () => 400000, idealEdgeLength: () => 80, nodeOverlap: 40, componentSpacing: 90, gravity: 0.3, numIter: 2500, padding: 30 } as LayoutOptions}
      onTap={onTap}
      pathIds={[...pathIds]}
    />
  );
}
