# Bounded evidence context — Task 7.5

```bash
uv run python scripts/fuse_context.py 'Who are parents of Zeus?' --graph-result graph.json --vector-result vector.json --max-chars 12000 --max-items 12
```

Inputs are outputs of retrieve_graph.py and retrieve_vector.py for the same
exact question. Both channels bind their outputs to the question; mismatched
or older unbound result files fail rather than silently mixing evidence.
Only evidence-status inputs contribute units. Upstream statuses, plan,
provenance and errors remain available outside the rendered context.

Fusion version 1.0 alternates graph and vector candidate groups in retrieval
order, graph first for relational/hybrid routes and vector first for narrative.
Vector candidates are ordered by rank. Graph claims deduplicate by claim ID;
conflicting content under one ID is rejected. Separate source assertions and
attributed alternatives keep separate claim units. Identical vector text is
stored once by verified text hash, retaining all chunk/rank/score/citation
origins. Near-duplicate text is not merged, so distinct wording and qualifiers
cannot disappear through a similarity heuristic. A graph claim and a vector
passage remain distinct representations even if their quoted words overlap;
claim semantics and the surrounding passage serve different context purposes.

Each graph unit retains the complete evidence row. Each vector unit retains
its complete text and citations. Shared claims in ancestry paths reuse stable
G:claim-ID evidence references. Paths are marked derived and checked for
parent orientation, endpoint sequence, cycles and the six-generation bound.
An ancestry/common-ancestor group is included only if all supporting claims
and path descriptors fit; no broken partial path is rendered.

The budget counts exact Python characters in the compact JSON returned as
rendered_context, including all evidence/citation fields and path descriptors.
Defaults: 12,000 characters and 12 evidence units; supported ranges are
128–100,000 characters and 1–50 units. Oversized groups are omitted intact,
then smaller groups may still be selected. Quotes are never sliced, avoiding
invalid offsets. omitted records retain evidence IDs and reason. incomplete
signals budget omissions, upstream truncation, unavailable/invalid evidence or
entity clarification requirements. Depth/rank search bounds still apply even
when incomplete is false; this is not an exhaustive genealogy guarantee.

The character cap applies to rendered_context, not the full diagnostic output,
question, future system prompt or model token count. Task 7.6 must reserve its
own prompt/output token budget and treat the JSON as untrusted source data.
Current fusion trusts the upstream evidence verification contract; it does not
re-run the canonical corpus audit or independently adjudicate relation truth.
No answer is generated and no graph approval/data changes occur.

Tests exercise stable selection, character/item limits, duplicate origin
retention, conflicting assertions, shared/atomic paths, invalid paths,
question binding, bad hashes, failure metadata and input immutability. The
CLI can fuse saved files offline; no model/database call is required.

Task 7.7 update: fusion 1.1 includes budgeted reviewed-conflict pairs and
withholds ancestry paths containing both linked accounts. See
conflict_presentation.md for completeness and presentation rules.
