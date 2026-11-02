# Reviewed conflicting accounts — Task 7.7

Graph retrieval now follows only explicitly reviewed CONTRADICTS and
ALTERNATIVE_ACCOUNT links from retrieved claim IDs. Both endpoints must be
accepted managed claims, the link managed and its review metadata present.
Each counterpart is independently fetched through the controlled full-evidence
claim query. Missing/ambiguous counterpart evidence marks conflict retrieval
incomplete; it does not produce an unsupported account. The query is fixed,
parameterized and bounded to 100 seed IDs and at most 100 reviewed links,
with one-row lookahead. It runs inside the existing retrieval transaction.

Two additional controlled question forms are supported:

```bash
uv run python scripts/retrieve_graph.py 'Do sources disagree about parents of Heracles?'
uv run python scripts/retrieve_graph.py 'Show conflicting claims about Zeus.'
```

The planner is version 1.1. It retrieves family assertions and their reviewed
links; a question asking for disagreement does not create a new conflict.
Multiple parents/spouses, text similarity or differing names never establish
one automatically. Two claims can also report different attributed accounts
within the same source edition. No link is a declaration of a universal truth.

Fusion version 1.1 prioritizes reviewed conflict pairs within the graph queue
and selects both evidence rows plus review metadata atomically under the
existing character/item budgets. The rendered context includes conflicts and
still obeys its exact character cap. If a pair cannot fit, its conflict section
is omitted with explicit retrieved/included counts and incomplete=true;
individually useful direct claims may still appear. An ancestry path containing
both members of a known reviewed pair is withheld as incompatible_account_path.
This does not detect every possible incompatibility among unlinked claims.

Generation prompt hybrid-answer-1.1 receives reviewed conflict metadata as
untrusted evidence data. A deterministic conflicts array in the generation
record presents each link with two separate accounts: label, claim ID,
subject/predicate/object, evidence/attribution, passage, source and review.
The section exists independently of model prose, including when the model
output is invalid. Exact citations and attribution are retained; no model is
asked to choose which genealogy is true. Source statements must keep linked
accounts in separate statements; a statement/derived path citing both members
of a reviewed pair fails validation. Separate statements citing either account
remain valid subject to the existing schema/quote/path checks.

conflict_summary distinguishes checked from not_checked retrieval, reports
retrieved/included counts and truncation, and declares reviewed_links_only
scope. An empty conflicts array does not mean all sources agree, particularly
when no approved family data exists or conflict retrieval was incomplete.
Vector-only disagreements without reviewed links are not automatically added
to this structured conflict section; they remain source evidence for human
review. Semantic entailment and reviewer authentication remain outside these
structural checks.

Current production graph still has six book catalog nodes and no approved
family claims or account links. Tests use synthetic accepted assertions and
reviewed links in a rolled-back transaction. They cover counterpart fetching,
both link kinds, separate account presentation, prevention of model merging,
budget omission, unreviewed multiple parents and incompatible ancestry.
No real claims were approved and no paid model calls were made.

Existing fused contexts without conflict fields remain readable by generation;
they report conflict retrieval as not_checked. New vector/fusion result files
must retain their question binding. Task 7.8 defines the final public response
contract around these evidence and conflict records.
