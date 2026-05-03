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
    <div className="studio-shell">
      <aside className="studio-sidebar">
        <div className="sidebar-brand">
          <p className="sidebar-brand-mark">◈</p>
          <div>
            <p className="eyebrow sidebar-eyebrow">DeMuse</p>
            <p className="sidebar-subtitle">Analyst Console</p>
          </div>
        </div>
        <nav className="sidebar-nav">
          <a className="sidebar-nav-item active" href="#" aria-current="page">
            Workspace
          </a>
          <a className="sidebar-nav-item" href="#">
            Archives
          </a>
          <a className="sidebar-nav-item" href="#">
            Source Feeds
          </a>
          <a className="sidebar-nav-item" href="#">
            Settings
          </a>
        </nav>
        <div className="sidebar-footer">
          <a className="sidebar-nav-item" href="#">
            Help
          </a>
          <a className="sidebar-nav-item" href="#">
            Logout
          </a>
        </div>
      </aside>

      <div className="studio-main">
        <header className="top-nav">
          <p className="eyebrow nav-eyebrow">Analyst console</p>
          <h1 className="brand-title">DeMuse</h1>
          <span className="top-kpi">session ready</span>
        </header>

        <main className="app-shell">
          <section className="command-strip">
            <section className="hero-copy panel-shell">
              <p className="eyebrow">Song Analysis Studio</p>
              <h1>Song analysis with structured prompt output</h1>
              <p className="lede">
                Enter metadata, track job progress, and generate editorial quality evidence-backed
                analysis plus AI-ready prompts in one screen.
              </p>
            </section>
            <SongForm onSubmit={handleSubmit} disabled={isLoading} />
            <section className="status-wrap">
              <JobStatus job={activeJob} error={error} isLoading={isLoading} />
              <ReportActions jobId={activeJobId} report={report} />
            </section>
          </section>

          <div className="workspace-grid">
            <EvidenceColumn evidenceSummary={report?.evidence_summary} />
            <AnalysisPanel report={report} />
            <PromptCards prompts={report?.ai_music_prompts} styleTags={report?.style_tags ?? []} />
          </div>
        </main>
      </div>
    </div>
  );
}
