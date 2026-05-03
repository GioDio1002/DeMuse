import { useState } from "react";

import { getJsonReport, getMarkdownReport } from "../api";
import type { AnalysisReport } from "../types";

interface ReportActionsProps {
  jobId: string | null;
  report: AnalysisReport | null;
}

export function ReportActions({ jobId, report }: ReportActionsProps) {
  const [message, setMessage] = useState<string | null>(null);

  const copyMarkdown = async () => {
    if (!jobId) {
      return;
    }
    const markdown = await getMarkdownReport(jobId);
    await copyText(markdown);
    setMessage("Markdown copied");
  };

  const copyJson = async () => {
    if (!jobId) {
      return;
    }
    const json = await getJsonReport(jobId);
    await copyText(JSON.stringify(json, null, 2));
    setMessage("JSON copied");
  };

  return (
    <div className="report-actions" aria-label="Report actions">
      <button type="button" onClick={() => void copyMarkdown()} disabled={!jobId || !report}>
        Copy Markdown
      </button>
      <button type="button" onClick={() => void copyJson()} disabled={!jobId || !report}>
        JSON Export
      </button>
      {message ? <span>{message}</span> : null}
    </div>
  );
}

async function copyText(text: string) {
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(text);
  }
}
