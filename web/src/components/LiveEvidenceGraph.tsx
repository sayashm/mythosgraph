import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { ElementDefinition, LayoutOptions, Stylesheet } from "cytoscape";
import CyGraph from "./CyGraph";
import { TYPE_COLORS, sourceById } from "../data";
import { GRAPH_COLORS, useTheme } from "../theme";
import type { LiveAnswer, LiveEntity, LiveSource } from "../types";

type Selection =
  | { kind: "evidence"; label: string }
  | { kind: "conflict"; linkId: string }
  | { kind: "entity"; entityId: string }
  | { kind: "edition"; sourceId: string };

const LAYOUT = {
  name: "cose",
  animate: false,
  randomize: false,
  nodeRepulsion: () => 13000,
  idealEdgeLength: () => 75,
  padding: 24,
} as LayoutOptions;

function entityName(entity: LiveEntity | undefined, id: string): string {
  return entity?.canonical_name ?? id.replace(/^entity:/, "").replace(/_/g, " ");
}

function editionIds(source: LiveSource): string[] {
  return source.kind === "graph"
    ? [source.data.source.source_id]
    : [...new Set(source.data.origins.map((origin) => origin.citation.source.source_id))];
}

function sourceDescription(source: LiveSource): string {
  if (source.kind === "graph") {
    const edition = sourceById[source.data.source.source_id];
    return `${source.data.claim.predicate.replace(/_/g, " ").toLowerCase()} · ${edition?.work ?? source.data.source.source_id} ${source.data.passage.reference ?? ""}`;
  }
  return source.data.origins[0]?.citation.display ?? "Retrieved passage";
}

function graphElements(answer: LiveAnswer): ElementDefinition[] {
  const elements: ElementDefinition[] = [{ data: { id: "question", kind: "question", label: "Question" } }];
  const editions = new Set<string>();
  const evidenceLabels = new Set(answer.Sources.map((source) => source.label));
  const entityIds = new Set(answer.Entities.map((entity) => entity.entity_id));

  for (const source of answer.Sources) {
    const evidenceId = `e:${source.label}`;
    elements.push({ data: {
      id: evidenceId,
      kind: source.kind === "graph" ? "claim" : "vector",
      label: source.kind === "graph" ? `${source.label}\n${source.data.claim.predicate.replace(/_OF$/, "").toLowerCase()}` : source.label,
      evidenceLabel: source.label,
      cited: source.used_in_answer,
    } });
    elements.push({ data: { id: `q:${source.label}`, source: "question", target: evidenceId, kind: "retrieved", evidenceLabel: source.label, cited: source.used_in_answer } });
    for (const sourceId of editionIds(source)) {
      if (!editions.has(sourceId)) {
        editions.add(sourceId);
        const edition = sourceById[sourceId];
        elements.push({ data: { id: `s:${sourceId}`, kind: "edition", sourceId, label: edition ? `${edition.work}\n${edition.format.toUpperCase()}` : sourceId } });
      }
      elements.push({ data: { id: `origin:${source.label}:${sourceId}`, source: evidenceId, target: `s:${sourceId}`, kind: "origin", evidenceLabel: source.label } });
    }
  }

  for (const entity of answer.Entities) {
    elements.push({ data: {
      id: `n:${entity.entity_id}`,
      kind: "entity",
      entityId: entity.entity_id,
      label: entityName(entity, entity.entity_id),
      color: TYPE_COLORS[entity.entity_type ?? ""] ?? "#71717a",
    } });
  }
  for (const relation of answer.Relationships) {
    if (!evidenceLabels.has(relation.evidence_label) || !entityIds.has(relation.subject_id) || !entityIds.has(relation.object_id)) continue;
    const claimNode = `e:${relation.evidence_label}`;
    elements.push({ data: { id: `r:${relation.claim_id}:subject`, source: `n:${relation.subject_id}`, target: claimNode, kind: "relation_subject", predicate: relation.predicate, evidenceLabel: relation.evidence_label } });
    elements.push({ data: { id: `r:${relation.claim_id}:object`, source: claimNode, target: `n:${relation.object_id}`, kind: "relation_object", predicate: relation.predicate, evidenceLabel: relation.evidence_label } });
  }
  for (const conflict of answer.Conflicts) {
    const [left, right] = conflict.accounts;
    if (!left || !right || !evidenceLabels.has(left.label) || !evidenceLabels.has(right.label)) continue;
    elements.push({ data: {
      id: `c:${conflict.link_id}`,
      source: `e:${left.label}`,
      target: `e:${right.label}`,
      kind: "conflict",
      linkId: conflict.link_id,
      label: conflict.kind === "CONTRADICTS" ? "contradicts" : "alternative",
    } });
  }
  return elements;
}

function graphStyle(c: (typeof GRAPH_COLORS)["light"]): Stylesheet[] {
  return [
    { selector: "node", style: { label: "data(label)", "font-family": "Inter, sans-serif", "font-size": 10, color: c.text, "text-valign": "bottom", "text-margin-y": 5 } },
    { selector: "node[kind = 'question']", style: { shape: "diamond", width: 22, height: 22, "background-color": c.text, color: c.muted, "font-size": 9 } },
    { selector: "node[kind = 'vector']", style: { shape: "round-rectangle", width: 34, height: 24, "background-color": c.panel, "border-color": c.line2, "border-width": 2, "text-valign": "center", "text-margin-y": 0, color: c.muted, "font-family": "JetBrains Mono, monospace" } },
    { selector: "node[kind = 'claim']", style: { shape: "round-rectangle", width: 64, height: 32, "background-color": c.accentSoft, "border-color": c.accent, "border-width": 2, "text-valign": "center", "text-margin-y": 0, color: c.accentText, "font-family": "JetBrains Mono, monospace", "font-size": 9 } },
    { selector: "node[kind = 'vector'][?cited]", style: { "border-color": c.accent, "background-color": c.accentSoft, color: c.accentText } },
    { selector: "node[kind = 'entity']", style: { width: 19, height: 19, "background-color": "data(color)", "font-weight": 600 } },
    { selector: "node[kind = 'edition']", style: { shape: "round-rectangle", width: 30, height: 20, "background-color": c.line2, "font-size": 9, color: c.muted } },
    { selector: "edge", style: { width: 1.5, "line-color": c.line2, "curve-style": "bezier" } },
    { selector: "edge[kind = 'retrieved'][?cited]", style: { width: 2, "line-color": c.accent } },
    { selector: "edge[kind = 'origin']", style: { "line-style": "dotted", "line-color": c.muted } },
    { selector: "edge[kind = 'relation_subject'], edge[kind = 'relation_object']", style: { width: 2, "line-color": c.accent } },
    { selector: "edge[kind = 'relation_object'][predicate = 'PARENT_OF']", style: { "target-arrow-shape": "triangle", "target-arrow-color": c.accent, "arrow-scale": 0.8 } },
    { selector: "edge[kind = 'conflict']", style: { width: 2, "line-style": "dashed", "line-color": "#dc2626", label: "data(label)", color: "#dc2626", "font-size": 9, "text-background-color": c.sub, "text-background-opacity": 1, "text-background-padding": "2px" } },
    { selector: "node.hot", style: { "border-color": c.text, "border-width": 4 } },
    { selector: "edge.hot", style: { width: 4 } },
    { selector: "node.path", style: { "border-color": "#f59e0b", "border-width": 4 } },
    { selector: "edge.path", style: { width: 4, "line-color": "#f59e0b", "target-arrow-color": "#f59e0b" } },
    { selector: ".faded", style: { opacity: 0.18 } },
  ];
}

export default function LiveEvidenceGraph({ answer, onSelectEvidence, mode = "answer" }: { answer: LiveAnswer; onSelectEvidence: (label: string) => void; mode?: "answer" | "explore" }) {
  const theme = useTheme();
  const elements = useMemo(() => graphElements(answer), [answer]);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [selectedPath, setSelectedPath] = useState<number | null>(null);
  const sourceByLabel = new Map(answer.Sources.map((source) => [source.label, source]));
  const entityById = new Map(answer.Entities.map((entity) => [entity.entity_id, entity]));
  const relationByEvidenceId = new Map(answer.Relationships.map((relation) => [sourceByLabel.get(relation.evidence_label)?.evidence_id, relation]));
  const paths = answer.Retrieval.paths ?? [];
  const activePath = selectedPath === null ? null : paths[selectedPath];
  const pathIds = activePath ? [...new Set(activePath.supporting_paths.flatMap((path) => path.evidence_ids.flatMap((evidenceId) => {
    const relation = relationByEvidenceId.get(evidenceId);
    return relation ? [`r:${relation.claim_id}:subject`, `r:${relation.claim_id}:object`] : [];
  })))] : [];

  const highlight = selection?.kind === "evidence" ? `e:${selection.label}`
    : selection?.kind === "conflict" ? `c:${selection.linkId}`
    : selection?.kind === "entity" ? `n:${selection.entityId}`
    : selection?.kind === "edition" ? `s:${selection.sourceId}` : null;
  const selectedSource = selection?.kind === "evidence" ? sourceByLabel.get(selection.label) : undefined;
  const selectedConflict = selection?.kind === "conflict" ? answer.Conflicts.find((conflict) => conflict.link_id === selection.linkId) : undefined;
  const selectedEntity = selection?.kind === "entity" ? entityById.get(selection.entityId) : undefined;
  const selectedEdition = selection?.kind === "edition" ? sourceById[selection.sourceId] : undefined;

  const handleTap = (data: Record<string, unknown>) => {
    if ((data.kind === "claim" || data.kind === "vector" || data.kind === "retrieved" || data.kind === "origin" || data.kind === "relation_subject" || data.kind === "relation_object") && typeof data.evidenceLabel === "string") {
      setSelection({ kind: "evidence", label: data.evidenceLabel });
    } else if (data.kind === "conflict" && typeof data.linkId === "string") {
      setSelection({ kind: "conflict", linkId: data.linkId });
    } else if (data.kind === "entity" && typeof data.entityId === "string") {
      setSelection({ kind: "entity", entityId: data.entityId });
    } else if (data.kind === "edition" && typeof data.sourceId === "string") {
      setSelection({ kind: "edition", sourceId: data.sourceId });
    }
  };

  return (
    <section className="live-section" aria-label="Live evidence graph">
      <div className="graph-panel">
        <div className="panel-head">
          <h2>{mode === "explore" ? "Source evidence graph" : "Live evidence graph"}</h2>
          <span className="small muted">select a passage, claim, entity or account link</span>
        </div>
        {answer.Sources.length > 0 ? (
          <>
            <div className="graph-box live-graph-box">
              <CyGraph
                key={theme}
                elements={elements}
                style={graphStyle(GRAPH_COLORS[theme])}
                layout={LAYOUT}
                maxZoom={1.4}
                highlight={highlight}
                pathIds={pathIds}
                onTap={handleTap}
              />
            </div>
            <div className="graph-legend">
              <span><i className={mode === "explore" ? "legend-box" : "legend-box cited"} /> {mode === "explore" ? "retrieved passage" : "cited passage"}</span>
              <span><i className="legend-sq" /> edition</span>
              {answer.Relationships.length > 0 && <span><i className="dot" style={{ background: GRAPH_COLORS[theme].accent }} /> accepted claim</span>}
              {answer.Conflicts.length > 0 && <span><i className="legend-line conflict" /> reviewed account link</span>}
            </div>
          </>
        ) : (
          <p className="live-graph-empty">No passage or approved claim was selected, so there is no evidence graph for this {mode === "explore" ? "search" : "answer"}.</p>
        )}
        {answer.Sources.length > 0 && answer.Relationships.length === 0 && (
          <p className="live-graph-note">This {mode === "explore" ? "search" : "response"} has text evidence only. No accepted family claim was retrieved.</p>
        )}
        {paths.length > 0 && (
          <div className="live-graph-paths">
            <b>Derived paths in the response</b>
            {paths.map((path, index) => (
              <button
                key={index}
                type="button"
                className={`chip ${selectedPath === index ? "selected" : ""}`}
                aria-pressed={selectedPath === index}
                onClick={() => setSelectedPath(selectedPath === index ? null : index)}
              >
                Path {index + 1}: {path.supporting_paths.map((support) => support.entity_ids.map((id) => entityName(entityById.get(id), id)).join(" → ")).join(" · ")}
              </button>
            ))}
            <span className="small muted">Paths are derived from cited claims, not a statement by one author.</span>
          </div>
        )}
        {selection && (
          <div className="live-graph-inspector" role="status">
            {selectedSource && (
              <>
                <b>{selectedSource.kind === "graph" ? "Accepted claim" : "Retrieved passage"} [{selectedSource.label}]</b>
                <p>{sourceDescription(selectedSource)}</p>
                <button type="button" className="btn sm" onClick={() => onSelectEvidence(selectedSource.label)}>Open source evidence</button>
              </>
            )}
            {selectedConflict && (
              <>
                <b>{selectedConflict.kind === "CONTRADICTS" ? "Reviewed contradiction" : "Reviewed alternative accounts"}</b>
                <p>{selectedConflict.review.rationale}</p>
                <div className="live-graph-actions">
                  {selectedConflict.accounts.map((account) => (
                    <button key={account.label} type="button" className="btn ghost sm" onClick={() => onSelectEvidence(account.label)}>
                      Open account [{account.label}]
                    </button>
                  ))}
                </div>
              </>
            )}
            {selectedEntity && (
              <>
                <b>{entityName(selectedEntity, selectedEntity.entity_id)}</b>
                <p>{selectedEntity.entity_type ?? "Entity"} · {selectedEntity.entity_id}</p>
                <p className="small muted">Shown only because this entity is an endpoint of selected accepted claims.</p>
              </>
            )}
            {selectedEdition && (
              <>
                <b>{selectedEdition.title}</b>
                <p>{selectedEdition.author} · {selectedEdition.translator} ({selectedEdition.year}) · {selectedEdition.license_status.replace(/_/g, " ")}</p>
                <Link to={`/sources#${selectedEdition.source_id}`}>Open edition details</Link>
              </>
            )}
          </div>
        )}
        {answer.Sources.length > 0 && (
          <div className="live-graph-evidence-list">
            <span className="small muted">Open evidence:</span>
            {answer.Sources.map((source) => (
              <button key={source.label} type="button" className="chip" onClick={() => onSelectEvidence(source.label)}>
                {source.label} · {source.kind === "graph" ? "claim" : "passage"}
              </button>
            ))}
            {answer.Conflicts.map((conflict) => (
              <button key={conflict.link_id} type="button" className="chip" onClick={() => setSelection({ kind: "conflict", linkId: conflict.link_id })}>
                Account link {conflict.accounts.map((account) => account.label).join(" ↔ ")}
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
