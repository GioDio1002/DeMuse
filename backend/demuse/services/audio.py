from typing import Any


def skipped_audio_analysis(reason: str | None = None) -> dict[str, Any]:
    return {
        "status": "skipped",
        "reason": reason or "Audio feature extraction is intentionally skipped in the MVP.",
        "future_supported_inputs": [
            "uploaded_audio_file",
            "local_audio_path",
            "approved_source_url",
        ],
    }
