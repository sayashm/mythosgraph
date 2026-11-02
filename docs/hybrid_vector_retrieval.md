# Hybrid Qdrant retrieval — Task 7.4

```bash
HF_HUB_OFFLINE=1 uv run python scripts/retrieve_vector.py 'Who are the parents of Zeus?' --corpus-root /path/to/mythosgraph --top-k 20
```

Optional flags: --graph-result a JSON output from retrieve_graph.py,
--source-id (repeatable exact manifest IDs), --device cpu/mps and --url.
No answering model is called. The Phase 4 vector baseline is unchanged.

VectorRetriever.from_project audits corpus embeddings, checks the collection
configuration and matching server/local index manifest, and loads canonical
passage/source citation metadata. It uses the same pinned embedding model,
query prompt, normalization and cache key as Phase 4. The encoder is loaded
lazily once per retriever and uses cached local model files. Close the retriever
after use; startup failures also close the Qdrant client. Startup corpus,
configuration and model-loading errors propagate to the caller.

Default retrieval is top 20 body chunks; top_k is bounded 1–100. Explicit source
filters must use known manifest IDs; natural-language source qualifiers are
not automatically translated into filters. Search resolves Qdrant hits to
local chunk text and checks payload text hashes. Every result then gets a full
citation by rebuilding its quoted text from canonical passage spans. A stale
hit or invalid citation rejects the whole result set with invalid_evidence.
Query-time Qdrant HTTP/transport failures return vector_unavailable with a
sanitized error code. Empty search is a distinct empty status.

Results preserve rank, cosine score, chunk/passage IDs, text hash, text and
source/edition citations. Provenance records the collection, embedding cache
key, vector hash and chunk-manifest hash. These are retrieval candidates,
not accepted family claims or validated answers. The live question smoke
returned three citation-verified body hits; that establishes plumbing and
citation integrity, not semantic answer quality.

retrieve_vector honors the graph result for the **same question**. It skips
vector search only for a relational route with nonempty, untruncated graph
evidence and vector_required=false. Narrative/hybrid routes, absent graph
results, empty/failed/unsupported graph retrieval and truncated graph evidence
use vector retrieval. The skip path does not call the encoder or query_points.
The graph retriever now includes the originating question in its result.

This task returns separate graph/vector evidence statuses. It does not fuse,
deduplicate, allocate answer-context budgets or answer the user; Task 7.5
handles context fusion. Relevance and source independence still require later
evaluation. Currently no real graph family claims are approved, so relational
questions normally use vector fallback.

Tests use an in-memory Qdrant collection with an injected encoder to check
retrieval, exact citations, filters, stale data, transport failures and routing.
A live server smoke used the original project's audited corpus and cached
encoder. The older server-own-vector regression assumes local corpus files in
its checkout; it is excluded when running in the isolated worktree, whose
ignored embedding data is absent.
