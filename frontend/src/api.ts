import type {
  AnalysisJobCreateRequest,
  AnalysisJobCreateResponse,
  AnalysisJobStatusResponse,
  AnalysisReport,
} from "./types";

const jsonHeaders = { "Content-Type": "application/json" };

export async function createAnalysisJob(
  payload: AnalysisJobCreateRequest,
): Promise<AnalysisJobCreateResponse> {
  return requestJson<AnalysisJobCreateResponse>("/api/analysis-jobs", {
    method: "POST",
    headers: jsonHeaders,
    body: JSON.stringify(payload),
  });
}

export async function getAnalysisJob(jobId: string): Promise<AnalysisJobStatusResponse> {
  return requestJson<AnalysisJobStatusResponse>(`/api/analysis-jobs/${encodeURIComponent(jobId)}`);
}

export async function getJsonReport(jobId: string): Promise<AnalysisReport> {
  return requestJson<AnalysisReport>(
    `/api/analysis-jobs/${encodeURIComponent(jobId)}/report.json`,
  );
}

export async function getMarkdownReport(jobId: string): Promise<string> {
  const response = await fetch(`/api/analysis-jobs/${encodeURIComponent(jobId)}/report.md`);
  if (!response.ok) {
    throw await buildApiError(response);
  }
  return response.text();
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    throw await buildApiError(response);
  }
  return response.json() as Promise<T>;
}

async function buildApiError(response: Response): Promise<Error> {
  const fallback = `Request failed with ${response.status}`;
  try {
    const data = (await response.json()) as { detail?: unknown; message?: unknown };
    const detail = data.detail ?? data.message;
    if (typeof detail === "string") {
      return new Error(detail);
    }
    if (Array.isArray(detail)) {
      return new Error(detail.map((item) => String(item?.msg ?? item)).join("; "));
    }
  } catch {
    // Fall through to the stable status-based message.
  }
  return new Error(fallback);
}
