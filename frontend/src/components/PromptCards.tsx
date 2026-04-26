import { useState } from "react";

import type { AiMusicPrompts } from "../types";

interface PromptCardsProps {
  prompts?: AiMusicPrompts;
  styleTags: string[];
}

const promptOrder: Array<{ key: keyof AiMusicPrompts; title: string; subtitle: string }> = [
  { key: "universal", title: "Universal", subtitle: "Portable prompt for most music models" },
  { key: "professional", title: "Professional", subtitle: "Arrangement, production, and mix language" },
  { key: "minimal", title: "Minimal", subtitle: "Short seed for fast iteration" },
];

export function PromptCards({ prompts, styleTags }: PromptCardsProps) {
  const [copiedKey, setCopiedKey] = useState<keyof AiMusicPrompts | null>(null);

  const copyPrompt = async (key: keyof AiMusicPrompts) => {
    const text = prompts?.[key] ?? "";
    if (navigator.clipboard && text) {
      await navigator.clipboard.writeText(text);
    }
    setCopiedKey(key);
  };

  return (
    <section className="panel prompt-column" aria-labelledby="prompt-heading">
      <div className="panel-header">
        <p className="eyebrow">Prompt studio</p>
        <h2 id="prompt-heading">AI music prompts</h2>
      </div>

      <div className="style-tags" aria-label="Style tags">
        {styleTags.length ? styleTags.map((tag) => <span key={tag}>{tag}</span>) : <span>awaiting style tags</span>}
      </div>

      <div className="prompt-stack">
        {promptOrder.map((prompt) => (
          <article className="prompt-card" key={prompt.key}>
            <div className="prompt-card-top">
              <div>
                <p>{prompt.subtitle}</p>
                <h3>{prompt.title}</h3>
              </div>
              <button type="button" onClick={() => void copyPrompt(prompt.key)} disabled={!prompts?.[prompt.key]}>
                {copiedKey === prompt.key ? "Copied" : `Copy ${prompt.title}`}
              </button>
            </div>
            <p className="prompt-text">{prompts?.[prompt.key] || "Prompt will appear after analysis."}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
