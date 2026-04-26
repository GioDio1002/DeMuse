import { useState } from "react";
import type { FormEvent } from "react";

import type { SongFormValues } from "../types";

interface SongFormProps {
  onSubmit: (values: SongFormValues) => void | Promise<void>;
  disabled: boolean;
}

export function SongForm({ onSubmit, disabled }: SongFormProps) {
  const [values, setValues] = useState<SongFormValues>({ song_name: "", singer: "", writer: "" });
  const [error, setError] = useState<string | null>(null);

  const updateField = (field: keyof SongFormValues, value: string) => {
    setValues((current) => ({ ...current, [field]: value }));
    if (field === "song_name" && value.trim()) {
      setError(null);
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!values.song_name.trim()) {
      setError("Song name is required before analysis.");
      return;
    }
    setError(null);
    await onSubmit(values);
  };

  return (
    <form className="song-form" onSubmit={handleSubmit} noValidate>
      <div className="field field-primary">
        <label htmlFor="song-name">Song name</label>
        <input
          id="song-name"
          name="song_name"
          type="text"
          value={values.song_name}
          onChange={(event) => updateField("song_name", event.target.value)}
          placeholder="e.g. Blue in Green"
          aria-invalid={Boolean(error)}
          aria-describedby={error ? "song-name-error" : undefined}
          disabled={disabled}
        />
        {error ? (
          <p id="song-name-error" className="form-error">
            {error}
          </p>
        ) : null}
      </div>

      <div className="field">
        <label htmlFor="singer">Singer</label>
        <input
          id="singer"
          name="singer"
          type="text"
          value={values.singer}
          onChange={(event) => updateField("singer", event.target.value)}
          placeholder="optional"
          disabled={disabled}
        />
      </div>

      <div className="field">
        <label htmlFor="writer">Writer</label>
        <input
          id="writer"
          name="writer"
          type="text"
          value={values.writer}
          onChange={(event) => updateField("writer", event.target.value)}
          placeholder="optional"
          disabled={disabled}
        />
      </div>

      <button className="analyze-button" type="submit" disabled={disabled}>
        {disabled ? "Analyzing" : "Analyze song"}
      </button>
    </form>
  );
}
