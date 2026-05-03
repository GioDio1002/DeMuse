import type { AnalysisJobStatusResponse, AnalysisJobCreateResponse } from "../types";

interface JobStatusProps {
  job: AnalysisJobStatusResponse | AnalysisJobCreateResponse | null;
  error: string | null;
  isLoading: boolean;
}

export function JobStatus({ job, error, isLoading }: JobStatusProps) {
  const status = error ? "attention" : job?.status ?? "idle";
  const label = error ? "Needs attention" : status;
  const statusReason = job && "status_reason" in job ? job.status_reason : null;

  return (
    <aside className={`status-card status-${status}`} aria-live="polite">
      <p className="eyebrow">Session status</p>
      <div className="status-row">
        <span className="status-dot" />
        <strong className="status-text">{formatStatus(label)}</strong>
      </div>
      {job ? (
        <p className="status-meta">
          {job.llm_provider}
          {job.llm_model ? ` / ${job.llm_model}` : ""}
        </p>
      ) : (
        <p className="status-meta">Ready for a fresh song analysis.</p>
      )}
      {isLoading ? <p className="status-note">Collecting sources and drafting the report...</p> : null}
      {statusReason ? <p className="status-note">{statusReason}</p> : null}
      {error ? (
        <p className="status-note status-error" role="alert">
          {error}
        </p>
      ) : null}
    </aside>
  );
}

function formatStatus(value: string) {
  return value.replace(/_/g, " ").replace(/^./, (letter) => letter.toUpperCase());
}
