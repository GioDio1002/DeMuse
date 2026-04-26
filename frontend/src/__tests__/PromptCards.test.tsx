import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PromptCards } from "../components/PromptCards";

const prompts = {
  universal: "Warm analog piano with an intimate vocal lift.",
  professional: "Use a 72 BPM brushed kit, close-mic upright, and tape saturation.",
  minimal: "Quiet piano, breathy vocal, soft tape haze.",
};

describe("PromptCards", () => {
  it("renders universal, professional, minimal prompts and copy buttons", () => {
    render(<PromptCards prompts={prompts} styleTags={["neo-soul", "studio noir"]} />);

    expect(screen.getByRole("heading", { name: /universal/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /professional/i })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /minimal/i })).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /copy/i })).toHaveLength(3);
    expect(screen.getByText("neo-soul")).toBeInTheDocument();
    expect(screen.getByText("studio noir")).toBeInTheDocument();
  });
});
