import type { AnalysisReport } from "../types";

interface AnalysisPanelProps {
  report: AnalysisReport | null;
}

const sections: Array<{
  key: keyof AnalysisReport["music_analysis"];
  title: string;
  kicker: string;
}> = [
  { key: "composition", title: "Composition", kicker: "form" },
  { key: "harmony", title: "Harmony", kicker: "color" },
  { key: "rhythm", title: "Rhythm", kicker: "pulse" },
  { key: "arrangement", title: "Arrangement", kicker: "space" },
  { key: "vocal", title: "Vocal", kicker: "line" },
  { key: "emotion", title: "Emotion", kicker: "mood" },
  { key: "beginner_explanation", title: "Beginner explanation", kicker: "plain english" },
];

export function AnalysisPanel({ report }: AnalysisPanelProps) {
  return (
    <section className="panel analysis-panel" aria-labelledby="analysis-heading">
      <div className="panel-header analysis-title-block">
        <div>
          <p className="eyebrow">Analyst desk</p>
          <h2 id="analysis-heading">Structured music read</h2>
        </div>
        {report ? (
          <div className="song-chip">
            <strong>{report.song.song_name}</strong>
            <span>{[report.song.singer, report.song.writer].filter(Boolean).join(" / ") || "metadata pending"}</span>
          </div>
        ) : null}
      </div>

      {report ? (
        <>
          <div className="analysis-grid">
            {sections.map((section) => (
              <article className="analysis-section" key={section.key}>
                <p>{section.kicker}</p>
                <h3>{section.title}</h3>
                <ul>
                  {normalizeItems(report.music_analysis[section.key]).map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
          <article className="audio-note">
            <p className="eyebrow">Audio boundary</p>
            <h3>{report.audio_analysis.status}</h3>
            <p>{String(report.audio_analysis.reason ?? "No audio-analysis note was provided.")}</p>
          </article>
        </>
      ) : (
        <div className="empty-score">
          <span>01</span>
          <p>Submit a song to replace this blank score with composition, harmony, rhythm, and prompt-ready observations.</p>
        </div>
      )}
    </section>
  );
}

function normalizeItems(items: string[] | undefined) {
  if (!items?.length) {
    return ["Not available from the current report."];
  }
  return items;
}
