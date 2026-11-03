# Phase 9.4 — live answer and service states

The live UI distinguishes an evidence-backed no-answer from a service failure.
The recorded pilot examples remain available while local services are down.

| Condition | API signal | UI behavior |
|---|---|---|
| Evidence does not support an answer | HTTP 200, `Answer.status=insufficient_evidence`, retrieval completed | "No supported answer found" with selected evidence still inspectable. |
| Graph read unavailable | HTTP 200, `Retrieval.upstream_status.graph=graph_unavailable` | Warns that Neo4j claims were not checked. Vector passages and any validated answer remain visible. A no-answer is marked as incomplete, not as proof of absence. |
| Qdrant read unavailable or evidence invalid | HTTP 200, vector status `vector_unavailable` or `invalid_evidence` | Identifies the failed search/source check. A generic no-answer text is withheld when retrieval failed, while selected evidence remains inspectable and retry is offered. |
| Model timeout | HTTP 504 | Timeout message and manual retry. The server may still be processing the request. |
| Browser request exceeds two minutes | Client abort | Timeout message and manual retry. Aborting the browser request does not guarantee cancellation of server-side work. |
| API or dependency unavailable | HTTP 502/503 or network failure | Names the affected model, graph, search or local API when the response identifies it, and offers retry. |

`/ask` still uses Neo4j as an optional retrieval channel. A graph failure is
therefore normally part of an HTTP 200 response, while `/relations` requires
Neo4j and returns 503 when unavailable. A valid no-answer is not a transport
error, and neither state should be interpreted as evidence that the entire
source corpus lacks an answer.

## Verification

The focused API test confirms that a model timeout returns 504, while an
evidence-free question remains a 200 no-answer. Browser checks with a local
mock API covered the ordinary no-answer, graph fallback with a retained
passage, failed text search, timeout and database HTTP errors, and retry.
A client-level check exercised the browser deadline and 503/504 classification.
No model call or graph import was used for these checks.
