import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AnswerView from "../components/AnswerView";
import { questions, stats } from "../data";
import { matchQuestion } from "../lib/text";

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
    const m = matchQuestion(t);
    if (m && m.score >= 0.5) setParams({ q: m.q.id });
    else setParams({ ask: t });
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
      />
      <button type="submit" className="btn">
        Ask
      </button>
    </form>
  );

  if (current || asked) {
    const nearest = asked ? matchQuestion(asked) : null;
    return (
      <>
        <div className="ask-bar">
          <div className="container">{form("ask-top", false)}</div>
        </div>
        {current ? (
          <AnswerView key={current.id} q={current} />
        ) : (
          <div className="container" style={{ padding: "48px 24px 64px", maxWidth: 760 }}>
            <div className="callout blue">
              <b>This question is not in the demo set.</b> The public demo is a static site: it replays the 24 questions from the
              evaluated pilot run, with their real answers and evidence. Live answers need the MythosGraph API, planned for Phase 9.
            </div>
            <h2 style={{ fontSize: 18, margin: "28px 0 12px" }}>Closest questions you can open</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, alignItems: "flex-start" }}>
              {[nearest?.q, ...questions.filter((x) => x.id !== nearest?.q.id).slice(0, 4)]
                .filter(Boolean)
                .map((x) => (
                  <button key={x!.id} className="chip" onClick={() => setParams({ q: x!.id })}>
                    {x!.question}
                  </button>
                ))}
            </div>
          </div>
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
            Every answer is generated only from the ancient sources, with citations to the exact passage, the edition it comes from,
            and the figures it connects.
          </p>
          {form("ask-main", true)}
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
            Demo of the evaluated pilot run: {stats.questions} questions with recorded answers. Questions outside the sources are
            declined rather than guessed.
          </p>
        </section>
      </div>

      <div className="container" style={{ paddingBottom: 40 }}>
        <div className="steps">
          <div>
            <div className="eyebrow">01 · Retrieve</div>
            <h2>Semantic search over the texts</h2>
            <p>The question is embedded and matched against {stats.chunks.toLocaleString()} passages in Qdrant. MRR@10 0.782 on 45 labelled questions.</p>
          </div>
          <div>
            <div className="eyebrow">02 · Generate</div>
            <h2>An answer from the evidence only</h2>
            <p>The language model sees six passages and must cite them. If they do not answer the question, it says so.</p>
          </div>
          <div>
            <div className="eyebrow">03 · Verify</div>
            <h2>Citations you can check</h2>
            <p>Each citation resolves to work, translator, edition and the exact passage, shown next to the answer.</p>
          </div>
        </div>
        <div style={{ display: "flex", justifyContent: "center", gap: 24, flexWrap: "wrap", marginTop: 20, fontSize: 14 }}>
          <Link to="/architecture">See the full architecture →</Link>
          <Link to="/results">Pilot results and error log →</Link>
        </div>
      </div>
    </>
  );
}
