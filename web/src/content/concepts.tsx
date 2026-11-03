import type { ReactNode } from "react";

export interface Concept {
  id: string;
  group: string;
  term: string;
  aka?: string;
  phase: string;
  theory: ReactNode;
  points: string[];
  ours: ReactNode;
  oursPoints: string[];
}

export const GROUPS = ["Data", "Retrieval", "Generation", "Knowledge graph", "Evaluation"];

export const CONCEPTS: Concept[] = [
  {
    id: "provenance",
    group: "Data",
    term: "Provenance",
    aka: "source manifest, lineage",
    phase: "Phase 1",
    theory: (
      <>
        Provenance is the record of where a piece of data came from and what happened to it. In a system that claims to cite its
        sources, provenance is not documentation; it is the foundation every answer stands on.
      </>
    ),
    points: [
      "Who wrote, translated and published the text, and under which licence",
      "A cryptographic hash (SHA-256) proves the file has not changed",
      "Upstream revision pins the exact version that was downloaded",
    ],
    ours: (
      <>
        <code>data/sources.json</code> is the single manifest for all six editions. Every passage ID is derived from a manifest
        source ID, never invented by a parser.
      </>
    ),
    oursPoints: [
      "6 sources with URL, translator, year, SHA-256 and licence status",
      "Perseus files pinned to a Git commit; Gutenberg byte-for-byte matched",
      "Licence status kept honest: provisional stays provisional until proven",
    ],
  },
  {
    id: "ingestion",
    group: "Data",
    term: "Document ingestion",
    aka: "parsing, ETL",
    phase: "Phase 2",
    theory: (
      <>
        Ingestion turns heterogeneous files into one shared shape. Each format has its own traps: PDFs have no reading order and
        mix footnotes with body text, XML carries structure in tags, plain text hides structure in line breaks.
      </>
    ),
    points: [
      "Parse each format into a common schema",
      "Keep references (line numbers, sections, pages) through every step",
      "Test the ugly cases: corrupt files, empty pages, Unicode, duplicates",
    ],
    ours: (
      <>
        Three parsers (TEI XML with <code>lxml</code>, PDF with PyMuPDF, TXT) emit the same <code>Source → Document → Passage</code>{" "}
        schema. Frazer's footnotes are separated from body text by font size.
      </>
    ),
    oursPoints: [
      "2,756 passages: 1,695 XML, 942 PDF, 119 TXT",
      "TEI notes become their own passages with a stable parent locator",
      "A deterministic audit checks raw hash → source → document → passage",
    ],
  },
  {
    id: "chunking",
    group: "Data",
    term: "Chunking",
    aka: "text splitting",
    phase: "Phase 3",
    theory: (
      <>
        Embedding models and LLM contexts work best on short, self-contained pieces of text. Chunking splits documents into those
        pieces. <b>Fixed-size</b> chunking cuts every N words; <b>recursive</b> chunking tries paragraph, then sentence boundaries;{" "}
        <b>section-aware</b> chunking respects the document's own structure.
      </>
    ),
    points: [
      "Too large: the vector blurs several topics together",
      "Too small: a chunk loses the context needed to answer",
      "Overlap repeats a few words so ideas are not cut in half",
    ],
    ours: (
      <>
        All three strategies were compared on the same 2,188 passages with a 160-word budget and 32-word overlap. Section-aware
        won on every structural measure.
      </>
    ),
    oursPoints: [
      "0 chunks mixing notes and body (fixed-size: 954)",
      "Sentence-cut rate 0.212 → 0.115 after joining sentences across PDF pages",
      "Each chunk maps back to its passages through character offsets",
    ],
  },
  {
    id: "embeddings",
    group: "Retrieval",
    term: "Embeddings",
    aka: "dense vectors, sentence embeddings",
    phase: "Phase 4",
    theory: (
      <>
        An embedding model maps text to a point in a high-dimensional space so that texts with similar meaning land close
        together. "How did Perseus kill Medusa?" lands near the passage about beheading the Gorgon even if the words differ.
      </>
    ),
    points: [
      "A transformer encoder reads the text and outputs a fixed-length vector",
      "Similarity is usually measured by the cosine of the angle between vectors",
      "Unlike keywords, embeddings match paraphrases and synonyms",
    ],
    ours: (
      <>
        Three local models were benchmarked on an Apple M1 with 8 GB against a BM25 keyword baseline. <code>google/embeddinggemma-2</code>{" "}
        won clearly.
      </>
    ),
    oursPoints: [
      "768 dimensions, float32, unit length",
      "MRR@10 0.744 vs 0.536 for BM25 on 45 labelled questions",
      "Cached by text hash, model revision and config, so nothing is re-embedded",
    ],
  },
  {
    id: "bm25",
    group: "Retrieval",
    term: "BM25",
    aka: "lexical / keyword search",
    phase: "Phase 4",
    theory: (
      <>
        BM25 scores a document by how often the query words appear in it, weighted by how rare each word is in the whole corpus
        (IDF) and normalised by document length. It has no notion of meaning, but it is excellent at exact names.
      </>
    ),
    points: [
      "k1 controls term-frequency saturation; b controls length normalisation",
      "Strong on proper nouns like 'Agamemnon' or 'hydra'",
      "Errors of BM25 and dense search overlap little, so they combine well",
    ],
    ours: (
      <>
        Okapi BM25 (k1 1.5, b 0.75) is the baseline every embedding model had to beat. The Phase 7 hybrid combines graph claims with
        dense passages, so BM25 stays a baseline rather than a retrieval channel.
      </>
    ),
    oursPoints: ["MRR@10 0.536, hit@10 0.844", "Kept as the reference baseline for Phase 8"],
  },
  {
    id: "vector-db",
    group: "Retrieval",
    term: "Vector database",
    aka: "Qdrant, ANN index",
    phase: "Phase 4",
    theory: (
      <>
        A vector database stores embeddings with their metadata and answers "which stored vectors are closest to this one?"
        quickly, usually with an approximate nearest-neighbour index such as HNSW.
      </>
    ),
    points: ["Collections have a fixed dimension and a distance metric", "Payload filters (e.g. body text only) narrow the search", "Stable point IDs make re-indexing idempotent"],
    ours: (
      <>
        Qdrant runs in Docker with one 768-dimensional cosine collection. Point IDs are derived from chunk IDs, and the payload
        carries references but not the text itself.
      </>
    ),
    oursPoints: ["2,138 points, 0 duplicates, audited counts and vectors", "3–8 ms per search", "Body-only filter raises MRR@10 from 0.738 to 0.782"],
  },
  {
    id: "rag",
    group: "Generation",
    term: "Retrieval-Augmented Generation",
    aka: "RAG",
    phase: "Phase 4",
    theory: (
      <>
        RAG answers a question in two steps: <b>retrieve</b> relevant passages, then <b>generate</b> an answer with an LLM that is
        given those passages as context. It grounds the model in a specific corpus and makes answers checkable.
      </>
    ),
    points: ["Reduces hallucination by supplying evidence", "Answers can cite the passages they used", "Quality is capped by retrieval: missing evidence cannot be cited"],
    ours: (
      <>
        <code>GroundedAnswerer</code> retrieves the top 20 body chunks, drops parallel translations of the same passage, keeps 6,
        and asks the model to answer only from them with <code>[C#]</code> citations.
      </>
    ),
    oursPoints: ["24-question pilot: 20 correct, 2 partly correct, 2 incorrect", "All 4 out-of-scope questions correctly declined", "3 of 6 major errors were ranking: the right passage sat just outside the top 6"],
  },
  {
    id: "llm",
    group: "Generation",
    term: "Large language models",
    aka: "LLM",
    phase: "Phases 4–5",
    theory: (
      <>
        An LLM is a transformer trained to predict the next token on vast text. Instruction tuning makes it follow prompts. It is
        fluent, but fluent is not the same as faithful, so it needs constraints, structured outputs and validation.
      </>
    ),
    points: ["Prompt: instructions + context + question", "Structured output: JSON that a schema can validate", "Tokens cost money and time, so they are logged"],
    ours: (
      <>
        A cloud model writes answers and extracts claims; the M1 laptop handles parsing and embedding. Every call logs model
        version, prompt version, tokens and seconds.
      </>
    ),
    oursPoints: ["~1,509 input and ~102 output tokens per answer", "Median 1.2 s per answer", "Prompts forbid outside knowledge and guessed genealogy"],
  },
  {
    id: "citations",
    group: "Generation",
    term: "Grounding & citations",
    aka: "faithfulness, attribution",
    phase: "Phase 4",
    theory: (
      <>
        A grounded answer only states what its evidence supports, and a citation points to exactly that evidence. Checking a
        citation means the label exists, the passage was in the context, and the quoted text resolves.
      </>
    ),
    points: ["Correct ≠ faithful: an answer can be right for the wrong reason", "Misattribution: a fact tied to the wrong person in a multi-person passage", "Refusals should not carry citations"],
    ours: (
      <>
        Each <code>[C#]</code> resolves to author, title, translator, edition, reference, page or section, passage ID and the exact
        quoted text, checked against the ingestion output.
      </>
    ),
    oursPoints: ["All 24 pilot answers passed the automatic checks", "21 of 24 fully faithful in manual review"],
  },
  {
    id: "knowledge-graph",
    group: "Knowledge graph",
    term: "Knowledge graph",
    aka: "Neo4j, property graph",
    phase: "Phase 6",
    theory: (
      <>
        A knowledge graph stores entities as nodes and relations as edges. Questions like "how are Perseus and Heracles related?"
        become path queries, which vector search cannot answer by similarity alone.
      </>
    ),
    points: ["Multi-hop traversal: parent of a parent of…", "Shortest paths and common ancestors", "Explainable: every hop is an edge you can inspect"],
    ours: (
      <>
        Relations are reified as <b>claims</b>: <code>Entity → Claim → Entity</code>, and <code>Claim → Passage → Source</code>. A
        path therefore always carries its evidence. The graph infrastructure is built; claims are imported only after human review.
      </>
    ),
    oursPoints: ["Uniqueness constraints on Entity, Claim, Passage and Source", "Idempotent imports with count reconciliation", "Depth-bounded, template-only Cypher (no free-form queries)", "Integrity audit over every node and relationship"],
  },
  {
    id: "extraction",
    group: "Knowledge graph",
    term: "Knowledge extraction",
    aka: "relation extraction, information extraction",
    phase: "Phase 5",
    theory: (
      <>
        Extraction turns free text into structured triples (subject, predicate, object). An LLM can do this well, but it also
        guesses, reverses directions and imports outside knowledge, so output must be validated against the text.
      </>
    ),
    points: ["Controlled vocabulary of entity and relation types", "Evidence span: the exact characters that state the relation", "Explicit vs inferred: stated relations are kept apart from derived ones"],
    ours: (
      <>
        Three stored predicates: <code>PARENT_OF</code>, <code>SIBLING_OF</code>, <code>SPOUSE_OF</code>. The model may only
        quote; offsets are anchored deterministically, and a 10-passage pilot was reviewed against labels written first.
      </>
    ),
    oursPoints: ["22 hand-written gold claims on 10 passages", "Caught errors like reversed parentage and Hera as Heracles's 'parent'", "Versioned, content-addressed extraction runs"],
  },
  {
    id: "entity-resolution",
    group: "Knowledge graph",
    term: "Entity resolution",
    aka: "alias linking, canonicalisation",
    phase: "Phase 5",
    theory: (
      <>
        Different texts name the same figure differently: Heracles or Hercules, Cronus or Cronos, Sky or Uranus. Entity resolution
        maps those mentions to one canonical node, without merging different figures who share a name.
      </>
    ),
    points: ["Automatic aliases: safe spelling variants", "Contextual aliases: only valid in specific passages", "Ambiguity is kept unresolved rather than guessed"],
    ours: (
      <>
        A small reviewed registry of 17 entities. 'Earth' only resolves to Gaia in the passages where that is certain, and the
        hound Cerberus is kept apart from the person called Cerberus in Epitome 7.28.
      </>
    ),
    oursPoints: ["Heracles ← Hercules, Cronus ← Cronos", "Unknown names stay unresolved"],
  },
  {
    id: "conflicts",
    group: "Knowledge graph",
    term: "Conflicting accounts",
    aka: "claim-level provenance",
    phase: "Phases 5–7",
    theory: (
      <>
        Myths are not consistent. Who was the mother of the Nemean lion? Echidna, or the Chimera, depending on how one reads
        Hesiod. A graph that stores 'facts' would have to pick one; a graph that stores claims can show both.
      </>
    ),
    points: ["Two incompatible claims may coexist", "Each is tied to its own passage and edition", "Answers should present disagreement, not resolve it silently"],
    ours: <>Review events are immutable, and conflicting accounts are linked rather than overwritten. Answers present each reviewed account separately, with its own evidence.</>,
    oursPoints: ["Conflict links preserved through the review ledger", "Response field Conflicts: both accounts, citations and review metadata", "A statement citing both sides of a reviewed pair fails validation"],
  },
  {
    id: "hybrid-rag",
    group: "Knowledge graph",
    term: "Hybrid RAG / GraphRAG",
    aka: "graph + vector retrieval",
    phase: "Phase 7",
    theory: (
      <>
        Hybrid RAG classifies a question (relational, narrative or both), retrieves graph paths and text passages, fuses them into
        one context and generates an answer that cites both kinds of evidence.
      </>
    ),
    points: ["Entity linking finds the figures in the question", "Graph retrieval through fixed Cypher templates", "Context fusion with deduplication and a length budget"],
    ours: <>Built in Phase 7 as a Python pipeline with a validated JSON contract. Phase 8 compared all three routes on the same benchmark; the graph had no approved claims, so that run did not establish a Hybrid advantage.</>,
    oursPoints: ["Routes: relational, narrative or hybrid; graph-first with an audited vector fallback", "Fusion within explicit character and item budgets", "Response schema 1.0: Answer, Sources, Entities, Relationships, Conflicts"],
  },
  {
    id: "mrr",
    group: "Evaluation",
    term: "MRR, hit@k, nDCG",
    aka: "retrieval metrics",
    phase: "Phase 4",
    theory: (
      <>
        <b>hit@k</b>: was a correct passage in the top k? <b>MRR@10</b>: the average of 1/rank of the first correct passage (1.0 if
        always first, 0.5 if always second). <b>nDCG@10</b> also rewards finding several relevant passages near the top.
      </>
    ),
    points: ["Requires hand-labelled relevant passages per question", "Labels must be written independently of model output", "Report per-work breakdowns, not just a single average"],
    ours: <>45 hand-written questions with labelled passages across Theogony, Library and Epitome.</>,
    oursPoints: ["Best: MRR@10 0.782, hit@5 0.933 (body chunks)", "Per-work: Library 0.791, Epitome 0.803, Theogony 0.620"],
  },
  {
    id: "error-analysis",
    group: "Evaluation",
    term: "Error analysis",
    aka: "manual error log",
    phase: "Phase 4–8",
    theory: (
      <>
        A single accuracy number hides why a system fails. An error log classifies each failure (retrieval, linking, extraction,
        reasoning, citation) so the next fix targets the real bottleneck.
      </>
    ),
    points: ["Severity: major vs minor", "Typed errors: context cutoff, misattribution, unsupported inference…", "Turns anecdotes into decisions"],
    ours: <>Every pilot answer was read against its six passages; errors are typed and shown on the Explore page.</>,
    oursPoints: ["Top cause: context cutoff (right passage ranked 10th or 19th)", "Next: reranker, hybrid lexical search, or larger context"],
  },
];
