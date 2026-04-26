from typing import Any, Iterable


REPORT_JSON_INSTRUCTIONS = """
Return only valid JSON with these top-level keys:
music_analysis, ai_music_prompts, style_tags.
The music_analysis object must contain composition, harmony, rhythm, arrangement,
vocal, emotion, and beginner_explanation arrays. ai_music_prompts must contain
universal, professional, and minimal string variants.
""".strip()


def build_observed_evidence_block(evidence: Iterable[Any]) -> str:
    lines: list[str] = []
    for index, item in enumerate(evidence, start=1):
        content = _get_value(item, "content") or ""
        source = _get_value(item, "source_platform") or "unknown"
        evidence_type = _get_value(item, "evidence_type") or "unknown"
        confidence = _get_value(item, "confidence")
        lines.append(
            f"{index}. source={source}; type={evidence_type}; confidence={confidence}; content={content}"
        )
    return "\n".join(lines) if lines else "No observed external evidence was available."


def build_music_analysis_prompt(song: dict[str, Any], evidence: Iterable[Any]) -> str:
    song_name = song.get("song_name", "Unknown song")
    singer = song.get("singer") or "Unknown singer"
    writer = song.get("writer") or "Unknown writer"
    observed_evidence = build_observed_evidence_block(evidence)
    return (
        "You are DeMuse, a music analysis assistant. Keep observed evidence separate "
        "from inferred musical analysis.\n\n"
        f"Song metadata:\n- song_name: {song_name}\n- singer: {singer}\n- writer: {writer}\n\n"
        f"Observed evidence only:\n{observed_evidence}\n\n"
        "Infer music analysis from the metadata and evidence, and make uncertainty explicit.\n"
        f"{REPORT_JSON_INSTRUCTIONS}"
    )


def build_json_repair_prompt(original_response: str) -> str:
    return (
        "Repair the following model output into valid JSON only. Do not add markdown, "
        "commentary, or keys outside the requested report fragment shape.\n\n"
        f"Malformed output:\n{original_response}\n\n"
        f"{REPORT_JSON_INSTRUCTIONS}"
    )


def _get_value(item: Any, key: str) -> Any:
    if isinstance(item, dict):
        return item.get(key)
    return getattr(item, key, None)
