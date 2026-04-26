import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { SongForm } from "../components/SongForm";

describe("SongForm", () => {
  it("requires a song name before submit", async () => {
    const onSubmit = vi.fn();

    render(<SongForm onSubmit={onSubmit} disabled={false} />);

    await userEvent.click(screen.getByRole("button", { name: /analyze/i }));

    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByText(/song name is required/i)).toBeInTheDocument();
  });
});
