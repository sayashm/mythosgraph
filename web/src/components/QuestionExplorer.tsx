import { Fragment, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { questions, sourceShort } from "../data";
import type { PilotQuestion } from "../types";

const CATEGORY_LABEL: Record<PilotQuestion["category"], string> = {
  answerable: "Answerable",
  partial: "Partial",
  out_of_scope: "Out of scope",
};

const VERDICT: Record<PilotQuestion["verdict"], { cls: string; label: string; color: string }> = {
  correct: { cls: "ok", label: "Correct", color: "var(--ok)" },
  partially_correct: { cls: "warn", label: "Partly correct", color: "var(--warn)" },
  incorrect: { cls: "bad", label: "Incorrect", color: "var(--bad)" },
};

type Filter = "all" | PilotQuestion["category"];

/** Pilot review browser: every question, its answer, review and context. */
export default function QuestionExplorer() {
  const [filter, setFilter] = useState<Filter>("all");
  const [id, setId] = useState("a15");
  const list = useMemo(() => questions.filter((q) => filter === "all" || q.category === filter), [filter]);
  const q = questions.find((x) => x.id === id) ?? questions[0];
  const count = (c: Filter) => (c === "all" ? questions.length : questions.filter((x) => x.category === c).length);

  return (
    <div className="explorer">
      <div className="q-list">
        <div className="q-filter" role="group" aria-label="Filter questions">
          {(["all", "answerable", "partial", "out_of_scope"] as Filter[]).map((f) => (
            <button key={f} className={filter === f ? "on" : ""} onClick={() => setFilter(f)}>
              {f === "all" ? "All" : CATEGORY_LABEL[f]} {count(f)}
            </button>
          ))}
        </div>
        {list.map((item) => (
          <button key={item.id} className={`q-item ${item.id === q.id ? "on" : ""}`} onClick={() => setId(item.id)}>
            {item.question}
            <span className="meta">
              <i className="dot" style={{ background: VERDICT[item.verdict].color }} />
              {item.id} · {item.work ?? "none"} · {VERDICT[item.verdict].label}
            </span>
          </button>
        ))}
      </div>

      <div className="explorer-main fade-in" key={q.id}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
          <span className={`pill ${VERDICT[q.verdict].cls}`}>{VERDICT[q.verdict].label}</span>
          <span className="pill">{CATEGORY_LABEL[q.category]}</span>
          <span className="pill mono">{q.id}</span>
        </div>
        <h3 style={{ fontSize: 20, marginBottom: 10 }}>{q.question}</h3>
        <p style={{ fontSize: 15, lineHeight: 1.7 }}>
          {q.answer.split(/(\[C\d+\])/g).map((part, i) =>
            /^\[C\d+\]$/.test(part) ? (
              <span key={i} className="cite" style={{ cursor: "default" }}>
                {part.slice(1, -1)}
              </span>
            ) : (
              <Fragment key={i}>{part}</Fragment>
            ),
          )}
        </p>

        <dl className="facts" style={{ marginBottom: 16 }}>
          <dt>Expected (review aid)</dt>
          <dd>
            {q.expected} {q.where && <span className="muted">({q.where})</span>}
          </dd>
          <dt>Faithfulness</dt>
          <dd>{q.faithful === "yes" ? "Faithful to cited passages" : q.faithful === "no" ? "Contains an unsupported claim" : "Minor issue"}</dd>
          <dt>Run</dt>
          <dd className="mono">
            {q.prompt_version} · {q.usage.input_tokens}→{q.usage.output_tokens} tokens · {q.seconds}s
          </dd>
        </dl>

        {q.errors.length > 0 && (
          <div className="callout warn" style={{ marginBottom: 16 }}>
            <div className="callout-title">Error log</div>
            {q.errors.map((e, i) => (
              <div key={i} style={{ marginTop: 4 }}>
                <span className="mono">{e.type}</span> ({e.severity}) · {e.detail}
              </div>
            ))}
          </div>
        )}

        <div className="table-wrap">
          <table style={{ minWidth: 520 }}>
            <thead>
              <tr>
                <th>Label</th>
                <th>Reference</th>
                <th>Edition</th>
                <th className="num">Cosine</th>
                <th>Used</th>
              </tr>
            </thead>
            <tbody>
              {q.context.map((p) => (
                <tr key={p.label}>
                  <td className="mono">{p.label}</td>
                  <td>{p.references.slice(0, 2).join(", ")}</td>
                  <td className="muted">{sourceShort(p.source_id)}</td>
                  <td className="num mono">{p.score.toFixed(3)}</td>
                  <td style={{ color: p.cited ? "var(--accent-text)" : "var(--muted)" }}>{p.cited ? "cited" : "context"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Link to={`/?q=${q.id}`} className="btn ghost sm" style={{ marginTop: 16 }}>
          Open with evidence graph and sources →
        </Link>
      </div>
    </div>
  );
}
