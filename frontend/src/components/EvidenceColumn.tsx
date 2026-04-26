import type { EvidenceSummary } from "../types";

interface EvidenceColumnProps {
  evidenceSummary?: EvidenceSummary;
}

export function EvidenceColumn({ evidenceSummary }: EvidenceColumnProps) {
  const evidence = evidenceSummary?.observed_evidence ?? [];

  return (
    <section className="panel evidence-column" aria-labelledby="evidence-heading">
      <div className="panel-header">
        <p className="eyebrow">Sources</p>
        <h2 id="evidence-heading">Evidence board</h2>
      </div>

      {evidenceSummary ? (
        <div className="evidence-meter">
          <span>{evidenceSummary.source_count} sources</span>
          <span>{evidenceSummary.evidence_count} notes</span>
          <span className={`confidence confidence-${evidenceSummary.confidence}`}>
            {evidenceSummary.confidence} confidence
          </span>
        </div>
      ) : (
        <p className="muted">Source cards will appear after the backend finishes the job.</p>
      )}

      <div className="evidence-list">
        {evidence.map((item, index) => (
          <article className="source-card" key={`${item.source_platform}-${item.evidence_type}-${index}`}>
            <div>
              <p className="source-platform">{item.source_platform ?? "Unknown source"}</p>
              <p className="source-type">{item.evidence_type ?? "evidence"}</p>
            </div>
            <p>{item.content ?? "No source excerpt was provided."}</p>
            <div className="source-footer">
              <span>{formatConfidence(item.confidence)}</span>
              {item.url ? (
                <a href={item.url} target="_blank" rel="noreferrer">
                  Open source
                </a>
              ) : null}
            </div>
          </article>
        ))}
      </div>

      {evidenceSummary?.limitations.length ? (
        <div className="limitations">
          <h3>Limitations</h3>
          <ul>
            {evidenceSummary.limitations.map((limitation) => (
              <li key={limitation}>{limitation}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}

function formatConfidence(value: number | null) {
  if (value === null) {
    return "confidence n/a";
  }
  return `${Math.round(value * 100)}% confidence`;
}
