import { useMemo } from "react";
import type { ElementDefinition, LayoutOptions, Stylesheet } from "cytoscape";
import CyGraph from "./CyGraph";
import { TYPE_COLORS, TYPE_LABELS, sourceById } from "../data";
import { GRAPH_COLORS, useTheme } from "../theme";
import type { PilotQuestion } from "../types";

function graphStyle(c: (typeof GRAPH_COLORS)["light"]): Stylesheet[] {
  return [
    {
      selector: "node",
      style: {
        label: "data(label)",
        color: c.muted,
        "font-family": "Inter, sans-serif",
        "font-size": 10,
        "text-valign": "bottom",
        "text-margin-y": 5,
      },
    },
    {
      selector: "node[kind = 'question']",
      style: { shape: "diamond", width: 18, height: 18, "background-color": c.text, label: "" },
    },
    {
      selector: "node[kind = 'passage']",
      style: {
        shape: "round-rectangle",
        width: "mapData(score, 0.6, 0.85, 28, 40)",
        height: 22,
        "background-color": c.panel,
        "border-width": 1.5,
        "border-color": c.line2,
        "text-valign": "center",
        "text-margin-y": 0,
        "font-family": "JetBrains Mono, monospace",
        color: c.muted,
      },
    },
    {
      selector: "node[kind = 'passage'][?cited]",
      style: { "border-color": c.accent, "border-width": 2, "background-color": c.accentSoft, color: c.accentText },
    },
    {
      selector: "node[kind = 'source']",
      style: { shape: "round-rectangle", width: 11, height: 11, "background-color": c.muted, "font-family": "JetBrains Mono, monospace" },
    },
    { selector: "node[kind = 'figure']", style: { width: 11, height: 11, "background-color": "data(color)" } },
    { selector: "node[kind = 'figure'][?asked]", style: { width: 15, height: 15, color: c.text, "font-weight": 600 } },
    { selector: "edge", style: { width: 1, "line-color": c.line, "curve-style": "straight" } },
    { selector: "edge[kind = 'retrieved']", style: { "line-color": c.line2 } },
    { selector: "edge[kind = 'retrieved'][?cited]", style: { "line-color": c.accent, width: 2 } },
    { selector: "edge[kind = 'mentions'][?cited]", style: { "line-color": c.accentLine } },
    { selector: ".faded", style: { opacity: 0.15 } },
    { selector: "node.hot", style: { "border-color": c.accent, "border-width": 3 } },
    { selector: "edge.hot", style: { "line-color": c.accent, width: 2.5 } },
  ];
}

interface Props {
  q: PilotQuestion;
  highlight: string | null;
  onSelectPassage: (label: string) => void;
  height?: number;
}

/**
 * Evidence graph for one answer: question -> retrieved passages -> source
 * editions, and passages -> figures named in them.
 */
export default function EvidenceGraph({ q, highlight, onSelectPassage, height = 400 }: Props) {
  const theme = useTheme();
  const colors = GRAPH_COLORS[theme];

  const elements = useMemo(() => {
    const els: ElementDefinition[] = [];
    const asked = new Set(q.question_mentions.map((m) => m.name));
    els.push({ data: { id: "q", kind: "question", label: "" } });
    const figures = new Map<string, { type: string; asked: boolean }>();
    const sources = new Set<string>();
    for (const p of q.context) {
      const pid = `p:${p.label}`;
      els.push({ data: { id: pid, kind: "passage", label: p.label, score: p.score, cited: p.cited } });
      els.push({ data: { id: `e:q:${pid}`, source: "q", target: pid, kind: "retrieved", cited: p.cited } });
      sources.add(p.source_id);
      els.push({ data: { id: `e:${pid}:s`, source: pid, target: `s:${p.source_id}`, kind: "from" } });
      for (const m of p.mentions.slice(0, 5)) {
        figures.set(m.name, { type: m.type, asked: asked.has(m.name) });
        els.push({ data: { id: `e:${pid}:f:${m.name}`, source: pid, target: `f:${m.name}`, kind: "mentions", cited: p.cited } });
      }
    }
    for (const sid of sources) {
      const s = sourceById[sid];
      els.push({ data: { id: `s:${sid}`, kind: "source", label: `${s?.work} ${s?.format.toUpperCase()}` } });
    }
    for (const [name, f] of figures) {
      els.push({ data: { id: `f:${name}`, kind: "figure", label: name, color: TYPE_COLORS[f.type], asked: f.asked } });
    }
    return els;
  }, [q]);

  return (
    <div className="graph-panel">
      <div className="panel-head">
        <h2>Evidence graph</h2>
        <span className="small muted">question · passages · editions · figures</span>
      </div>
      <div className="graph-box" style={{ height }}>
        <CyGraph
          key={theme}
          elements={elements}
          style={graphStyle(colors)}
          layout={{ name: "cose", animate: false, randomize: false, nodeRepulsion: () => 12000, idealEdgeLength: () => 60, padding: 24 } as LayoutOptions}
          highlight={highlight ? `p:${highlight}` : null}
          onTap={(d) => {
            if (d.kind === "passage") onSelectPassage(String(d.label));
          }}
        />
      </div>
      <div className="graph-legend">
        <span>
          <i className="legend-box cited" /> cited
        </span>
        <span>
          <i className="legend-box" /> retrieved
        </span>
        <span>
          <i className="legend-sq" /> edition
        </span>
        {Object.entries(TYPE_LABELS).map(([t, l]) => (
          <span key={t}>
            <i className="dot" style={{ background: TYPE_COLORS[t] }} /> {l.toLowerCase()}
          </span>
        ))}
      </div>
    </div>
  );
}
