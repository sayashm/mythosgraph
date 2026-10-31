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

🚧 Project Status

Current Phase: Phase 3 complete (Tasks 3.1–3.4) — next: Phase 4, Vector RAG

The six canonical local sources pass the shared ingestion audit. The two PDFs also have a separate citation-preserving cleaned view with every exclusion recorded; three chunking strategies were compared on that corpus, and section-aware chunking was selected (see `docs/chunking_comparison.md`). The official corpus has 2131 citation-safe chunks; each one maps back to its passages through character offsets and passes a reproducible quality gate (see `docs/chunk_corpus.md`).

📄 License

A software license will be selected during project setup. Source documents and datasets may have separate licensing requirements.
