import { useEffect, useState } from "react";

import { createAnalysisJob, getAnalysisJob, getJsonReport } from "./api";
import { AnalysisPanel } from "./components/AnalysisPanel";
import { EvidenceColumn } from "./components/EvidenceColumn";
import { JobStatus } from "./components/JobStatus";
import { PromptCards } from "./components/PromptCards";
import { ReportActions } from "./components/ReportActions";
import { SongForm } from "./components/SongForm";
import type {
  AnalysisJobCreateResponse,
  AnalysisJobStatusResponse,
  AnalysisReport,
  SongFormValues,
} from "./types";

export default function App() {
  const [createdJob, setCreatedJob] = useState<AnalysisJobCreateResponse | null>(null);
  const [jobStatus, setJobStatus] = useState<AnalysisJobStatusResponse | null>(null);
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const activeJobId = jobStatus?.job_id ?? createdJob?.job_id ?? null;
  const activeJob = jobStatus ?? createdJob;
  const shouldPoll = Boolean(
    activeJobId &&
      isLoading &&
      !error &&
      jobStatus?.status !== "completed" &&
      jobStatus?.status !== "failed",
  );

  const stopWithError = (caught: unknown, fallback: string) => {
    setIsLoading(false);
    setError(caught instanceof Error ? caught.message : fallback);
  };

  const refreshJob = async (jobId: string) => {
    const nextStatus = await getAnalysisJob(jobId);
    setJobStatus(nextStatus);

    if (nextStatus.status === "failed") {
      setIsLoading(false);
      setError(nextStatus.status_reason ?? "The analysis job failed.");
      return;
    }

    if (nextStatus.status === "completed") {
      const nextReport = nextStatus.report ?? (nextStatus.report_available ? await getJsonReport(jobId) : null);
      setReport(nextReport);
      setIsLoading(false);
    }
  };

  const handleSubmit = async (values: SongFormValues) => {
    setError(null);
    setIsLoading(true);
    setCreatedJob(null);
    setReport(null);
    setJobStatus(null);

    try {
      const job = await createAnalysisJob({
        song_name: values.song_name.trim(),
        singer: values.singer.trim() || null,
        writer: values.writer.trim() || null,
      });
      setCreatedJob(job);
      await refreshJob(job.job_id);
    } catch (caught) {
      stopWithError(caught, "The analysis request failed.");
    }
  };

  useEffect(() => {
    if (!shouldPoll || !activeJobId) {
      return;
    }

    const pollJob = () => {
      void refreshJob(activeJobId).catch((caught: unknown) => {
        stopWithError(caught, "The analysis status check failed.");
      });
    };

    const timer = window.setInterval(pollJob, 1800);

    return () => window.clearInterval(timer);
  }, [activeJobId, shouldPoll]);

  return (
    <main className="app-shell">
      <section className="hero-card">
        <div className="hero-copy">
          <p className="eyebrow">DeMuse MVP</p>
          <h1>Song analysis with a prompt studio finish.</h1>
          <p className="lede">
            Feed in song metadata, review the evidence board, then turn the structured analysis into
            copy-ready prompts for AI music systems.
          </p>
        </div>
        <SongForm onSubmit={handleSubmit} disabled={isLoading} />
        <JobStatus job={activeJob} error={error} isLoading={isLoading} />
      </section>

      <ReportActions jobId={activeJobId} report={report} />

      <div className="workspace-grid">
        <EvidenceColumn evidenceSummary={report?.evidence_summary} />
        <AnalysisPanel report={report} />
        <PromptCards prompts={report?.ai_music_prompts} styleTags={report?.style_tags ?? []} />
      </div>
    </main>
  );
}
