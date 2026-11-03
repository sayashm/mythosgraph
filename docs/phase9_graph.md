# Phase 9.3 — live evidence graph

The live answer now includes a Cytoscape graph assembled only from the
validated `/ask` response. It does not read the site's hand-checked pilot
claims or infer family links from passage text.

## Nodes and links

| Visual item | Response field | Meaning |
|---|---|---|
| Question | `question` | The submitted question |
| Passage / claim | `Sources` | One selected evidence unit, labelled `E#`; cited units have an accent border |
| Edition | `Sources[*].data.origins` or graph source | An edition that supplied that evidence |
| Figure | `Entities` | An endpoint of a selected accepted claim |
| Figure → claim → figure | `Relationships` | One source-scoped claim. Only `PARENT_OF` has a direction arrow; sibling and spouse relations are symmetric |
| Dashed claim link | `Conflicts` | An explicitly reviewed contradiction or alternative account, with both claims kept separate |

Selecting an evidence node or its link opens a detail panel with a button to
scroll to its exact `E#` source card. A conflict link opens a panel with both
account labels and the review rationale; each account has its own evidence
button. The evidence buttons under the canvas provide the same access without
using a pointer. Derived ancestry paths from `Retrieval.paths` can be
highlighted; the UI labels them as derived from cited claims rather than as
one author's complete genealogy.

When the response has only vector evidence, the graph shows the question,
passages and editions and explicitly says no accepted family claim was
retrieved. With no selected evidence it shows an empty state. The separate
`/graph` page still demonstrates the hand-checked extraction pilot; those
edges are not silently used as live approved claims. The deployed Neo4j
catalog currently has no approved family claims, so the vector-only state is
the expected live view until semantic review and import occur.

## Verification

`npm --prefix web run build` and `npm --prefix web run lint` pass. Browser
checks used a local mock response with three synthetic claims, a reviewed
alternative-account link and a two-step path. They confirmed path selection,
opening each account's evidence, the vector-only display, and the empty
state. No paid model call or new claim approval was involved.
