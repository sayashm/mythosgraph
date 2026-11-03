import { Fragment, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { questions, sourceById } from "../data";

const medusa = questions.find((q) => q.id === "a07")!;

interface Stage {
  lane: string;
  title: string;
  sub: string;
  planned?: boolean;
  body: string;
  facts: [string, string][];
  file: string;
  code: string;
}

const LANES = ["Indexing · vectors", "Knowledge · graph", "Runtime · question answering"];

const STAGES: Stage[] = [
  {
    lane: LANES[0],
    title: "Sources",
    sub: "PDF · TEI XML · TXT",
    body: "Six editions of three works, each with URL, translator, licence, pinned upstream revision and SHA-256 in one manifest. Nothing enters the pipeline without provenance, and every passage ID derives from a manifest source ID.",
    facts: [
      ["Editions", "6"],
      ["Works", "Theogony, Library, Epitome"],
      ["Validator", "scripts/validate_sources.py"],
    ],
    file: "data/sources.json",
    code: `{
  "source_id": "pseudo_apollodorus_library_frazer_1921_xml",
  "translator": "Sir James George Frazer",
  "format": "xml",
  "license": "CC-BY-SA-4.0",
  "upstream_revision": "a6eb0cc3e6f6…",
  "sha256": "430128c5dcf9…8af58"
}`,
  },
  {
    lane: LANES[0],
    title: "Ingest",
    sub: "Source → Document → Passage",
    body: "Format-specific parsers emit one shared schema. TEI notes become their own passages with a stable parent locator, and Frazer's footnotes in the scanned PDF are separated from the body text by font size.",
    facts: [
      ["Passages", "2,756 (1,695 XML · 942 PDF · 119 TXT)"],
      ["Duplicates / empty", "0 / 0"],
      ["Tests", "error matrix: corrupt, empty, Unicode"],
    ],
    file: "data/processed/apollodorus_library.json",
    code: `{
  "passage_id": "pseudo_apollodorus_library_frazer_1921_xml:2.4.2",
  "reference": "Library 2.4.2",
  "section": "body",
  "language": "en",
  "text": "${medusa.context[0].text?.slice(0, 70)}…"
}`,
  },
  {
    lane: LANES[0],
    title: "Clean + chunk",
    sub: "section-aware",
    body: "Running headers and front matter are removed, each with a logged reason. The chosen section-aware strategy splits text along its own structure into chunks of at most 160 words, and sentences are joined across PDF page breaks.",
    facts: [
      ["Chunks", "2,138"],
      ["Mixed note/body", "0 (fixed-size: 954)"],
      ["Sentence-cut rate", "0.137 after the Frazer footnote fix"],
    ],
    file: "data/chunks/chunk_manifest.json",
    code: `strategy        section_aware
max_words       160
overlap_words   32 (fixed-size comparison only)
chunk_id        ${medusa.context[0].chunk_id}
references      ${medusa.context[0].references.join(", ")}
quality gate    PASS (6 / 6 sources)`,
  },
  {
    lane: LANES[0],
    title: "Embed",
    sub: "embeddinggemma-2",
    body: "Three local embedding models were benchmarked on an Apple M1 with 8 GB against a BM25 baseline. The selected model is cached by text hash, model revision and configuration, so re-running costs nothing.",
    facts: [
      ["MRR@10", "0.744 (BM25 0.536)"],
      ["Vectors", "768-d, float32, unit norm"],
      ["Throughput", "6.1 chunks/s on MPS"],
    ],
    file: "src/mythosgraph/embeddings/store.py",
    code: `model      google/embeddinggemma-2 (pinned revision)
device     mps   batch 8
matrix     2,138 × 768 float32
cache key  text_sha256 + model revision + config`,
  },
  {
    lane: LANES[0],
    title: "Qdrant",
    sub: "768-d · cosine",
    body: "One collection in a Qdrant server running in Docker. Point IDs derive from chunk IDs, so re-indexing is idempotent. Counts, IDs, payloads and vectors are audited after every index run.",
    facts: [
      ["Points", "2,138, no duplicates"],
      ["Search", "3–8 ms"],
      ["Body-only MRR@10", "0.782"],
    ],
    file: "docker-compose.yml",
    code: `collection  chunks__embeddinggemma-2__c3669…
distance    Cosine
vectors     768
payload     source_id, content_kind, references (no text)`,
  },
  {
    lane: LANES[1],
    title: "Extract claims",
    sub: "LLM · quote-only",
    body: "The model proposes PARENT_OF, SIBLING_OF and SPOUSE_OF claims by quoting the passage. Character offsets are anchored by code, never trusted from the model, and inference from outside knowledge is forbidden.",
    facts: [
      ["Predicates", "3 stored, explicit only"],
      ["Pilot", "10 passages, 22 hand-written gold claims"],
      ["Runs", "versioned, content-addressed"],
    ],
    file: "schemas/claim_quotes_v2.schema.json",
    code: `{
  "subject": "Alcmena",
  "predicate": "PARENT_OF",
  "object": "Heracles",
  "evidence": "the valiant son of neat-ankled Alcmena"
}`,
  },
  {
    lane: LANES[1],
    title: "Validate + resolve",
    sub: "spans · aliases",
    body: "Each candidate is checked for schema, entity types, direction, duplicates and that its evidence span really exists. Names resolve through a reviewed registry; ambiguous names stay unresolved instead of being guessed.",
    facts: [
      ["Registry", "17 reviewed entities"],
      ["Aliases", "Hercules → Heracles, Cronos → Cronus"],
      ["Review", "immutable event ledger"],
    ],
    file: "data/entity_registry.json",
    code: `"Hercules"                 → entity:heracles
"Cronos"                   → entity:cronus
"Earth"   (Library 1.1.1)  → entity:gaia
"Cerberus" (Epitome 7.28)  → a different figure`,
  },
  {
    lane: LANES[1],
    title: "Neo4j",
    sub: "claim graph",
    body: "Relations are reified as claims so every graph path carries its evidence. Uniqueness constraints and count reconciliation keep imports idempotent; conflicting accounts are linked, never merged. Built in Phase 6; the live graph holds the six source editions, and claims enter it only after human review.",
    facts: [
      ["Status", "infrastructure done · awaiting reviewed claims"],
      ["Constraints", "Entity, Claim, Passage, Source"],
      ["Queries", "template-only Cypher, depth-bounded"],
      ["Audit", "scans every node and relationship"],
    ],
    file: "docs/graph_schema.md",
    code: `(:Entity)-[:SUBJECT_OF]->(:Claim)-[:OBJECT]->(:Entity)
(:Claim)-[:SUPPORTED_BY]->(:Passage)-[:FROM_SOURCE]->(:Source)
(:Claim)-[:ALTERNATIVE_ACCOUNT]->(:Claim)`,
  },
  {
    lane: LANES[2],
    title: "Question",
    sub: "natural language",
    body: "The question is embedded with the same model as the corpus, so it lands in the same vector space. The hybrid pipeline (Phase 7) also classifies it and links names to curated entities, so relational questions go to the graph first and fall back to vectors when the graph has no evidence.",
    facts: [
      ["Encode", "~50 ms"],
      ["Model load", "15–20 s, once per process"],
      ["Hybrid entry", "scripts/answer_hybrid.py"],
    ],
    file: "scripts/answer.py",
    code: `$ uv run python scripts/answer.py \\
    "${medusa.question}"`,
  },
  {
    lane: LANES[2],
    title: "Retrieve",
    sub: "top 20 → 6",
    body: "Qdrant returns the 20 nearest body chunks. Parallel translations of the same passage are dropped and the best six are labelled C1–C6 for the model.",
    facts: [
      ["Candidates", String(medusa.retrieved_candidates)],
      ["Context", "6 passages"],
      ["Main failure mode", "right passage ranked just below 6"],
    ],
    file: "src/mythosgraph/generation/pipeline.py",
    code: medusa.context
      .map((p) => `${p.label}  ${p.score.toFixed(3)}  ${p.references[0].padEnd(32)} ${sourceById[p.source_id].format.toUpperCase()}${p.cited ? "  cited" : ""}`)
      .join("\n"),
  },
  {
    lane: LANES[2],
    title: "Generate",
    sub: "evidence-only LLM",
    body: "The language model sees only the six passages and must cite them. The output is JSON, validated before it is shown; when the passages do not answer the question, it says so instead of guessing.",
    facts: [
      ["Model", medusa.model.replace(/-\d{4}-\d{2}-\d{2}$/, "")],
      ["Prompt", medusa.prompt_version],
      ["Tokens", `${medusa.usage.input_tokens.toLocaleString()} in / ${medusa.usage.output_tokens} out · ${medusa.seconds} s`],
    ],
    file: "src/mythosgraph/generation/answer.py",
    code: medusa.answer,
  },
  {
    lane: LANES[2],
    title: "Verify citations",
    sub: "resolved [C#]",
    body: "Every label must point to a passage that was in the context, and resolves to author, translator, edition, reference and the exact quoted text. A manual review then judges correctness and faithfulness.",
    facts: [
      ["Automatic checks", "24 / 24 pass"],
      ["Manual review", "20 correct · 2 partly · 2 incorrect"],
    ],
    file: "src/mythosgraph/generation/citations.py",
    code: `[C1] Pseudo-Apollodorus, Library 2.4.2
     tr. J. G. Frazer (1921) · TEI XML · CC BY-SA 4.0
     valid ✓   verdict: ${medusa.verdict}   faithful: ${medusa.faithful}`,
  },
];

function Arrow() {
  return (
    <svg width="18" height="12" viewBox="0 0 18 12" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M1 6h15M11 1l5 5-5 5" />
    </svg>
  );
}

export default function HowItWorks() {
  const [i, setI] = useState(0);
  const [playing, setPlaying] = useState(false);
  const s = STAGES[i];

  useEffect(() => {
    if (!playing) return;
    const t = setTimeout(() => setI((v) => (v + 1) % STAGES.length), 4500);
    return () => clearTimeout(t);
  }, [i, playing]);

  const go = (n: number) => {
    setPlaying(false);
    setI((n + STAGES.length) % STAGES.length);
  };

  return (
    <div className="container">
      <div className="page-head">
        <div className="eyebrow">Architecture</div>
        <h1>From six editions to a cited answer</h1>
        <p className="lead">
          Two offline pipelines build the indexes; one online path answers questions. Select a stage to see what it does and a real
          artifact it produces for the question “{medusa.question}”.
        </p>
      </div>

      <div className="lanes">
        {LANES.map((lane) => (
          <div key={lane}>
            <div className="lane-name">{lane.toUpperCase()}</div>
            <div className="lane-row">
              {STAGES.map((st, k) =>
                st.lane !== lane ? null : (
                  <Fragment key={st.title}>
                    {k > 0 && STAGES[k - 1].lane === lane && <Arrow />}
                    <button
                      type="button"
                      className={`stage-btn ${k === i ? "on" : ""} ${st.planned ? "planned" : ""}`}
                      aria-pressed={k === i}
                      onClick={() => go(k)}
                    >
                      <b>{st.title}</b>
                      <span>{st.sub}</span>
                    </button>
                  </Fragment>
                ),
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="stage-controls">
        <button type="button" className="btn ghost sm" onClick={() => go(i - 1)}>
          Previous
        </button>
        <button type="button" className="btn sm" onClick={() => go(i + 1)}>
          Next stage
        </button>
        <button type="button" className="btn ghost sm" onClick={() => setPlaying((p) => !p)}>
          {playing ? "Pause" : "Play through"}
        </button>
        <span className="mono muted" style={{ fontSize: 12, marginLeft: 8 }}>
          Stage {i + 1} of {STAGES.length}
        </span>
        <span className="progress" aria-hidden="true">
          <i style={{ width: `${((i + 1) / STAGES.length) * 100}%` }} />
        </span>
      </div>

      <div className="stage-detail fade-in" key={i}>
        <div>
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", marginBottom: 8 }}>
            <h2 style={{ margin: 0 }}>{s.title}</h2>
            <span className={`pill ${s.planned ? "warn" : "ok"}`}>{s.planned ? "In progress" : "Implemented"}</span>
          </div>
          <p style={{ color: "var(--text-2)" }}>{s.body}</p>
          <dl className="facts">
            {s.facts.map(([k, v]) => (
              <Fragment key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </Fragment>
            ))}
          </dl>
        </div>
        <div className="code-panel">
          <div className="file">{s.file}</div>
          <pre>{s.code}</pre>
        </div>
      </div>

      <section style={{ marginTop: 24 }}>
        <div className="callout blue">
          See this path end to end on a real question: <Link to={`/?q=${medusa.id}`}>open the Medusa answer</Link> with its evidence
          graph and cited passage.
        </div>
      </section>
    </div>
  );
}
