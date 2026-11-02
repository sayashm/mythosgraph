import { ABOUT } from "../content/about";

function Todo({ what }: { what: string }) {
  return <span className="todo">add {what} in src/content/about.ts</span>;
}

export default function About() {
  return (
    <div className="container">
      <section className="page-head">
        <div className="about-hero">
          <div className="avatar">{ABOUT.initials}</div>
          <div>
            <div className="eyebrow">About me</div>
            <h1 style={{ marginBottom: 8 }}>{ABOUT.name}</h1>
            <p className="lead" style={{ marginBottom: 12 }}>
              {ABOUT.role ?? <Todo what="your role" />}
              {ABOUT.location && <span className="muted"> · {ABOUT.location}</span>}
            </p>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              {ABOUT.links.map((l) =>
                l.url ? (
                  <a key={l.label} className="btn ghost" style={{ padding: "6px 14px" }} href={l.url} target="_blank" rel="noreferrer">
                    {l.label}
                  </a>
                ) : (
                  <span key={l.label} className="pill">
                    {l.label}: <Todo what="link" />
                  </span>
                ),
              )}
            </div>
          </div>
        </div>
      </section>

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <div className="card">
          <h3>Who I am</h3>
          <p className="muted">{ABOUT.bio ?? <Todo what="a short bio" />}</p>
        </div>
        <div className="card">
          <h3>Why MythosGraph</h3>
          <p className="muted">
            {ABOUT.why ?? (
              <>
                Myths are a hard test for AI systems: the same figure has several names, the sources disagree, and family trees need
                multi-hop reasoning. That makes them a good place to build a retrieval system that cites everything and admits what
                it does not know. <Todo what="your own reason" />
              </>
            )}
          </p>
        </div>
      </div>

      <section>
        <h3>Skills this project exercises</h3>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {ABOUT.skills.map((s) => (
            <span key={s} className="pill accent" style={{ fontSize: ".86rem", padding: "4px 12px" }}>
              {s}
            </span>
          ))}
        </div>
      </section>

      <section>
        <h3>How I work on this project</h3>
        <div className="grid grid-3">
          <div className="card">
            <div className="eyebrow">Small tasks</div>
            <p className="muted small" style={{ margin: 0 }}>
              Each task has one goal, an explicit list of files, acceptance criteria and an out-of-scope list, and lands on its own
              branch.
            </p>
          </div>
          <div className="card">
            <div className="eyebrow">AI pair programmers</div>
            <p className="muted small" style={{ margin: 0 }}>
              Coding agents (Codex and Claude Code) work in separate Git worktrees, with a shared status document as the source of
              truth and every diff reviewed.
            </p>
          </div>
          <div className="card">
            <div className="eyebrow">Evidence over claims</div>
            <p className="muted small" style={{ margin: 0 }}>
              A phase closes only when its numbers are recorded: counts, hashes, benchmarks, and a written error log.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
