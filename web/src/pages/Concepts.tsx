import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { CONCEPTS, GROUPS } from "../content/concepts";
import VectorSpace from "../components/VectorSpace";

export default function Concepts() {
  const [q, setQ] = useState("");
  const list = useMemo(() => {
    const s = q.trim().toLowerCase();
    if (!s) return CONCEPTS;
    return CONCEPTS.filter((c) => `${c.term} ${c.aka ?? ""} ${c.group} ${c.points.join(" ")} ${c.oursPoints.join(" ")}`.toLowerCase().includes(s));
  }, [q]);

  return (
    <div className="container">
      <div className="page-head">
        <div className="eyebrow">Terminology</div>
        <h1>The concepts behind MythosGraph</h1>
        <p className="lead">
          Each term has two halves: the general theory, and exactly how this project uses it, with the real numbers from its
          experiments.
        </p>
      </div>

      <div className="docs">
        <nav className="toc" aria-label="Concepts index">
          {GROUPS.map((g) => (
            <div key={g}>
              <div className="toc-group">{g}</div>
              {CONCEPTS.filter((c) => c.group === g).map((c) => (
                <Link key={c.id} to={{ hash: `#${c.id}` }}>
                  {c.term}
                </Link>
              ))}
            </div>
          ))}
        </nav>

        <div className="docs-main">
          <label htmlFor="concept-filter" className="sr-only">
            Filter concepts
          </label>
          <input id="concept-filter" className="search" placeholder="Filter terms… (e.g. cosine, Neo4j, chunk)" value={q} onChange={(e) => setQ(e.target.value)} />
          {list.length === 0 && <p className="muted">No term matches “{q}”.</p>}
          {list.map((c) => (
            <article key={c.id} id={c.id} className="concept">
              <div className="concept-head">
                <h2 style={{ margin: 0 }}>{c.term}</h2>
                {c.aka && <span className="tag">{c.aka}</span>}
                <span className="pill accent" style={{ marginLeft: "auto" }}>
                  {c.phase}
                </span>
              </div>
              <p className="lead" style={{ fontSize: 16, marginTop: 12, maxWidth: 760 }}>
                {c.theory}
              </p>
              {c.id === "embeddings" && <VectorSpace />}
              <div className="two">
                <div className="box">
                  <h4>In theory</h4>
                  <ul>
                    {c.points.map((p) => (
                      <li key={p}>{p}</li>
                    ))}
                  </ul>
                </div>
                <div className="box ours">
                  <h4>In MythosGraph</h4>
                  <p style={{ marginTop: 0 }}>{c.ours}</p>
                  <ul>
                    {c.oursPoints.map((p) => (
                      <li key={p}>{p}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
