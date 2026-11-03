import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import QuestionExplorer from "../components/QuestionExplorer";
import { questions, stats } from "../data";

const EMBED = [
  { name: "BM25 (keyword baseline)", mrr: 0.536, hit5: 0.733, dim: "–", params: "–" },
  { name: "bge-small-en-v1.5", mrr: 0.481, hit5: 0.644, dim: "384", params: "33M" },
  { name: "Qwen3-Embedding-0.6B", mrr: 0.67, hit5: 0.822, dim: "1024", params: "596M" },
  { name: "embeddinggemma-2", mrr: 0.744, hit5: 0.911, dim: "768", params: "744M", best: true },
];

const CHUNKING = [
  ["Chunks", "1,984", "1,924", "2,176"],
  ["Sentence cut (start or end)", "0.975", "0.230", "0.212"],
  ["Chunks mixing notes and body", "954", "449", "0"],
  ["Chunks crossing a structural group", "1,063", "488", "0"],
  ["Redundancy (chunk words / passage words)", "1.249", "1.0", "1.0"],
];

function Bars({ rows, max, fmt }: { rows: { label: string; value: number; best?: boolean }[]; max: number; fmt: (v: number) => string }) {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setOn(true), 80);
    return () => clearTimeout(t);
  }, []);
  return (
    <div className="bars">
      {rows.map((r) => (
        <div key={r.label} className={`bar-row ${r.best ? "best" : ""}`}>
          <span className={r.best ? "" : "muted"}>{r.label}</span>
          <div className="bar-track">
            <i style={{ width: on ? `${(r.value / max) * 100}%` : 0 }} />
          </div>
          <span className="mono" style={{ textAlign: "right" }}>
            {fmt(r.value)}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function Results() {
  const cats = ["answerable", "partial", "out_of_scope"] as const;
  const label = { answerable: "Answerable", partial: "Partly answerable", out_of_scope: "Out of scope" };
  const errorCounts = new Map<string, number>();
  for (const q of questions) for (const e of q.errors) errorCounts.set(e.type, (errorCounts.get(e.type) ?? 0) + 1);
  const errors = [...errorCounts.entries()].sort((a, b) => b[1] - a[1]);
  const secs = questions.map((q) => q.seconds).sort((a, b) => a - b);
  const inTok = questions.reduce((s, q) => s + q.usage.input_tokens, 0);
  const outTok = questions.reduce((s, q) => s + q.usage.output_tokens, 0);

  return (
    <div className="container">
      <div className="page-head">
        <div className="eyebrow">Evaluation</div>
        <h1>What the experiments showed</h1>
        <p className="lead">
          These pilot and retrieval results come from the project's own benchmark reports. The later 60-question paired evaluation
          and its limits are summarized in the <Link to="/case-study">case study</Link>.
        </p>
      </div>

      <div className="metrics">
        <div className="metric">
          <b>{stats.sources}</b>
          <span>source editions</span>
          <small>TXT · TEI XML · PDF</small>
        </div>
        <div className="metric">
          <b>{stats.chunks.toLocaleString()}</b>
          <span>citation-safe chunks</span>
          <small>section-aware, 160 words</small>
        </div>
        <div className="metric">
          <b>0.782</b>
          <span>MRR@10, semantic search</span>
          <small>45 labelled queries</small>
        </div>
        <div className="metric">
          <b>
            {stats.correct} / {stats.questions}
          </b>
          <span>pilot answers correct</span>
          <small>coding-agent review</small>
        </div>
        <div className="metric">
          <b>9 / 9</b>
          <span>unanswerable parts declined</span>
          <small>no invented facts</small>
        </div>
      </div>

      <section>
        <h2>Answer pilot</h2>
        <p className="muted">24 questions, gpt-5.4-mini, prompt answer-v3, six retrieved passages per question, with coding-agent review of every answer.</p>
        <div className="grid grid-2" style={{ alignItems: "start" }}>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Category</th>
                  <th className="num">Qs</th>
                  <th className="num">Correct</th>
                  <th className="num">Partly</th>
                  <th className="num">Incorrect</th>
                </tr>
              </thead>
              <tbody>
                {cats.map((c) => {
                  const qs = questions.filter((q) => q.category === c);
                  return (
                    <tr key={c}>
                      <td>{label[c]}</td>
                      <td className="num">{qs.length}</td>
                      <td className="num" style={{ color: "var(--ok)" }}>
                        {qs.filter((q) => q.verdict === "correct").length}
                      </td>
                      <td className="num" style={{ color: "var(--warn)" }}>
                        {qs.filter((q) => q.verdict === "partially_correct").length}
                      </td>
                      <td className="num" style={{ color: "var(--bad)" }}>
                        {qs.filter((q) => q.verdict === "incorrect").length}
                      </td>
                    </tr>
                  );
                })}
                <tr className="best">
                  <td>
                    <b>All</b>
                  </td>
                  <td className="num">{questions.length}</td>
                  <td className="num">{questions.filter((q) => q.verdict === "correct").length}</td>
                  <td className="num">{questions.filter((q) => q.verdict === "partially_correct").length}</td>
                  <td className="num">{questions.filter((q) => q.verdict === "incorrect").length}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="card">
            <h3>Errors by type</h3>
            <Bars rows={errors.map(([t, n]) => ({ label: t.replace(/_/g, " "), value: n, best: n === errors[0][1] }))} max={errors[0]?.[1] ?? 1} fmt={(v) => String(v)} />
            <p className="small muted" style={{ marginTop: 14, marginBottom: 0 }}>
              Context selection missed useful retrieved passages in this pilot. The later paired run also found answer-meaning
              and attribution errors. <Link to="/case-study">Read the full analysis →</Link>
            </p>
          </div>
        </div>
        <div className="grid grid-4" style={{ marginTop: 20 }}>
          <div className="card">
            <div className="eyebrow">Refusals</div>
            <h3>9 / 9</h3>
            <p className="small muted" style={{ margin: 0 }}>out-of-scope questions and unanswerable parts correctly declined</p>
          </div>
          <div className="card">
            <div className="eyebrow">Invented facts</div>
            <h3>0</h3>
            <p className="small muted" style={{ margin: 0 }}>facts from outside the sources in any answer</p>
          </div>
          <div className="card">
            <div className="eyebrow">Latency</div>
            <h3>{secs[Math.floor(secs.length / 2)]} s median</h3>
            <p className="small muted" style={{ margin: 0 }}>model time; Qdrant search 3–8 ms</p>
          </div>
          <div className="card">
            <div className="eyebrow">Tokens</div>
            <h3>{Math.round(inTok / questions.length).toLocaleString()} / {Math.round(outTok / questions.length)}</h3>
            <p className="small muted" style={{ margin: 0 }}>average input / output tokens per answer</p>
          </div>
        </div>
      </section>

      <section>
        <h2>Inspect every answer</h2>
        <p className="muted">All 24 pilot questions with the generated answer, the reviewer's expected answer, the error log and the six passages in context.</p>
        <QuestionExplorer />
      </section>

      <section>
        <h2>Choosing an embedding model</h2>
        <p className="muted">45 hand-labelled questions over the three Perseus TEI sources. MRR@10 (higher is better).</p>
        <div className="grid grid-2" style={{ alignItems: "start" }}>
          <div className="card">
            <Bars rows={EMBED.map((e) => ({ label: e.name, value: e.mrr, best: e.best }))} max={0.8} fmt={(v) => v.toFixed(3)} />
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th className="num">Dim</th>
                  <th className="num">Params</th>
                  <th className="num">hit@5</th>
                </tr>
              </thead>
              <tbody>
                {EMBED.map((e) => (
                  <tr key={e.name} className={e.best ? "best" : ""}>
                    <td>{e.name}</td>
                    <td className="num">{e.dim}</td>
                    <td className="num">{e.params}</td>
                    <td className="num">{e.hit5.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="callout" style={{ marginTop: 16 }}>
          Searching only body text (no scholarly notes) through Qdrant raised MRR@10 from 0.738 to <b>0.782</b>, with hit@5 0.933.
        </div>
      </section>

      <section>
        <h2>Choosing a chunking strategy</h2>
        <p className="muted">Three strategies, 2,188 passages, 160-word budget. Section-aware was selected.</p>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Metric</th>
                <th className="num">Fixed-size</th>
                <th className="num">Recursive</th>
                <th className="num" style={{ color: "var(--accent-text)" }}>
                  Section-aware
                </th>
              </tr>
            </thead>
            <tbody>
              {CHUNKING.map(([m, a, b, c]) => (
                <tr key={m}>
                  <td>{m}</td>
                  <td className="num">{a}</td>
                  <td className="num">{b}</td>
                  <td className="num" style={{ color: "var(--accent-text)" }}>
                    {c}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h2>Extraction pilot</h2>
        <div className="grid grid-3">
          <div className="card">
            <h3>10 passages</h3>
            <p className="muted small">Chosen on purpose: direct relations, tricky spellings (Hercules), and passages where the right answer is “no claim”.</p>
          </div>
          <div className="card">
            <h3>22 gold claims</h3>
            <p className="muted small">Written by hand before any model output was seen, so the labels could not be biased by it.</p>
          </div>
          <div className="card">
            <h3>Typical mistakes</h3>
            <p className="muted small">
              Reversed parentage, a parent inferred from “a liaison and a birth”, and Hera named as Heracles's parent because she
              sent a storm after him. All caught by review; a quote-only schema followed.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
