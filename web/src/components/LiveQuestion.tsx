import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { askLive, LiveRequestError, type LiveErrorKind } from "../lib/liveApi";
import type { LiveAnswer } from "../types";
import LiveAnswerView from "./LiveAnswerView";

type State =
  | { status: "loading" }
  | { status: "error"; kind: LiveErrorKind; message: string }
  | { status: "ready"; answer: LiveAnswer };

const ERROR_TITLES: Record<LiveErrorKind, string> = {
  timeout: "The request timed out",
  network: "The local API is unreachable",
  database: "The graph database is unavailable",
  search: "Text search is unavailable",
  model: "The answer model is unavailable",
  service: "The answer service is not ready",
  response: "The answer could not be displayed",
};

export default function LiveQuestion({ question }: { question: string }) {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    askLive(question, controller.signal)
      .then((answer) => {
        if (!controller.signal.aborted) setState({ status: "ready", answer });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setState(error instanceof LiveRequestError
            ? { status: "error", kind: error.kind, message: error.message }
            : { status: "error", kind: "response", message: "The request failed. Check the local API and try again." });
        }
      });
    return () => controller.abort();
  }, [question, attempt]);

  const retry = () => {
    setState({ status: "loading" });
    setAttempt((value) => value + 1);
  };

  if (state.status === "loading") {
    return (
      <div className="container live-state" role="status" aria-live="polite">
        <div className="card">
          <div className="eyebrow">Live question</div>
          <h1>{question}</h1>
          <p className="muted">Retrieving source passages and checking the answer… The first local request may take longer while the embedding model loads.</p>
        </div>
      </div>
    );
  }
  if (state.status === "error") {
    return (
      <div className="container live-state" role="alert">
        <div className="card">
          <div className="eyebrow">Live question</div>
          <h1>{question}</h1>
          <div className="callout warn">
            <b>{ERROR_TITLES[state.kind]}</b>
            <p className="live-feedback-copy">{state.message}</p>
          </div>
          <p className="small muted" style={{ marginTop: 14 }}>
            The <Link to="/">recorded pilot answers</Link> remain available.
          </p>
          <button className="btn ghost sm" type="button" onClick={retry}>
            Try again
          </button>
        </div>
      </div>
    );
  }
  return <LiveAnswerView answer={state.answer} onRetry={retry} />;
}
