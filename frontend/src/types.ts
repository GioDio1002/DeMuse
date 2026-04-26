export type JobStatus = "queued" | "running" | "completed" | "failed";
export type ConfidenceLabel = "low" | "medium" | "high";

export interface AnalysisJobCreateRequest {
  song_name: string;
  singer?: string | null;
  writer?: string | null;
}

export interface AnalysisJobCreateResponse {
  job_id: string;
  status: "queued";
  llm_provider: "mock" | "ollama";
  llm_model: string | null;
  song_name: string;
  singer: string | null;
  writer: string | null;
}

export interface AnalysisJobStatusResponse {
  job_id: string;
  status: JobStatus;
  status_reason: string | null;
  report_available: boolean;
  llm_provider: string;
  llm_model: string | null;
  warnings: ApiWarning[];
  report: AnalysisReport | null;
}

export interface ApiWarning {
  [key: string]: string;
}

export interface SongMetadata {
  song_name: string;
  singer: string | null;
  writer: string | null;
}

export interface EvidenceItem {
  source_platform: string | null;
  evidence_type: string | null;
  content: string | null;
  confidence: number | null;
  url: string | null;
}

export interface EvidenceSummary {
  source_count: number;
  evidence_count: number;
  confidence: ConfidenceLabel;
  limitations: string[];
  observed_evidence: EvidenceItem[];
}

export interface MusicAnalysis {
  composition: string[];
  harmony: string[];
  rhythm: string[];
  arrangement: string[];
  vocal: string[];
  emotion: string[];
  beginner_explanation: string[];
}

export interface AudioAnalysis {
  status: string;
  reason?: string;
  [key: string]: unknown;
}

export interface AiMusicPrompts {
  universal: string;
  professional: string;
  minimal: string;
}

export interface AnalysisReport {
  song: SongMetadata;
  evidence_summary: EvidenceSummary;
  music_analysis: MusicAnalysis;
  audio_analysis: AudioAnalysis;
  ai_music_prompts: AiMusicPrompts;
  style_tags: string[];
}

export interface SongFormValues {
  song_name: string;
  singer: string;
  writer: string;
}
