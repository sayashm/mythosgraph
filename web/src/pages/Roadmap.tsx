type Status = "done" | "active" | "planned";

const PHASES: { n: number; name: string; status: Status; goal: string; items: string[] }[] = [
  { n: 0, name: "Project setup", status: "done", goal: "Repository, Python 3.12 with uv, Ruff, pytest and CI.", items: ["Reproducible install and green CI", "Secrets kept out of Git"] },
  { n: 1, name: "Data collection", status: "done", goal: "Trustworthy, versioned, traceable sources.", items: ["Six editions with SHA-256, licence and pinned revisions", "Validated source manifest"] },
  { n: 2, name: "Document ingestion", status: "done", goal: "PDF, TEI XML and TXT into one schema.", items: ["2,756 passages, no duplicates or empty text", "Error matrix: corrupt files, Unicode, empty pages"] },
  { n: 3, name: "Text processing", status: "done", goal: "Citation-safe cleaning and chunking.", items: ["Three chunking strategies compared; section-aware chosen", "2,138 chunks with offsets and a quality gate", "Frazer footnotes separated by font size"] },
  { n: 4, name: "Vector RAG", status: "done", goal: "Semantic search and cited baseline answers.", items: ["embeddinggemma-2 selected (MRR@10 0.744)", "Qdrant index with audits; search MRR@10 0.782", "24-question pilot with manual error log: 20 correct"] },
  { n: 5, name: "Knowledge extraction", status: "done", goal: "Structured claims with evidence.", items: ["Entity and relation types, claim JSON schema", "Evidence-only, quote-only extraction prompt", "Entity resolution, validation, provenance and versioned runs"] },
  { n: 6, name: "Knowledge graph", status: "done", goal: "An evidence-backed, idempotent graph in Neo4j.", items: ["Authenticated Neo4j setup, claim graph projection and uniqueness constraints", "Atomic import of reviewed claims with count reconciliation; re-import changes nothing", "Template-only queries, depth-bounded ancestry traversal and a full integrity audit", "The live graph holds the six source editions; claims enter only after human review"] },
  { n: 7, name: "Hybrid RAG", status: "done", goal: "Combine text evidence and graph paths.", items: ["Question routing and entity linking to the curated registry", "Graph retrieval through fixed question plans, with an audited vector fallback", "Context fusion within explicit budgets; cited answers checked against exact quotes", "Reviewed conflicting accounts shown separately; validated JSON response contract 1.0"] },
  { n: 8, name: "Evaluation", status: "done", goal: "A fair comparison of Vector, Graph and Hybrid RAG.", items: ["60 questions: simple, multi-hop, conflicting and unanswerable", "Paired Vector, Graph and Hybrid runs scored for retrieval, answers, citations, latency and estimated cost", "Graph had no approved claims, so its contribution could not be demonstrated", "Local and cloud extraction compared on 100 fixed passages"] },
  { n: 9, name: "Application & portfolio", status: "active", goal: "A usable demo and a case study.", items: ["Local API, live question UI and evidence graph are implemented", "Timeout, no-answer and database failures have distinct messages", "Fresh-checkout run guide, full README and measured case study are available", "Independent fresh-checkout verification remains for phase closure"] },
];

const LABEL: Record<Status, { cls: string; text: string }> = {
  done: { cls: "ok", text: "Done" },
  active: { cls: "accent", text: "In progress" },
  planned: { cls: "", text: "Planned" },
};

export default function Roadmap() {
  const done = PHASES.filter((p) => p.status === "done").length;
  return (
    <div className="container">
      <div className="page-head">
        <div className="eyebrow">Roadmap</div>
        <h1>Ten phases, one honest build</h1>
        <p className="lead">
          Each phase has an exit criterion that has to be met and recorded before the next one starts. {done} of {PHASES.length}{" "}
          phases are closed.
        </p>
      </div>
      <div className="timeline" style={{ ["--progress" as string]: `${((done + 0.5) / PHASES.length) * 100}%`, maxWidth: 820 }}>
        {PHASES.map((p) => (
          <div key={p.n} className={`phase ${p.status}`}>
            <h3>
              <small>PHASE {p.n}</small> {p.name} <span className={`pill ${LABEL[p.status].cls}`}>{LABEL[p.status].text}</span>
            </h3>
            <div className="muted">{p.goal}</div>
            <ul>
              {p.items.map((i) => (
                <li key={i}>{i}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
