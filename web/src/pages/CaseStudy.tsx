import { Link } from "react-router-dom";

const COMPARISON = [
  { method: "Vector", correct: "4 / 60", answerable: "2 / 45", recall: "0.765", note: "Text-only baseline" },
  { method: "Graph", correct: "15 / 60", answerable: "0 / 45", recall: "0", note: "All 15 correct cases were abstentions" },
  { method: "Hybrid", correct: "6 / 60", answerable: "2 / 45", recall: "0.765", note: "No graph claims reached the answer" },
];

export default function CaseStudy() {
  return (
    <div className="container case-study">
      <div className="page-head case-hero">
        <div className="eyebrow">Case study · Phase 9</div>
        <h1>What an empty graph taught us about Hybrid RAG</h1>
        <p className="lead">
          MythosGraph was built to answer Greek mythology questions with inspectable source evidence and reviewed family claims.
          The measured run found a harder truth: the graph infrastructure worked, but no family claim had passed the review gate.
        </p>
        <div className="case-hero-actions">
          <Link className="btn" to="/">Try the recorded pilot</Link>
          <Link className="btn ghost" to="/results">Inspect the pilot results</Link>
        </div>
      </div>

      <div className="case-finding" role="note">
        <div className="eyebrow">Main finding</div>
        <p>
          Hybrid scored 6/60 strict answers versus Vector&apos;s 4/60, but both selected the same text evidence. The evaluated
          Neo4j snapshot had no approved claims, so this run does not measure a graph contribution or establish Hybrid superiority.
        </p>
      </div>

      <div className="metrics case-metrics">
        <div className="metric"><b>60</b><span>frozen questions</span><small>four categories · 15 each</small></div>
        <div className="metric"><b>0</b><span>approved graph claims</span><small>in the evaluated snapshot</small></div>
        <div className="metric"><b>0.765</b><span>exact Recall@20</span><small>Vector and Hybrid · 45 answerable</small></div>
        <div className="metric"><b>55</b><span>invalid model outputs</span><small>Vector + Hybrid combined</small></div>
      </div>

      <section aria-labelledby="case-problem">
        <div className="section-title"><h2 id="case-problem">The question</h2></div>
        <div className="grid grid-2">
          <div className="card">
            <div className="eyebrow">Problem</div>
            <p>
              Family relations and alternative accounts need source attribution. A fluent answer can attach a fact to the wrong
              figure, merge translations as independent witnesses, or turn one account into a universal family tree.
            </p>
          </div>
          <div className="card">
            <div className="eyebrow">Working hypothesis</div>
            <p>
              Reviewed, source-bound graph claims could help relational and multi-hop questions when the claims cover the question
              and the entity linker reaches them. That condition was not met, so the hypothesis remains unresolved.
            </p>
          </div>
        </div>
      </section>

      <section aria-labelledby="case-decisions">
        <div className="section-title"><h2 id="case-decisions">Three design decisions</h2></div>
        <div className="grid grid-3 case-decision-grid">
          <div className="card">
            <span className="case-number">01</span>
            <h3>Pin each edition</h3>
            <p>Six TXT, TEI XML and PDF editions have upstream revisions and hashes. Passages and chunks retain source locators.</p>
          </div>
          <div className="card">
            <span className="case-number">02</span>
            <h3>Review before graph import</h3>
            <p>A family relation is a claim tied to a passage and edition. Mechanical quote checks precede semantic acceptance.</p>
          </div>
          <div className="card">
            <span className="case-number">03</span>
            <h3>Keep fallback visible</h3>
            <p>The answer record keeps selected evidence and retrieval status. A graph outage can still leave inspectable text.</p>
          </div>
        </div>
        <p className="small muted case-after">
          The current corpus has 2,756 canonical passages and 2,138 citation-safe chunks. <Link to="/sources">Review the editions and rights status →</Link>
        </p>
      </section>

      <section aria-labelledby="case-experiment">
        <div className="section-title"><h2 id="case-experiment">A paired test with a fixed question set</h2></div>
        <p className="muted">
          Sixty questions covered direct facts, multi-hop reasoning, alternative accounts and unanswerable details. Vector, Graph
          and Hybrid used the same answer contract, model and context budget. The user supplied answers before the scored run;
          the coding agent anchored source spans and later judged emitted answer meaning.
        </p>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Method</th>
                <th className="num">Strict correct</th>
                <th className="num">Answerable correct</th>
                <th className="num">Exact Recall@20</th>
                <th>What the score means</th>
              </tr>
            </thead>
            <tbody>
              {COMPARISON.map((row) => (
                <tr key={row.method}>
                  <td><b>{row.method}</b></td>
                  <td className="num">{row.correct}</td>
                  <td className="num">{row.answerable}</td>
                  <td className="num">{row.recall}</td>
                  <td className="muted">{row.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="small muted case-after">
          Graph&apos;s 15 correct cases were all clean refusals on the 15 unanswerable questions. Exact passage matching is
          edition-specific; a parallel edition may carry equivalent evidence. This is one frozen run, not an independent
          multi-annotator assessment.
        </p>
      </section>

      <section aria-labelledby="case-failures">
        <div className="section-title"><h2 id="case-failures">Where the pipeline lost evidence</h2></div>
        <div className="grid grid-3 case-failure-grid">
          <div className="card">
            <b>9 / 45</b>
            <h3>Retrieval miss</h3>
            <p>The exact gold passage was absent from the top 20 for these answerable questions.</p>
          </div>
          <div className="card">
            <b>18 / 45</b>
            <h3>Context omission</h3>
            <p>The exact gold passage was retrieved but did not reach the final answer context.</p>
          </div>
          <div className="card">
            <b>52 / 55</b>
            <h3>Contract failures</h3>
            <p>Most invalid outputs failed to flag that the context budget had omitted evidence.</p>
          </div>
        </div>
        <div className="callout warn case-after">
          Exact quotes and valid citation labels did not guarantee correct meaning. Coding-agent review found support for 24/40
          Vector and 15/31 Hybrid emitted statements. Wrong-person and wrong-source attributions remained.
        </div>
      </section>

      <section aria-labelledby="case-extraction">
        <div className="section-title"><h2 id="case-extraction">Could a small local model fill the graph?</h2></div>
        <div className="grid grid-2">
          <div className="card">
            <div className="eyebrow">100 fixed passages · same quote prompt</div>
            <h3>0 local · 238 cloud</h3>
            <p>
              The 1.7B local model produced no fully anchored claim. The cloud model produced 238, but only 12 passed mechanical
              checks to reach semantic review. None was accepted or imported.
            </p>
          </div>
          <div className="card">
            <div className="eyebrow">Interpretation limit</div>
            <h3>Anchoring is not approval</h3>
            <p>
              The cloud call enforced a strict JSON schema while the local model generated freely. The result compares decoding
              interfaces as well as models; it does not establish which claims are true.
            </p>
          </div>
        </div>
      </section>

      <section aria-labelledby="case-next">
        <div className="section-title"><h2 id="case-next">What shipped, and the next measured pass</h2></div>
        <div className="grid grid-2">
          <div className="card">
            <h3>An inspectable local demo</h3>
            <p>
              FastAPI, a live question view, exact source cards, a response-only evidence graph, clear no-answer and outage
              states, and a fresh-checkout local guide. The separate pilot remains available without an API key.
            </p>
            <Link to="/">Open the question interface →</Link>
          </div>
          <div className="card">
            <h3>A testable next step</h3>
            <p>
              Repair the incomplete-context rule, improve context selection, expand the entity registry, review source-bound
              claims, then rerun the frozen benchmark with recorded graph coverage and independent meaning review.
            </p>
            <Link to="/roadmap">See the project roadmap →</Link>
          </div>
        </div>
        <p className="small muted case-after">
          The full method, run hashes and limitations are recorded in docs/phase9_case_study.md in the repository. Raw paired-run
          records are intentionally excluded from Git because they contain source text and API identifiers.
        </p>
      </section>
    </div>
  );
}
