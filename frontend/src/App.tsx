import { useEffect, useRef, useState } from "react";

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
  const activeRequestRef = useRef<{ generation: number; jobId: string | null }>({
    generation: 0,
    jobId: null,
  });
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

  const isCurrentRequest = (generation: number, jobId?: string) => {
    const activeRequest = activeRequestRef.current;
    return (
      activeRequest.generation === generation &&
      (jobId === undefined || activeRequest.jobId === jobId)
    );
  };

  const stopWithError = (caught: unknown, fallback: string, generation: number, jobId?: string) => {
    if (!isCurrentRequest(generation, jobId)) {
      return;
    }
    setIsLoading(false);
    setError(caught instanceof Error ? caught.message : fallback);
  };

  const refreshJob = async (jobId: string, generation: number) => {
    const nextStatus = await getAnalysisJob(jobId);
    if (!isCurrentRequest(generation, jobId)) {
      return;
    }
    setJobStatus(nextStatus);

    if (nextStatus.status === "failed") {
      setIsLoading(false);
      setError(nextStatus.status_reason ?? "The analysis job failed.");
      return;
    }

    if (nextStatus.status === "completed") {
      const nextReport = nextStatus.report ?? (nextStatus.report_available ? await getJsonReport(jobId) : null);
      if (!isCurrentRequest(generation, jobId)) {
        return;
      }
      setReport(nextReport);
      setIsLoading(false);
    }
  };

  const handleSubmit = async (values: SongFormValues) => {
    const generation = activeRequestRef.current.generation + 1;
    activeRequestRef.current = { generation, jobId: null };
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
      if (!isCurrentRequest(generation)) {
        return;
      }
      activeRequestRef.current = { generation, jobId: job.job_id };
      setCreatedJob(job);
      await refreshJob(job.job_id, generation);
    } catch (caught) {
      stopWithError(caught, "The analysis request failed.", generation);
    }
  };

  useEffect(() => {
    if (!shouldPoll || !activeJobId) {
      return;
    }

    const pollGeneration = activeRequestRef.current.generation;
    const pollJob = () => {
      void refreshJob(activeJobId, pollGeneration).catch((caught: unknown) => {
        stopWithError(caught, "The analysis status check failed.", pollGeneration, activeJobId);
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
