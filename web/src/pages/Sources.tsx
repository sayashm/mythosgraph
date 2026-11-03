import { sources } from "../data";

const WORKS = [
  {
    work: "Theogony",
    by: "Hesiod · c. 700 BCE",
    about:
      "A poem of about 1,000 lines on the birth of the cosmos and the gods: from Chaos and Earth through Uranus and Cronus to the reign of Zeus. It is the oldest systematic Greek genealogy of the gods, which makes it the backbone of the family graph.",
  },
  {
    work: "Library",
    by: "Pseudo-Apollodorus · 1st–2nd c. CE",
    about:
      "A prose handbook that retells Greek myth from the gods to the heroes: Perseus, Heracles, Jason, Cadmus. Dense with names and lineages, it often records several versions and says who told them.",
  },
  {
    work: "Epitome",
    by: "Pseudo-Apollodorus · summary of the lost end of the Library",
    about:
      "Byzantine summaries preserving the missing last part of the Library: Theseus, the Trojan War, and the returns of the heroes, including Odysseus and Agamemnon.",
  },
];

const STATUS: Record<string, string> = {
  declared_in_xml: "Licence declared in file",
  provisionally_approved: "Provisionally approved",
  unverified: "Unverified",
};

const READING = [
  {
    group: "Text archives",
    items: [
      ["Perseus Digital Library (canonical-greekLit)", "TEI XML of classical texts, used for Theogony, Library and Epitome", "https://github.com/PerseusDL/canonical-greekLit"],
      ["Project Gutenberg #348", "Evelyn-White's Hesiod translation as plain text", "https://www.gutenberg.org/ebooks/348"],
      ["Internet Archive", "Scanned Frazer Loeb volume and Heumann's translation (PDF)", "https://archive.org"],
    ],
  },
  {
    group: "Methods (papers)",
    items: [
      ["Lewis et al., 2020 — Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", "The paper that named RAG", "https://arxiv.org/abs/2005.11401"],
      ["Robertson & Zaragoza, 2009 — The Probabilistic Relevance Framework: BM25 and Beyond", "The BM25 keyword baseline", "https://doi.org/10.1561/1500000019"],
      ["Reimers & Gurevych, 2019 — Sentence-BERT", "Sentence embeddings with siamese transformers", "https://arxiv.org/abs/1908.10084"],
      ["Edge et al., 2024 — From Local to Global: A Graph RAG Approach", "Graph-based retrieval for LLMs", "https://arxiv.org/abs/2404.16130"],
    ],
  },
  {
    group: "Tools",
    items: [
      ["Qdrant", "Vector database (Docker)", "https://qdrant.tech"],
      ["Neo4j", "Graph database for the claim graph", "https://neo4j.com"],
      ["Sentence Transformers", "Local embedding models", "https://www.sbert.net"],
      ["PyMuPDF · lxml", "PDF and TEI XML parsing", "https://pymupdf.readthedocs.io"],
      ["Cytoscape.js", "Graph visualisation on this site", "https://js.cytoscape.org"],
    ],
  },
];

export default function Sources() {
  return (
    <div className="container">
      <div className="page-head">
        <div className="eyebrow">Resources</div>
        <h1>The library behind the answers</h1>
        <p className="lead">
          Three ancient works in six modern editions. Using two translations of the same text lets the system see where wording
          differs, and keeping the Greek authors apart lets it show where the myths themselves disagree.
        </p>
      </div>

      {WORKS.map((w) => (
        <section key={w.work} style={{ paddingTop: 8 }}>
          <div className="grid work-row">
            <div className="work-label">
              <b>{w.work}</b>
              <div className="muted small" style={{ marginBottom: 10 }}>
                {w.by}
              </div>
              <p className="small" style={{ margin: 0, color: "var(--text-2)" }}>
                {w.about}
              </p>
            </div>
            <div className="grid" style={{ gap: 12 }}>
              {sources
                .filter((s) => s.work === w.work)
                .map((s) => (
                  <div className="card" id={s.source_id} key={s.source_id} style={{ padding: 18, scrollMarginTop: 80 }}>
                    <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginBottom: 10 }}>
                      <b style={{ fontSize: 16 }}>{s.title}</b>
                      <span className="pill accent">{s.format.toUpperCase()}</span>
                      <span className={`pill ${s.license_status === "unverified" ? "bad" : s.license_status === "declared_in_xml" ? "ok" : "warn"}`}>
                        {STATUS[s.license_status] ?? s.license_status}
                      </span>
                    </div>
                    <dl className="kv">
                      <dt>Author</dt>
                      <dd>{s.author}</dd>
                      <dt>Translator</dt>
                      <dd>
                        {s.translator} ({s.year})
                      </dd>
                      <dt>Licence</dt>
                      <dd>{s.license ?? "not declared"}</dd>
                      <dt>Source</dt>
                      <dd>
                        <a href={s.source_url} target="_blank" rel="noreferrer">
                          {s.source_url.replace(/^https?:\/\//, "")}
                        </a>
                      </dd>
                      <dt>On this site</dt>
                      <dd className="muted">{s.text_shown ? "Passage text shown with attribution" : "Reference only, text not shown"}</dd>
                    </dl>
                  </div>
                ))}
            </div>
          </div>
        </section>
      ))}

      <section>
        <h2>Further reading & tools</h2>
        <div className="grid grid-3" style={{ alignItems: "start" }}>
          {READING.map((g) => (
            <div key={g.group} className="card">
              <div className="eyebrow">{g.group}</div>
              <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "grid", gap: 12 }}>
                {g.items.map(([t, d, u]) => (
                  <li key={t}>
                    <a href={u} target="_blank" rel="noreferrer">
                      {t}
                    </a>
                    <div className="small muted">{d}</div>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <p className="small muted" style={{ marginTop: 20 }}>
          Thomas Bulfinch's <i>The Age of Fable</i> was considered as a modern baseline but is not part of the current corpus.
        </p>
      </section>
    </div>
  );
}
