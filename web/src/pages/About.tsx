import { ABOUT } from "../content/about";

export default function About() {
  const links = ABOUT.links.filter((link) => link.url);

  return (
    <div className="container">
      <section className="page-head">
        <div className="about-hero">
          <img className="avatar profile-photo" src={`${import.meta.env.BASE_URL}profile.png`} alt="Portrait of Sajjad Ayashm" />
          <div>
            <div className="eyebrow">About me</div>
            <h1 style={{ marginBottom: 8 }}>{ABOUT.name}</h1>
            {(ABOUT.role || ABOUT.location) && (
              <p className="lead" style={{ marginBottom: 12 }}>
                {ABOUT.role}
                {ABOUT.role && ABOUT.location && " · "}
                {ABOUT.location}
              </p>
            )}
            {links.length > 0 && (
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                {links.map((link) => (
                  <a key={link.label} className="btn ghost" style={{ padding: "6px 14px" }} href={link.url!} target="_blank" rel="noreferrer">
                    {link.label}
                  </a>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>

      <div className={`grid ${ABOUT.bio ? "grid-2" : ""}`} style={{ alignItems: "start" }}>
        {ABOUT.bio && (
          <div className="card">
            <h3>Who I am</h3>
            <p className="muted">{ABOUT.bio}</p>
          </div>
        )}
        <div className="card">
          <h3>Why MythosGraph</h3>
          <p className="muted">
            {ABOUT.why ?? (
              <>
                Myths are a hard test for AI systems: the same figure has several names, the sources disagree, and family trees need
                multi-hop reasoning. That makes them a good place to build a retrieval system that cites everything and admits what
                it does not know.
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
