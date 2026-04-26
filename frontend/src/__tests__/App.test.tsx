import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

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

describe("App", () => {
  beforeEach(() => {
    vi.clearAllMocks();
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
});
