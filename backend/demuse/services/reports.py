from typing import Any, Iterable


def build_report_json(
    *,
    song: dict[str, Any],
    evidence: Iterable[Any],
    llm_result: dict[str, Any],
    audio_analysis: dict[str, Any],
) -> dict[str, Any]:
    evidence_items = list(evidence)
    return {
        "song": {
            "song_name": song.get("song_name"),
            "singer": song.get("singer"),
            "writer": song.get("writer"),
        },
        "evidence_summary": _build_evidence_summary(evidence_items),
        "music_analysis": llm_result.get("music_analysis", _empty_music_analysis()),
        "audio_analysis": audio_analysis,
        "ai_music_prompts": llm_result.get(
            "ai_music_prompts", {"universal": "", "professional": "", "minimal": ""}
        ),
        "style_tags": llm_result.get("style_tags", []),
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    song = report.get("song", {})
    evidence_summary = report.get("evidence_summary", {})
    music_analysis = report.get("music_analysis", {})
    audio_analysis = report.get("audio_analysis", {})
    prompts = report.get("ai_music_prompts", {})
    style_tags = report.get("style_tags", [])

    lines = [
        f"# DeMuse Report: {song.get('song_name') or 'Unknown song'}",
        "",
        "## Song",
        f"- Singer: {song.get('singer') or 'Unknown'}",
        f"- Writer: {song.get('writer') or 'Unknown'}",
        "",
        "## Evidence Summary",
        f"- Source count: {evidence_summary.get('source_count', 0)}",
        f"- Confidence: {evidence_summary.get('confidence', 'low')}",
    ]

    for limitation in evidence_summary.get("limitations", []):
        lines.append(f"- Limitation: {limitation}")

    lines.extend(["", "## Music Analysis"])
    for section in (
        "composition",
        "harmony",
        "rhythm",
        "arrangement",
        "vocal",
        "emotion",
        "beginner_explanation",
    ):
        lines.append(f"### {section.replace('_', ' ').title()}")
        lines.extend(_bullet_lines(music_analysis.get(section, [])))
        lines.append("")

    lines.extend(
        [
            "## Audio Analysis",
            f"- Status: {audio_analysis.get('status', 'unknown')}",
            f"- Reason: {audio_analysis.get('reason', 'not provided')}",
            "",
            "## AI Music Prompts",
            "### Universal",
            str(prompts.get("universal", "")),
            "",
            "### Professional",
            str(prompts.get("professional", "")),
            "",
            "### Minimal",
            str(prompts.get("minimal", "")),
            "",
            "## Style Tags",
        ]
    )
    lines.extend(_bullet_lines(style_tags))
    return "\n".join(lines).rstrip() + "\n"


def _build_evidence_summary(evidence: list[Any]) -> dict[str, Any]:
    observed = [_serialize_evidence(item) for item in evidence]
    source_platforms = {
        item["source_platform"] for item in observed if item.get("source_platform") is not None
    }
    average_confidence = _average(
        item["confidence"] for item in observed if isinstance(item.get("confidence"), int | float)
    )
    limitations = [] if observed else ["No external evidence was available for this report."]
    return {
        "source_count": len(source_platforms),
        "evidence_count": len(observed),
        "confidence": _confidence_label(average_confidence),
        "limitations": limitations,
        "observed_evidence": observed,
    }


def _serialize_evidence(item: Any) -> dict[str, Any]:
    if isinstance(item, dict):
        return {
            "source_platform": item.get("source_platform"),
            "evidence_type": item.get("evidence_type"),
            "content": item.get("content"),
            "confidence": item.get("confidence"),
            "url": item.get("url"),
        }
    return {
        "source_platform": getattr(item, "source_platform", None),
        "evidence_type": getattr(item, "evidence_type", None),
        "content": getattr(item, "content", None),
        "confidence": getattr(item, "confidence", None),
        "url": getattr(item, "url", None),
    }


def _average(values: Iterable[float]) -> float | None:
    numbers = list(values)
    if not numbers:
        return None
    return sum(numbers) / len(numbers)


def _confidence_label(value: float | None) -> str:
    if value is None or value < 0.4:
        return "low"
    if value < 0.75:
        return "medium"
    return "high"


def _empty_music_analysis() -> dict[str, list[str]]:
    return {
        "composition": [],
        "harmony": [],
        "rhythm": [],
        "arrangement": [],
        "vocal": [],
        "emotion": [],
        "beginner_explanation": [],
    }


def _bullet_lines(items: Any) -> list[str]:
    if not items:
        return ["- Not available"]
    if isinstance(items, str):
        return [f"- {items}"]
    return [f"- {item}" for item in items]
