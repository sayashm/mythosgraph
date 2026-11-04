import { Fragment, useState } from "react";
import { Link } from "react-router-dom";
import { TYPE_COLORS, sourceById } from "../data";
import type { LiveAnswer, LiveEntity, LiveSource } from "../types";
import LiveEvidenceGraph from "./LiveEvidenceGraph";

function name(entity: LiveEntity | undefined, id: string): string {
  return entity?.canonical_name ?? id.replace(/^entity:/, "").replace(/_/g, " ");
}

function relationVerb(predicate: string): string {
  return {
    PARENT_OF: "is a parent of",
    SIBLING_OF: "is a sibling of",
    SPOUSE_OF: "is a spouse of",
  }[predicate] ?? predicate.toLowerCase().replace(/_/g, " ");
}

function markedText(text: string, quotes: string[]) {
  const spans: { start: number; end: number }[] = [];
  for (const quote of quotes) {
    if (!quote) continue;
    const start = text.indexOf(quote);
    if (start >= 0) spans.push({ start, end: start + quote.length });
  }
  spans.sort((a, b) => a.start - b.start || b.end - a.end);
  const parts = [];
  let cursor = 0;
  for (const span of spans) {
    if (span.start < cursor) continue;
    if (span.start > cursor) parts.push(<Fragment key={`t${cursor}`}>{text.slice(cursor, span.start)}</Fragment>);
    parts.push(<mark key={`m${span.start}`}>{text.slice(span.start, span.end)}</mark>);
    cursor = span.end;
  }
  if (cursor < text.length) parts.push(<Fragment key={`t${cursor}`}>{text.slice(cursor)}</Fragment>);
  return parts;
}

export function SourceCard({ source, answer, hot }: { source: LiveSource; answer: LiveAnswer; hot: boolean }) {
  const quotes = answer.Answer.statements.flatMap((statement) =>
    statement.support_quotes.filter((quote) => quote.label === source.label).map((quote) => quote.text),
  );
  const origins = source.kind === "vector" ? source.data.origins : [];
  const displayOrigin = origins.find((origin) => sourceById[origin.citation.source.source_id]?.text_shown) ?? origins[0];
  const sourceId = source.kind === "graph" ? source.data.source.source_id : displayOrigin?.citation.source.source_id;
  const canShowText = source.kind === "graph"
    ? Boolean(sourceById[sourceId ?? ""]?.text_shown)
    : origins.some((origin) => sourceById[origin.citation.source.source_id]?.text_shown);
  const evidenceText = source.kind === "graph" ? source.data.claim.evidence_text : source.data.text;
  const title = source.kind === "graph"
    ? `${sourceById[sourceId ?? ""]?.work ?? source.data.source.catalog_title ?? sourceId}, ${source.data.passage.reference ?? source.data.passage.passage_id}`
    : displayOrigin?.citation.display ?? source.evidence_id;

  return (
    <article id={`src-${source.label}`} className={`source-doc ${hot ? "hot" : ""}`}>
      <div className="source-doc-head">
        <span className="cite" style={{ cursor: "default" }}>{source.label}</span>
        <b>{title}</b>
        <span className={`pill ${source.used_in_answer ? "accent" : ""}`}>
          {source.used_in_answer ? "Cited in answer" : "Selected evidence"}
        </span>
      </div>
      {canShowText ? (
        <p className="source-doc-text">{markedText(evidenceText, quotes)}</p>
      ) : (
        <p className="source-doc-text muted" style={{ fontFamily: "var(--sans)", fontSize: 14 }}>
          Passage text is hidden for this edition. The source and reference remain available.
        </p>
      )}
      {source.kind === "vector" && origins.length > 0 && (
        <div className="live-origins">
          <b>Edition{origins.length === 1 ? "" : "s"} for this text</b>
          {origins.map((origin) => {
            const edition = sourceById[origin.citation.source.source_id];
            return (
              <div key={origin.chunk_id} className="live-origin">
                <span>{origin.citation.display}</span>
                <span className="muted small">
                  {edition?.license_status.replace(/_/g, " ") ?? "Licence status unknown"} · {origin.chunk_id}
                </span>
              </div>
            );
          })}
        </div>
      )}
      {source.kind === "graph" && (
        <div className="live-origins">
          <b>Reviewed graph claim</b>
          <div className="small muted">{source.data.claim.predicate} · {source.data.claim.claim_id}</div>
          <div className="small muted">{source.data.passage.passage_id}</div>
        </div>
      )}
      <div className="source-doc-foot">
        <span className="mono">{source.evidence_id}</span>
        {sourceId && sourceById[sourceId] && <Link to={`/sources#${sourceId}`}>About this edition and its licence</Link>}
      </div>
    </article>
  );
}

export default function LiveAnswerView({ answer, onRetry }: { answer: LiveAnswer; onRetry: () => void }) {
  const [hot, setHot] = useState<string | null>(null);
  const sources = [...answer.Sources].sort((a, b) => Number(b.used_in_answer) - Number(a.used_in_answer));
  const entities = new Map(answer.Entities.map((entity) => [entity.entity_id, entity]));
  const mentions = answer.Retrieval.entity_linking?.mentions ?? [];

  const focus = (label: string) => {
    setHot(label);
    document.getElementById(`src-${label}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const graphUnavailable = answer.Retrieval.upstream_status.graph === "graph_unavailable";
  const searchUnavailable = answer.Retrieval.upstream_status.vector === "vector_unavailable";
  const invalidEvidence = answer.Retrieval.upstream_status.vector === "invalid_evidence";
  const retrievalFailed = graphUnavailable || searchUnavailable || invalidEvidence;
  const noAnswer = answer.Answer.status === "insufficient_evidence";
  const suppressNoAnswerText = noAnswer && retrievalFailed;
  const answerText = answer.Answer.valid && !suppressNoAnswerText ? answer.Answer.text : null;
  const statusLabel = answer.Answer.status === "answered"
    ? answer.Answer.insufficient_evidence ? "Partial evidence" : "Answered"
    : answer.Answer.status === "invalid_output" ? "Answer withheld" : noAnswer && retrievalFailed ? "Search incomplete" : "No supported answer";

  return (
    <div className="container answer-layout">
      <div className="answer-main">
        <article className="answer-card fade-in" aria-label="Live answer">
          <div className="live-pills">
            <span className="eyebrow" style={{ margin: 0 }}>Live answer</span>
            <span className={`pill ${answer.Answer.status === "answered" ? "accent" : "warn"}`}>{statusLabel}</span>
            {answer.Retrieval.incomplete && <span className="pill warn">Evidence selection incomplete</span>}
          </div>
          <h1>{answer.question}</h1>
          {graphUnavailable && (
            <div className="callout warn live-feedback" role="status">
              <b>Graph database unavailable</b>
              <p className="live-feedback-copy">Neo4j could not be read. Reviewed family claims were not checked for this response; any text evidence below remains available.</p>
            </div>
          )}
          {(searchUnavailable || invalidEvidence) && (
            <div className="callout warn live-feedback" role="status">
              <b>{searchUnavailable ? "Text search unavailable" : "Text evidence could not be verified"}</b>
              <p className="live-feedback-copy">{searchUnavailable
                ? "Qdrant could not be searched, so passages may be missing from this response."
                : "The returned passages failed a source check and were excluded from this response."}</p>
            </div>
          )}
          {noAnswer && (
            <div className="callout warn live-feedback" role="status">
              <b>{retrievalFailed ? "An answer could not be established" : "No supported answer found"}</b>
              <p className="live-feedback-copy">{retrievalFailed
                ? "Evidence retrieval was incomplete. This does not establish that the sources contain no answer."
                : "The selected evidence did not support an answer. You can inspect any passages below or try a more specific question."}</p>
              {retrievalFailed && <button className="btn ghost sm" type="button" onClick={onRetry}>Try again</button>}
            </div>
          )}
          {answerText ? (
            <p className="answer-text">
              {answerText.split(/(\[E[1-9]\d*\])/g).map((part, index) => {
                const match = /^\[(E[1-9]\d*)\]$/.exec(part);
                if (!match) return <Fragment key={index}>{part}</Fragment>;
                return (
                  <a
                    key={index}
                    href={`#src-${match[1]}`}
                    className={`cite ${hot === match[1] ? "hot" : ""}`}
                    onClick={(event) => { event.preventDefault(); focus(match[1]); }}
                  >
                    {match[1]}
                  </a>
                );
              })}
            </p>
          ) : !noAnswer && (
            <div className="callout warn">
              The generated answer did not pass the evidence checks, so its text is withheld. You can still inspect the selected evidence below.
            </div>
          )}
          <div className="answer-meta">
            <span>{answer.Generation.model ?? "No model call"}</span>
            {answer.Generation.prompt_version && <span>{answer.Generation.prompt_version}</span>}
            {answer.Answer.statements.length > 0 ? (
              <>
                <span>Source labels and quotes structurally checked</span>
                <span>Answer meaning has not been manually reviewed</span>
              </>
            ) : (
              <span>No factual statement was returned</span>
            )}
          </div>
        </article>

        <LiveEvidenceGraph answer={answer} onSelectEvidence={focus} />

        <section className="live-section">
          <div className="section-title">
            <h2>Source evidence</h2>
            <span className="small muted">{sources.filter((source) => source.used_in_answer).length} cited · {sources.length} selected</span>
          </div>
          {sources.length ? (
            <div className="live-source-list">
              {sources.map((source) => <SourceCard key={source.label} source={source} answer={answer} hot={hot === source.label} />)}
            </div>
          ) : (
            <p className="muted">No source passage was selected for this question.</p>
          )}
        </section>

        {answer.Relationships.length > 0 && (
          <section className="live-section">
            <div className="section-title"><h2>Reviewed relationships in this answer</h2></div>
            <div className="card live-relations">
              {answer.Relationships.map((relation) => (
                <div key={relation.claim_id}>
                  <b>{name(entities.get(relation.subject_id), relation.subject_id)}</b> {relationVerb(relation.predicate)} <b>{name(entities.get(relation.object_id), relation.object_id)}</b>{" "}
                  <a href={`#src-${relation.evidence_label}`} onClick={(event) => { event.preventDefault(); focus(relation.evidence_label); }}>[{relation.evidence_label}]</a>
                </div>
              ))}
            </div>
          </section>
        )}

        {answer.Conflicts.length > 0 && (
          <section className="live-section">
            <div className="section-title"><h2>Reviewed alternative accounts</h2></div>
            {answer.Conflicts.map((conflict) => (
              <div className="card" key={conflict.link_id}>
                <p className="small muted">{conflict.kind.replace(/_/g, " ").toLowerCase()} · accounts are kept separate</p>
                {conflict.accounts.map((account) => (
                  <p key={account.label}>
                    {name(account.subject, account.subject.entity_id)} {relationVerb(account.predicate)} {name(account.object, account.object.entity_id)}{" "}
                    <a href={`#src-${account.label}`} onClick={(event) => { event.preventDefault(); focus(account.label); }}>[{account.label}]</a>
                  </p>
                ))}
              </div>
            ))}
          </section>
        )}
      </div>

      <aside className="answer-side" aria-label="Entities and retrieval">
        <div className="card">
          <h2 style={{ fontSize: 16 }}>Entities in reviewed claims</h2>
          {answer.Entities.length ? (
            <div className="live-entities">
              {answer.Entities.map((entity) => (
                <div key={entity.entity_id} className="live-entity">
                  <i className="dot" style={{ background: TYPE_COLORS[entity.entity_type ?? ""] ?? "var(--muted)" }} />
                  <div><b>{name(entity, entity.entity_id)}</b><div className="small muted">{entity.entity_type ?? "Entity"} · {entity.entity_id}</div></div>
                </div>
              ))}
            </div>
          ) : (
            <p className="small muted">No accepted graph claim supplied an entity for this answer.</p>
          )}
          {mentions.length > 0 && (
            <div className="live-mentions">
              <h3>Names recognized in the question</h3>
              <p className="small muted">Name matching alone does not establish a relationship.</p>
              {mentions.map((mention, index) => (
                <div key={`${mention.text}-${index}`} className="small">
                  <b>{mention.text}</b> · {mention.status === "resolved" ? mention.entity_id : mention.status.replace(/_/g, " ")}
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="card small">
          <h2 style={{ fontSize: 16 }}>Retrieval</h2>
          <div>Vector: {answer.Retrieval.upstream_status.vector ?? "not checked"}</div>
          <div>Graph: {answer.Retrieval.upstream_status.graph ?? "not checked"}</div>
          <p className="muted" style={{ margin: "10px 0 0" }}>
            <Link to={`/graph?q=${encodeURIComponent(answer.question)}`}>Explore this question&apos;s source evidence</Link> without an answer-model call.
          </p>
        </div>
      </aside>
    </div>
  );
}
