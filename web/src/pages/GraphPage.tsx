import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import LiveEvidenceGraph from "../components/LiveEvidenceGraph";
import { SourceCard } from "../components/LiveAnswerView";
import { exploreLive, LiveRequestError } from "../lib/liveApi";
import type { LiveAnswer } from "../types";

const DEFAULT_QUESTION = "How did Perseus kill Medusa?";

type State =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; evidence: LiveAnswer };

export default function GraphPage() {
  const [params, setParams] = useSearchParams();
  const paramQuestion = params.get("q")?.trim() || DEFAULT_QUESTION;
  const [draft, setDraft] = useState(paramQuestion);
  const [question, setQuestion] = useState(paramQuestion);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<State>({ status: "loading" });
  const [hot, setHot] = useState<string | null>(null);

  useEffect(() => {
    if (paramQuestion !== question) {
      setDraft(paramQuestion);
      setQuestion(paramQuestion);
      setHot(null);
      setState({ status: "loading" });
    }
  }, [paramQuestion, question]);

  useEffect(() => {
    const controller = new AbortController();
    exploreLive(question, controller.signal)
      .then((evidence) => {
        if (!controller.signal.aborted) setState({ status: "ready", evidence });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setState({
          status: "error",
          message: error instanceof LiveRequestError ? error.message : "The local evidence service could not be read.",
        });
      });
    return () => controller.abort();
  }, [question, attempt]);

  const search = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const next = draft.trim();
    if (!next) return;
    setParams({ q: next });
    setQuestion(next);
    setHot(null);
    setState({ status: "loading" });
    setAttempt((value) => value + 1);
  };

  const focus = (label: string) => {
    setHot(label);
    document.getElementById("src-" + label)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const evidence = state.status === "ready" ? state.evidence : null;
  const passages = evidence?.Sources.filter((source) => source.kind === "vector").length ?? 0;
  const claims = evidence?.Relationships.length ?? 0;
  const graphStatus = evidence?.Retrieval.upstream_status.graph;
  const graphUnavailable = evidence?.Retrieval.upstream_status.graph === "graph_unavailable";
  const textUnavailable = evidence?.Retrieval.upstream_status.vector === "vector_unavailable";
  const editionIds = new Set(evidence?.Sources.flatMap((source) => source.kind === "graph"
    ? [source.data.source.source_id]
    : source.data.origins.map((origin) => origin.citation.source.source_id)) ?? []);

  return (
    <div className="container graph-explorer">
      <div className="page-head">
        <div className="eyebrow">Live corpus · evidence explorer</div>
        <h1>Explore the source graph</h1>
        <p className="lead">
          Search the local mythology corpus and inspect how passages connect to their editions. Reviewed family claims appear
          only when the live graph has accepted evidence for your question.
        </p>
      </div>

      <form className="graph-query-form card" onSubmit={search}>
        <label htmlFor="graph-query">Ask about a figure, relationship or account</label>
        <div className="graph-query-controls">
          <input
            id="graph-query"
            className="search"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            maxLength={4000}
            required
          />
          <button type="submit" className="btn">Search evidence</button>
        </div>
        <p className="small muted">This search reads the local Qdrant index and approved Neo4j claims when available. It does not call an answer model.</p>
      </form>

      {state.status === "loading" && (
        <div className="card graph-explorer-state" role="status">
          Searching the source corpus… The first search may take longer while the local embedding model loads.
        </div>
      )}
      {state.status === "error" && (
        <div className="callout warn graph-explorer-state" role="alert">
          <b>Evidence search is unavailable</b>
          <p>{state.message}</p>
          <button className="btn ghost sm" type="button" onClick={() => { setState({ status: "loading" }); setAttempt((value) => value + 1); }}>Try again</button>
        </div>
      )}

      {evidence && (
        <>
          <div className="metrics graph-explorer-metrics">
            <div className="metric"><b>{passages}</b><span>selected passages</span><small>from the current corpus</small></div>
            <div className="metric"><b>{claims}</b><span>selected family claims</span><small>approved evidence only</small></div>
            <div className="metric"><b>{editionIds.size}</b><span>source editions</span><small>linked to selected evidence</small></div>
          </div>
          {(graphUnavailable || textUnavailable) && (
            <div className="callout warn graph-explorer-notice" role="status">
              {graphUnavailable && <p>Neo4j is unavailable, so approved family claims could not be checked. Retrieved text remains visible below.</p>}
              {textUnavailable && <p>Text search is unavailable, so the passage view may be incomplete.</p>}
            </div>
          )}
          {(graphStatus === "unsupported" || graphStatus === "no_entity") && (
            <p className="small muted graph-explorer-notice">The graph planner did not run a family-claim query for this wording; the passages below come from text search.</p>
          )}
          <LiveEvidenceGraph answer={evidence} onSelectEvidence={focus} mode="explore" />
          <section className="live-section" aria-label="Source evidence">
            <div className="section-title">
              <h2>Source evidence</h2>
              <span className="small muted">{evidence.Sources.length} selected items · no answer generated</span>
            </div>
            {evidence.Sources.length ? (
              <div className="live-source-list">
                {evidence.Sources.map((source) => <SourceCard key={source.label} source={source} answer={evidence} hot={hot === source.label} />)}
              </div>
            ) : (
              <p className="muted">No evidence was selected for this search. Try another name or a more specific question.</p>
            )}
          </section>
          <div className="callout blue graph-explorer-notice">
            Passage links show retrieval and provenance. They do not assert family relationships. A family link needs an approved,
            passage-backed claim; the <Link to="/case-study">case study</Link> explains the current graph coverage.
          </div>
        </>
      )}
    </div>
  );
}
