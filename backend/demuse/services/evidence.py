from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True)
class NormalizedEvidenceItem:
    source_platform: str
    evidence_type: str
    content: str
    confidence: float = 0.0
    url: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


def normalize_evidence_items(raw_items: Iterable[dict[str, Any]]) -> list[NormalizedEvidenceItem]:
    normalized: list[NormalizedEvidenceItem] = []
    seen_content: set[str] = set()

    for raw_item in raw_items:
        source_platform = _clean_required_text(raw_item.get("source_platform"))
        content = _clean_required_text(raw_item.get("content"))
        evidence_type = _clean_required_text(raw_item.get("evidence_type"))
        if not source_platform or not content or not evidence_type:
            continue

        content_key = _normalize_content_key(content)
        if content_key in seen_content:
            continue

        seen_content.add(content_key)
        metadata = raw_item.get("metadata", {})
        normalized.append(
            NormalizedEvidenceItem(
                source_platform=source_platform,
                evidence_type=evidence_type,
                content=content,
                url=_clean_optional_text(raw_item.get("url")),
                confidence=_clamp_confidence(raw_item.get("confidence", 0.0)),
                metadata=metadata.copy() if isinstance(metadata, dict) else {},
            )
        )

    return normalized


def _clean_required_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _clean_optional_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _clamp_confidence(value: Any) -> float:
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        confidence = 0.0
    return min(1.0, max(0.0, confidence))


def _normalize_content_key(content: str) -> str:
    return " ".join(content.casefold().split())
