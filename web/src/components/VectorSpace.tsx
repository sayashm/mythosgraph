import { useState } from "react";

// Hand-placed 2-D illustration of an embedding space. Positions are
// illustrative, not a projection of the real 768-dimensional vectors.
const DOCS = [
  { id: "d1", x: 140, y: 90, c: "#8b5cf6", t: "Perseus beheaded the Gorgon while she slept" },
  { id: "d2", x: 190, y: 140, c: "#8b5cf6", t: "Athena guided his hand with a bronze shield" },
  { id: "d3", x: 100, y: 170, c: "#8b5cf6", t: "Hermes gave Perseus an adamantine sickle" },
  { id: "d4", x: 470, y: 90, c: "#f59e0b", t: "Heracles choked the Nemean lion" },
  { id: "d5", x: 520, y: 150, c: "#f59e0b", t: "Iolaus burned the hydra's necks" },
  { id: "d6", x: 330, y: 270, c: "#3b82f6", t: "Cronus swallowed his children" },
  { id: "d7", x: 400, y: 300, c: "#3b82f6", t: "Rhea gave Cronus a stone in swaddling clothes" },
];

const QUERIES = [
  { t: "How did Perseus kill Medusa?", x: 160, y: 120 },
  { t: "Who helped against the hydra?", x: 500, y: 125 },
  { t: "How was Zeus saved as a baby?", x: 365, y: 255 },
];

export default function VectorSpace() {
  const [qi, setQi] = useState(0);
  const q = QUERIES[qi];
  const ranked = DOCS.map((d) => ({ ...d, dist: Math.hypot(d.x - q.x, d.y - q.y) })).sort((a, b) => a.dist - b.dist);
  const top = new Set(ranked.slice(0, 3).map((d) => d.id));

  return (
    <div style={{ margin: "16px 0 4px" }}>
      <div className="tabs" style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
        {QUERIES.map((x, i) => (
          <button key={x.t} className={i === qi ? "on" : ""} onClick={() => setQi(i)}>
            {x.t}
          </button>
        ))}
      </div>
      <svg className="vspace" viewBox="0 0 640 340" role="img" aria-label="Illustration of query and passages in embedding space">
        {DOCS.map((d) => (
          <line
            key={`l${d.id}`}
            x1={q.x}
            y1={q.y}
            x2={d.x}
            y2={d.y}
            stroke={top.has(d.id) ? "var(--accent)" : "var(--line-2)"}
            strokeWidth={top.has(d.id) ? 1.6 : 0.8}
            strokeDasharray={top.has(d.id) ? "0" : "3 4"}
            style={{ transition: "all .5s" }}
          />
        ))}
        {DOCS.map((d) => (
          <g key={d.id} style={{ opacity: top.has(d.id) ? 1 : 0.45, transition: "opacity .5s" }}>
            <circle cx={d.x} cy={d.y} r={7} fill={d.c} />
            <text x={d.x + 11} y={d.y + 4} fill="var(--text-2)" fontSize="11" fontFamily="Inter">
              {d.t.length > 36 ? d.t.slice(0, 34) + "…" : d.t}
            </text>
          </g>
        ))}
        <g style={{ transform: `translate(${q.x}px, ${q.y}px)`, transition: "transform .6s cubic-bezier(.2,.8,.2,1)" }}>
          <rect x="-7" y="-7" width="14" height="14" transform="rotate(45)" fill="var(--text)" />
        </g>
        <text x={14} y={326} fill="var(--muted)" fontSize="11" fontFamily="JetBrains Mono">
          illustration · the diamond is the query · blue lines = 3 nearest passages by angle
        </text>
      </svg>
    </div>
  );
}
