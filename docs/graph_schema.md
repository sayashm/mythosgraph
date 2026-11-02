# Evidence graph schema — Task 6.2

Schema version: 1.0. The graph represents reviewed source assertions.

```mermaid
flowchart LR
    S[Entity: subject] -->|SUBJECT_OF| C[Claim]
    C -->|OBJECT| O[Entity: object]
    C -->|SUPPORTED_BY| P[Passage]
    P -->|FROM_SOURCE| R[Source]
    C -.->|ALTERNATIVE_ACCOUNT / CONTRADICTS| D[Claim]
```

Each Claim has exactly one incoming SUBJECT_OF, one outgoing OBJECT, and one
SUPPORTED_BY passage. Each Passage has exactly one FROM_SOURCE source.
Subject and object IDs must differ. PARENT_OF keeps parent-to-child direction;
SIBLING_OF and SPOUSE_OF sort endpoint IDs while keeping each mention with its
endpoint. The predicate is a Claim property, never an unconditional family
edge. Two source assertions about the same pair retain separate claim IDs.

| Node | Identity | Properties |
|---|---|---|
| Entity | entity_id | canonical_name, entity_type, schema_version |
| Claim | claim_id | predicate, basis, provenance_version, schema_version, subject/object surface text and offsets, evidence text and offsets, optional attribution text and offsets, source and passage hashes, review outcome/reviewer/time/rationale and semantic check booleans |
| Passage | passage_id | document_id, source_id, text_sha256, reference, section, page, schema_version |
| Source | source_id | source_sha256, source_url, schema_version |

Nested objects are flattened into scalar properties for Neo4j. Null optional
properties are omitted. Passage text stays in the audited corpus; evidence
quotes and its text hash permit exact citation verification. Model, prompt,
schema, and usage metadata stay in the intermediate extraction store, linked
through the source-scoped claim ID and review assertion snapshot.

Only the ledger's currently accepted assertions may be projected. Projection
revalidates claim content IDs, review decisions, figure types, predicates,
non-self endpoints and symmetric order. Rejected and unreviewed proposals
remain in intermediate storage. Subsequent review rejection must remove the
claim from the active graph during reconciliation (Task 6.4), while keeping
its review history in storage.

Reviewed account links connect existing accepted Claim nodes, use canonical
claim-ID ordering, and retain reviewer, time and rationale. They never choose
one account as universally true. Multiple parents or spouses do not by
themselves create a conflict link.

A passage_id or source_id with differing hashes/metadata is rejected within
one projection. Schema 1.0 represents one active corpus revision; importing a
new corpus revision requires explicit reconciliation, never last-write-wins
replacement of evidence. Source IDs identify editions/files, not independent
ancient witnesses; parallel translations are not automatically independent
support.

`graph/schema.py` emits validated in-memory node/relationship rows without
writing to Neo4j. Task 6.3 adds uniqueness constraints; Task 6.4 implements
parameterized import and count reconciliation. Constraints alone cannot
express every cardinality or evidence invariant; Task 6.7 audits those.
