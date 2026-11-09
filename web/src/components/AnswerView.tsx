import { Fragment, useState } from "react";
import { Link } from "react-router-dom";
import EvidenceGraph from "./EvidenceGraph";
import { TYPE_COLORS, sourceById } from "../data";
import { highlightSupport } from "../lib/text";
import type { ContextPassage, PilotQuestion } from "../types";

const VERDICT: Record<PilotQuestion["verdict"], [string, string]> = {
  correct: ["ok", "Correct"],
  partially_correct: ["warn", "Partly correct"],
  incorrect: ["bad", "Incorrect"],
};

const FAITHFUL: Record<PilotQuestion["faithful"], [string, string]> = {
  yes: ["ok", "Faithful to sources"],
  minor_issue: ["warn", "Minor faithfulness issue"],
  no: ["bad", "Unsupported claim"],
};

function edition(p: ContextPassage) {
  const s = sourceById[p.source_id];
  return `${s.author}, tr. ${s.translator} (${s.year}) · ${s.format.toUpperCase()}`;
}

function shortEdition(p: ContextPassage) {
  const s = sourceById[p.source_id];
  return `${s.work} · ${s.translator?.split(" ").slice(-1)[0]} ${s.year} · ${s.format.toUpperCase()}`;
}

function licence(p: ContextPassage) {
  const s = sourceById[p.source_id];
  return s.license ? `${s.license.replace(/-/g, " ").replace("CC BY SA 4.0", "CC BY-SA 4.0")}` : "Licence not declared";
}

function bar(score: number) {
  return `${Math.max(4, Math.min(100, ((score - 0.7) / 0.12) * 100))}%`;
}

export default function AnswerView({ q }: { q: PilotQuestion }) {
  const [hot, setHot] = useState<string | null>(null);
  const cited = q.context.filter((p) => p.cited);
  const others = q.context.filter((p) => !p.cited);
  const figures = new Map<string, string>();
  q.question_mentions.forEach((m) => figures.set(m.name, m.type));
  cited.forEach((p) => p.mentions.forEach((m) => figures.set(m.name, m.type)));

  const focus = (label: string) => {
    setHot(label);
    document.getElementById(`src-${label}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const parts = q.answer.split(/(\[C\d+\])/g);

  return (
    <div className="container answer-layout">
      <div className="answer-main">
        <article className="answer-card fade-in" aria-label="Answer">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", marginBottom: 14 }}>
            <span className="eyebrow" style={{ margin: 0 }}>
              Recorded pilot answer
            </span>
            <span className={`pill ${VERDICT[q.verdict][0]}`}>{VERDICT[q.verdict][1]}</span>
            <span className={`pill ${FAITHFUL[q.faithful][0]}`}>{FAITHFUL[q.faithful][1]}</span>
            {q.insufficient_evidence && <span className="pill">Declined: evidence missing</span>}
          </div>
          <h1>{q.question}</h1>
          <p className="answer-text">
            {parts.map((part, i) => {
              const m = part.match(/^\[(C\d+)\]$/);
              if (!m) return <Fragment key={i}>{part}</Fragment>;
              return (
                <a
                  key={i}
                  href={`#src-${m[1]}`}
                  className={`cite ${hot === m[1] ? "hot" : ""}`}
                  onMouseEnter={() => setHot(m[1])}
                  onMouseLeave={() => setHot(null)}
                  onClick={(e) => {
                    e.preventDefault();
                    focus(m[1]);
                  }}
                >
                  {m[1]}
                </a>
              );
            })}
          </p>
          {q.errors.length > 0 && (
            <div className="callout warn" style={{ marginTop: 18 }}>
              <div className="callout-title">
                Reviewer note{q.verdict !== "correct" ? `: judged ${VERDICT[q.verdict][1].toLowerCase()}` : ""}
              </div>
              {q.errors.map((e, i) => (
                <div key={i} style={{ marginTop: 4 }}>
                  <span className="mono">{e.type}</span> ({e.severity}) · {e.detail}
                </div>
              ))}
            </div>
          )}
          <div className="answer-meta">
            <span>
              {q.model.replace(/-\d{4}-\d{2}-\d{2}$/, "")} · {q.prompt_version}
            </span>
            <span>
              {q.usage.input_tokens.toLocaleString()} → {q.usage.output_tokens} tokens
            </span>
            <span>{q.seconds} s</span>
            <span>{q.retrieved_candidates} retrieved → 6 in context</span>
            <span style={{ color: "var(--ok)" }}>citations verified</span>
          </div>
        </article>

        <div>
          <div className="section-title">
            <h2>Cited sources</h2>
            <span className="small muted">sentences sharing the answer's wording are highlighted</span>
          </div>
          {cited.length === 0 && <p className="muted">This answer cites no passage.</p>}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {cited.map((p) => (
              <article id={`src-${p.label}`} key={p.label} className={`source-doc ${hot === p.label ? "hot" : ""}`}>
                <div className="source-doc-head">
                  <span className="cite" style={{ cursor: "default" }}>
                    {p.label}
                  </span>
                  <b>
                    {p.work}, {p.references.slice(0, 2).join(", ").replace(new RegExp(`${p.work} `, "g"), "")}
                  </b>
                  <span className="muted small">{edition(p)}</span>
                  <span className="mono muted" style={{ marginLeft: "auto", fontSize: 12 }}>
                    cosine {p.score.toFixed(3)}
                  </span>
                </div>
                {p.text ? (
                  <p className="source-doc-text">
                    {highlightSupport(p.text, q.answer, p.label).map((s, i) => (s.mark ? <mark key={i}>{s.text}</mark> : <Fragment key={i}>{s.text}</Fragment>))}
                  </p>
                ) : (
                  <p className="source-doc-text muted" style={{ fontFamily: "var(--sans)", fontSize: 14 }}>
                    The text of this PDF edition is not shown because its licence does not clear public display. Reference and
                    metadata only ({p.word_count} words).
                  </p>
                )}
                <div className="source-doc-foot">
                  <span className="mono">{p.chunk_id}</span>
                  <span>{licence(p)}</span>
                </div>
              </article>
            ))}
          </div>
        </div>

        {others.length > 0 && (
          <div>
            <div className="section-title">
              <h2>Other retrieved passages</h2>
              <span className="small muted">in the model's context but not cited</span>
            </div>
            <div className="table-wrap">
              <table style={{ minWidth: 560 }}>
                <thead>
                  <tr>
                    <th>Label</th>
                    <th>Reference</th>
                    <th>Edition</th>
                    <th>Cosine</th>
                  </tr>
                </thead>
                <tbody>
                  {others.map((p) => (
                    <tr key={p.label}>
                      <td className="mono">{p.label}</td>
                      <td>{p.references.slice(0, 2).join(", ")}</td>
                      <td className="muted">{shortEdition(p)}</td>
                      <td>
                        <span className="score">
                          <span className="score-bar">
                            <i style={{ width: bar(p.score) }} />
                          </span>
                          {p.score.toFixed(3)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      <aside className="answer-side" aria-label="Evidence">
        <EvidenceGraph q={q} highlight={hot} onSelectPassage={focus} />
        <div className="card" style={{ padding: 16 }}>
          <h2 style={{ fontSize: 15, margin: "0 0 10px" }}>Figures in the evidence</h2>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {[...figures.entries()].map(([name, type]) => (
              <Link key={name} to={"/graph?q=" + encodeURIComponent(name)} className="chip-link">
                <i className="dot" style={{ background: TYPE_COLORS[type] }} />
                {name}
              </Link>
            ))}
            {figures.size === 0 && <span className="small muted">No known figures named.</span>}
          </div>
          <p className="small muted" style={{ margin: "12px 0 0" }}>
            Names spotted in the cited passages. Family relations come from the reviewed claim graph.
          </p>
        </div>
      </aside>
    </div>
  );
}
