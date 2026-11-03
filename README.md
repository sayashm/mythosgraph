🏛️ MythosGraph

An Evidence-Grounded Greek Mythology Knowledge System

MythosGraph is an open-source project that aims to explore Greek mythology through a Hybrid Retrieval-Augmented Generation (RAG) system, combining vector search and knowledge graphs.

The system will process historical texts in multiple formats, including PDF, XML, and TXT, to extract mythological entities, identify relationships, and generate evidence-based answers with references to original sources.

🎯 Project Goals

* Build a document ingestion pipeline for PDF, XML, and TXT sources.
* Extract mythological entities and relationships using LLMs.
* Construct a source-aware knowledge graph.
* Implement semantic search using vector embeddings.
* Combine graph retrieval and vector search in a Hybrid RAG architecture.
* Generate answers with traceable source citations.
* Identify and compare conflicting mythological narratives.
* Evaluate Vector RAG, Graph RAG, and Hybrid RAG approaches.

🏗️ Planned Architecture

           PDF / XML / TXT
                  |
           Data Ingestion
                  |
           Text Processing
                  |
          +-------+-------+
          |               |
     Embeddings      LLM Extraction
          |               |
        Qdrant           Neo4j
          |               |
          +-------+-------+
                  |
           Hybrid Retrieval
                  |
                 LLM
                  |
       Answer + Sources + Graph

🛠️ Planned Tech Stack

Component	Technology
Programming Language	Python
PDF Processing	PyMuPDF
XML Processing	lxml
Vector Embeddings	Sentence Transformers
Vector Database	Qdrant
Graph Database	Neo4j
LLM	OpenAI API
Backend	FastAPI
Frontend	React
Graph Visualization	Cytoscape.js
Testing	Pytest

📚 Data Sources

The project plans to use publicly accessible historical texts, including:

* Theogony — Hesiod
* Bibliotheca — Pseudo-Apollodorus
* The Age of Fable — Thomas Bulfinch
* Perseus Digital Library — Ancient Greek literature in TEI XML format

Specific editions, translations, and licensing conditions will be verified before ingestion.

🗺️ Development Roadmap

* Phase 0 — Project Setup
* Phase 1 — Data Collection
* Phase 2 — Document Ingestion
* Phase 3 — Text Processing
* Phase 4 — Vector RAG
* Phase 5 — Knowledge Extraction
* Phase 6 — Knowledge Graph Construction
* Phase 7 — Hybrid RAG
* Phase 8 — Evaluation
* Phase 9 — Application & Portfolio

🔬 Evaluation

The project aims to compare three retrieval approaches:

1. Vector RAG
2. Graph RAG
3. Hybrid RAG

Evaluation will focus on answer correctness, retrieval quality, citation accuracy, relationship extraction, latency, and API cost.

Phase 8 has a [60-question evaluation set](docs/phase8_question_set.md) and
[reviewed answer labels](docs/phase8_ground_truth_review.md). The
[paired baseline run](docs/phase8_baselines.md) records Vector, Graph, and Hybrid
outputs on all 60 questions. [Phase 8 metric scoring](docs/phase8_evaluation_metrics.md)
now covers retrieval, answers, citations, latency, and estimated API cost;
the user-reviewed six-question relation subset is also scored. Full-set
relation gold remains to be built. The [Phase 8 error analysis](docs/phase8_error_analysis.md)
traces the frozen run's validation, retrieval, linking, graph-data, reasoning,
and citation gaps. The deployed graph has no approved claims.

🚧 Project Status

Current Phase: Phase 4, Vector RAG — closed (Task 4.8 pilot done); next: Phase 5, knowledge extraction

The six canonical local sources pass the shared ingestion audit. The two PDFs also have a separate citation-preserving cleaned view with every exclusion recorded; three chunking strategies were compared on that corpus, and section-aware chunking was selected (see `docs/chunking_comparison.md`). The official corpus has 2138 citation-safe chunks; each one maps back to its passages through character offsets and passes a reproducible quality gate (see `docs/chunk_corpus.md`). Three cached embedding models and a BM25 baseline were benchmarked on 45 hand-labelled questions on the M1/8GB laptop; `google/embeddinggemma-2` was selected (MRR@10 0.744 vs 0.536 for BM25, see `docs/embedding_benchmark.md`). All chunks are embedded with it into a validated, cached float32 matrix keyed by text hash, model revision and config (see `docs/embedding_corpus.md`). A Qdrant server in Docker (`docker compose up -d qdrant`, dashboard at http://localhost:6333/dashboard) holds them in a collection with 768 dimensions, Cosine distance and stable point IDs from chunk IDs (see `docs/qdrant_collection.md`), and all chunks are indexed in it with count, duplicate, payload and vector checks (see `docs/qdrant_index.md`). Semantic search through Qdrant (`scripts/search.py`) matches the stored-vector ranking exactly; on the 45 labelled questions it reaches MRR@10 0.738, or 0.782 when only body chunks are searched (see `docs/semantic_search.md`). `scripts/answer.py` answers questions with an OpenAI model from the retrieved passages only, with validated `[C#]` citations and a logged record of model, prompt version, tokens and time (see `docs/grounded_answers.md`). Each cited passage resolves to a full citation (author, title, translator, edition, reference, page/section, passage ID and the exact quoted text), checked against the ingestion output (see `docs/citations.md`). Frazer's footnotes in the Library PDF are now separated from the body text by font size (see `docs/pdf_footnote_fix.md`). A 24-question pilot with a manual error log found 20 correct answers, 2 partly correct and 2 incorrect; all out-of-scope questions were declined (see `docs/pilot_report.md`).

📄 License

A software license will be selected during project setup. Source documents and datasets may have separate licensing requirements.
