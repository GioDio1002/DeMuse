import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import * as api from "../api";
import type { AnalysisReport } from "../types";

vi.mock("../api");

const mockApi = vi.mocked(api);

const completedReport: AnalysisReport = {
  song: {
    song_name: "Blue in Green",
    singer: "Miles Davis",
    writer: "Bill Evans",
  },
  evidence_summary: {
    source_count: 2,
    evidence_count: 3,
    confidence: "high",
    limitations: ["Studio personnel credits differ by source."],
    observed_evidence: [
      {
        source_platform: "MusicBrainz",
        evidence_type: "credit",
        content: "Bill Evans is credited as a writer in catalog metadata.",
        confidence: 0.9,
        url: "https://example.test/credits",
      },
    ],
  },
  music_analysis: {
    composition: ["Modal jazz ballad form with spacious phrase endings."],
    harmony: ["Ambiguous tonal center with impressionistic voicings."],
    rhythm: ["Slow 3/4 pulse with floating ride cymbal time."],
    arrangement: ["Muted trumpet sits over a restrained rhythm section."],
    vocal: ["No vocal line; melodic phrasing carries vocal-like breath."],
    emotion: ["Nocturnal, reflective, and unresolved."],
    beginner_explanation: ["It feels suspended because chords avoid a simple home base."],
  },
  audio_analysis: {
    status: "skipped",
    reason: "MVP text-only analysis boundary.",
  },
  ai_music_prompts: {
    universal: "Create a slow nocturnal jazz piece with brushed drums and muted lead melody.",
    professional: "Compose a 3/4 modal jazz ballad around quartal voicings and tape-room ambience.",
    minimal: "Slow muted jazz, suspended chords, midnight room tone.",
  },
  style_tags: ["modal jazz", "nocturne", "studio room"],
};

const secondReport: AnalysisReport = {
  ...completedReport,
  song: {
    song_name: "Hallelujah",
    singer: "Jeff Buckley",
    writer: "Leonard Cohen",
  },
  music_analysis: {
    ...completedReport.music_analysis,
    composition: ["Second job analysis stays active in the UI."],
  },
  ai_music_prompts: {
    universal: "Second job prompt should stay visible.",
    professional: "Second professional prompt should stay visible.",
    minimal: "Second minimal prompt should stay visible.",
  },
  style_tags: ["folk hymn", "second job"],
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((innerResolve, innerReject) => {
    resolve = innerResolve;
    reject = innerReject;
  });

  return { promise, resolve, reject };
}

function captureAnalysisPoll() {
  let poll: (() => void) | undefined;
  const realSetInterval = window.setInterval.bind(window);
  const realClearInterval = window.clearInterval.bind(window);

  vi.spyOn(window, "setInterval").mockImplementation(
    (handler: TimerHandler, timeout?: number, ...args: unknown[]) => {
      if (timeout === 1800) {
        poll = handler as () => void;
        return 1;
      }
      return realSetInterval(handler, timeout, ...args);
    },
  );
  vi.spyOn(window, "clearInterval").mockImplementation((id: number | undefined) => {
    if (id === 1) {
      poll = undefined;
      return;
    }
    realClearInterval(id);
  });

  return {
    get poll() {
      return poll;
    },
  };
}

describe("App", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useRealTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("renders completed report sections from API responses", async () => {
    mockApi.createAnalysisJob.mockResolvedValue({
      job_id: "job-1",
      status: "queued",
      llm_provider: "mock",
      llm_model: "mock-demuse",
      song_name: "Blue in Green",
      singer: "Miles Davis",
      writer: "Bill Evans",
    });
    mockApi.getAnalysisJob.mockResolvedValue({
      job_id: "job-1",
      status: "completed",
      status_reason: null,
      report_available: true,
      llm_provider: "mock",
      llm_model: "mock-demuse",
      warnings: [],
      report: completedReport,
    });

    render(<App />);

    await userEvent.type(screen.getByLabelText(/song name/i), "Blue in Green");
    await userEvent.type(screen.getByLabelText(/singer/i), "Miles Davis");
    await userEvent.type(screen.getByLabelText(/writer/i), "Bill Evans");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));

    expect(await screen.findByText(/modal jazz ballad form/i)).toBeInTheDocument();
    expect(screen.getByText(/MusicBrainz/i)).toBeInTheDocument();
    expect(screen.getByText(/Create a slow nocturnal jazz piece/i)).toBeInTheDocument();
    expect(screen.getByText(/MVP text-only analysis boundary/i)).toBeInTheDocument();
  });

  it("handles an API error state without dropping user input", async () => {
    mockApi.createAnalysisJob.mockRejectedValue(new Error("Backend unavailable"));

    render(<App />);

    const songInput = screen.getByLabelText(/song name/i);
    const singerInput = screen.getByLabelText(/singer/i);

    await userEvent.type(songInput, "Hallelujah");
    await userEvent.type(singerInput, "Jeff Buckley");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/backend unavailable/i);
    await waitFor(() => expect(songInput).toHaveValue("Hallelujah"));
    expect(singerInput).toHaveValue("Jeff Buckley");
  });

  it("polls queued and running jobs until a completed report renders", async () => {
    const pollInterval = captureAnalysisPoll();

    mockApi.createAnalysisJob.mockResolvedValue({
      job_id: "job-poll",
      status: "queued",
      llm_provider: "mock",
      llm_model: "mock-demuse",
      song_name: "Blue in Green",
      singer: "Miles Davis",
      writer: "Bill Evans",
    });
    mockApi.getAnalysisJob
      .mockResolvedValueOnce({
        job_id: "job-poll",
        status: "queued",
        status_reason: null,
        report_available: false,
        llm_provider: "mock",
        llm_model: "mock-demuse",
        warnings: [],
        report: null,
      })
      .mockResolvedValueOnce({
        job_id: "job-poll",
        status: "running",
        status_reason: null,
        report_available: false,
        llm_provider: "mock",
        llm_model: "mock-demuse",
        warnings: [],
        report: null,
      })
      .mockResolvedValueOnce({
        job_id: "job-poll",
        status: "completed",
        status_reason: null,
        report_available: true,
        llm_provider: "mock",
        llm_model: "mock-demuse",
        warnings: [],
        report: completedReport,
      });

    render(<App />);

    await userEvent.type(screen.getByLabelText(/song name/i), "Blue in Green");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));

    await waitFor(() => expect(screen.getByText(/Queued/i)).toBeInTheDocument());
    expect(pollInterval.poll).toBeDefined();

    await act(async () => {
      pollInterval.poll?.();
      await Promise.resolve();
    });
    await waitFor(() => expect(screen.getByText(/Running/i)).toBeInTheDocument());

    await act(async () => {
      pollInterval.poll?.();
      await Promise.resolve();
    });
    await waitFor(() =>
      expect(screen.getByText(/modal jazz ballad form/i)).toBeInTheDocument(),
    );
    expect(mockApi.getAnalysisJob).toHaveBeenCalledTimes(3);
  });

  it("stops loading and shows an error when a poll request rejects", async () => {
    const pollInterval = captureAnalysisPoll();

    mockApi.createAnalysisJob.mockResolvedValue({
      job_id: "job-error",
      status: "queued",
      llm_provider: "mock",
      llm_model: "mock-demuse",
      song_name: "Blue in Green",
      singer: null,
      writer: null,
    });
    mockApi.getAnalysisJob
      .mockResolvedValueOnce({
        job_id: "job-error",
        status: "running",
        status_reason: null,
        report_available: false,
        llm_provider: "mock",
        llm_model: "mock-demuse",
        warnings: [],
        report: null,
      })
      .mockRejectedValueOnce(new Error("Polling network break"));

    render(<App />);

    await userEvent.type(screen.getByLabelText(/song name/i), "Blue in Green");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));
    await waitFor(() => expect(screen.getByText(/Running/i)).toBeInTheDocument());
    expect(pollInterval.poll).toBeDefined();

    await act(async () => {
      pollInterval.poll?.();
      await Promise.resolve();
    });

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(/polling network break/i),
    );
    expect(screen.getByRole("button", { name: /analyze song/i })).not.toBeDisabled();

    await act(async () => {
      pollInterval.poll?.();
      await Promise.resolve();
    });
    expect(mockApi.getAnalysisJob).toHaveBeenCalledTimes(2);
  });

  it("does not keep the previous active job visible after a second submission fails", async () => {
    mockApi.createAnalysisJob
      .mockResolvedValueOnce({
        job_id: "job-first",
        status: "queued",
        llm_provider: "mock",
        llm_model: "mock-demuse",
        song_name: "Blue in Green",
        singer: "Miles Davis",
        writer: "Bill Evans",
      })
      .mockRejectedValueOnce(new Error("Second submit failed"));
    mockApi.getAnalysisJob.mockResolvedValue({
      job_id: "job-first",
      status: "completed",
      status_reason: null,
      report_available: true,
      llm_provider: "mock",
      llm_model: "mock-demuse",
      warnings: [],
      report: completedReport,
    });

    render(<App />);

    const songInput = screen.getByLabelText(/song name/i);
    await userEvent.type(songInput, "Blue in Green");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));
    expect(await screen.findByText(/Completed/i)).toBeInTheDocument();
    expect(screen.getByText(/mock-demuse/i)).toBeInTheDocument();

    await userEvent.clear(songInput);
    await userEvent.type(songInput, "Hallelujah");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/second submit failed/i);
    expect(screen.getByText(/Ready for a fresh song analysis/i)).toBeInTheDocument();
    expect(screen.queryByText(/mock-demuse/i)).not.toBeInTheDocument();
  });

  it("ignores a stale previous job poll response after a newer submission starts", async () => {
    const pollInterval = captureAnalysisPoll();
    const staleJobResponse = deferred<Awaited<ReturnType<typeof api.getAnalysisJob>>>();

    mockApi.createAnalysisJob
      .mockResolvedValueOnce({
        job_id: "job-stale",
        status: "queued",
        llm_provider: "mock",
        llm_model: "mock-stale",
        song_name: "Blue in Green",
        singer: "Miles Davis",
        writer: "Bill Evans",
      })
      .mockResolvedValueOnce({
        job_id: "job-current",
        status: "queued",
        llm_provider: "mock",
        llm_model: "mock-current",
        song_name: "Hallelujah",
        singer: "Jeff Buckley",
        writer: "Leonard Cohen",
      });
    mockApi.getAnalysisJob
      .mockResolvedValueOnce({
        job_id: "job-stale",
        status: "running",
        status_reason: null,
        report_available: false,
        llm_provider: "mock",
        llm_model: "mock-stale",
        warnings: [],
        report: null,
      })
      .mockReturnValueOnce(staleJobResponse.promise)
      .mockResolvedValueOnce({
        job_id: "job-stale",
        status: "completed",
        status_reason: null,
        report_available: true,
        llm_provider: "mock",
        llm_model: "mock-stale",
        warnings: [],
        report: completedReport,
      })
      .mockResolvedValueOnce({
        job_id: "job-current",
        status: "completed",
        status_reason: null,
        report_available: true,
        llm_provider: "mock",
        llm_model: "mock-current",
        warnings: [],
        report: secondReport,
      });

    render(<App />);

    const songInput = screen.getByLabelText(/song name/i);
    const singerInput = screen.getByLabelText(/singer/i);
    const writerInput = screen.getByLabelText(/writer/i);

    await userEvent.type(songInput, "Blue in Green");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));
    await waitFor(() => expect(mockApi.getAnalysisJob).toHaveBeenCalledWith("job-stale"));
    await waitFor(() => expect(screen.getByText(/Running/i)).toBeInTheDocument());

    await act(async () => {
      pollInterval.poll?.();
      await Promise.resolve();
    });
    expect(mockApi.getAnalysisJob).toHaveBeenCalledTimes(2);

    await act(async () => {
      pollInterval.poll?.();
      await Promise.resolve();
    });
    expect(await screen.findByText(/modal jazz ballad form/i)).toBeInTheDocument();

    await userEvent.clear(songInput);
    await userEvent.type(songInput, "Hallelujah");
    await userEvent.type(singerInput, "Jeff Buckley");
    await userEvent.type(writerInput, "Leonard Cohen");
    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));

    expect(await screen.findByText(/Second job analysis stays active/i)).toBeInTheDocument();
    expect(screen.getByText(/mock-current/i)).toBeInTheDocument();

    await act(async () => {
      staleJobResponse.resolve({
        job_id: "job-stale",
        status: "completed",
        status_reason: null,
        report_available: true,
        llm_provider: "mock",
        llm_model: "mock-stale",
        warnings: [],
        report: completedReport,
      });
      await Promise.resolve();
    });

    expect(screen.getByText(/Second job analysis stays active/i)).toBeInTheDocument();
    expect(screen.getByText(/mock-current/i)).toBeInTheDocument();
    expect(screen.queryByText(/modal jazz ballad form/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/mock-stale/i)).not.toBeInTheDocument();
  });
});
