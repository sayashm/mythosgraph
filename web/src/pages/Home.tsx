import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AnswerView from "../components/AnswerView";
import LiveQuestion from "../components/LiveQuestion";
import { questions, stats } from "../data";

const SUGGESTED = ["a07", "a09", "a05", "a15", "o02"];

function SearchIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="11" cy="11" r="7" />
      <path d="M20 20l-3.5-3.5" />
    </svg>
  );
}

export default function Home() {
  const [params, setParams] = useSearchParams();
  const qid = params.get("q");
  const asked = params.get("ask");
  const current = qid ? questions.find((x) => x.id === qid) : undefined;
  const [draft, setDraft] = useState(current?.question ?? asked ?? "");

  useEffect(() => {
    setDraft(current?.question ?? asked ?? "");
  }, [current, asked]);

  const ask = (text: string) => {
    const t = text.trim();
    if (!t) return;
    setParams({ ask: t });
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    ask(draft);
  };

  const form = (id: string, big: boolean) => (
    <form className="ask-form" role="search" onSubmit={submit}>
      <SearchIcon />
      <label htmlFor={id} className="sr-only">
        Ask a question about Greek mythology
      </label>
      <input
        id={id}
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        placeholder="How did Perseus kill Medusa?"
        autoComplete="off"
        autoFocus={big}
        maxLength={4000}
      />
      <button type="submit" className="btn">
        Ask live
      </button>
    </form>
  );

  if (current || asked) {
    return (
      <>
        <div className="ask-bar">
          <div className="container">{form("ask-top", false)}</div>
        </div>
        {current ? (
          <AnswerView key={current.id} q={current} />
        ) : (
          <LiveQuestion key={asked} question={asked!} />
        )}
      </>
    );
  }

  return (
    <>
      <div className="container">
        <section className="ask-hero">
          <span className="badge-line">
            <i className="dot" style={{ background: "var(--accent)" }} />
            Hesiod and Pseudo-Apollodorus · {stats.sources} editions · {stats.chunks.toLocaleString()} indexed passages
          </span>
          <h1>Ask the Greek myths.</h1>
          <p className="lead">
            Ask the local evidence-backed system a question. Inspect the answer, its cited passages, editions and any reviewed graph claims.
          </p>
          {form("ask-main", true)}
          <p className="small muted" style={{ margin: "22px 0 0" }}>Or open a recorded pilot answer:</p>
          <div className="suggestions">
            {SUGGESTED.map((id) => {
              const x = questions.find((y) => y.id === id)!;
              return (
                <button key={id} type="button" className="chip" onClick={() => setParams({ q: id })}>
                  {x.question}
                </button>
              );
            })}
          </div>
          <p className="small muted" style={{ marginTop: 28 }}>
            Live answers require the local API, Qdrant and a configured answer model. The {stats.questions} recorded pilot answers remain available above.
          </p>
        </section>
      </div>

      <div className="container" style={{ paddingBottom: 40 }}>
        <div className="steps">
          <div>
            <div className="eyebrow">01 · Retrieve</div>
            <h2>Semantic search over the texts</h2>
            <p>The question is embedded and matched against {stats.chunks.toLocaleString()} indexed chunks in Qdrant. MRR@10 0.782 on 45 labelled questions.</p>
          </div>
          <div>
            <div className="eyebrow">02 · Generate</div>
            <h2>An answer from the evidence only</h2>
            <p>The model uses selected evidence and must cite each supported statement. Missing evidence is reported explicitly.</p>
          </div>
          <div>
            <div className="eyebrow">03 · Verify</div>
            <h2>Citations you can check</h2>
            <p>Each citation resolves to a passage and its edition. Structural checks do not replace semantic review.</p>
          </div>
        </div>
        <div style={{ display: "flex", justifyContent: "center", gap: 24, flexWrap: "wrap", marginTop: 20, fontSize: 14 }}>
          <Link to="/architecture">See the full architecture →</Link>
          <Link to="/results">Pilot results and error log →</Link>
          <Link to="/case-study">Read the case study →</Link>
        </div>
      </div>
    </>
  );
}
