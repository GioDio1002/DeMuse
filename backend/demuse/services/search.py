from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from demuse.services.evidence import NormalizedEvidenceItem, normalize_evidence_items


class SearchAdapter(ABC):
    source_platform: str

    @abstractmethod
    def search(
        self,
        *,
        song_name: str,
        singer: str | None = None,
        writer: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return raw evidence dictionaries from a search source."""


class ManualStubAdapter(SearchAdapter):
    source_platform = "manual_stub"

    def search(
        self,
        *,
        song_name: str,
        singer: str | None = None,
        writer: str | None = None,
    ) -> list[dict[str, Any]]:
        artist = singer or "unknown singer"
        credited_writer = writer or artist
        return [
            {
                "source_platform": self.source_platform,
                "evidence_type": "credits",
                "content": (
                    f"Manual stub credits for {song_name}: singer={artist}; "
                    f"writer={credited_writer}."
                ),
                "confidence": 0.35,
                "metadata": {"song_name": song_name, "singer": singer, "writer": writer},
            },
            {
                "source_platform": self.source_platform,
                "evidence_type": "background",
                "content": (
                    f"Manual stub background for {song_name}: external search is not wired yet."
                ),
                "confidence": 0.25,
                "metadata": {"search_mode": "stub"},
            },
            {
                "source_platform": self.source_platform,
                "evidence_type": "platform_metadata",
                "content": (
                    f"Manual stub platform metadata for {song_name}: deterministic MVP "
                    "placeholder evidence."
                ),
                "confidence": 0.2,
                "metadata": {"adapter": self.source_platform, "deterministic": True},
            },
        ]


@dataclass(frozen=True)
class SearchResult:
    evidence: list[NormalizedEvidenceItem] = field(default_factory=list)
    warnings: list[dict[str, str]] = field(default_factory=list)


class SearchOrchestrator:
    def __init__(self, adapters: list[SearchAdapter] | None = None) -> None:
        self.adapters = [ManualStubAdapter()] if adapters is None else adapters

    def search(
        self,
        *,
        song_name: str,
        singer: str | None = None,
        writer: str | None = None,
    ) -> SearchResult:
        raw_evidence: list[dict[str, Any]] = []
        warnings: list[dict[str, str]] = []

        for adapter in self.adapters:
            try:
                raw_evidence.extend(
                    adapter.search(song_name=song_name, singer=singer, writer=writer)
                )
            except Exception as exc:
                warnings.append(
                    {
                        "adapter": getattr(adapter, "source_platform", adapter.__class__.__name__),
                        "error": str(exc),
                        "error_type": exc.__class__.__name__,
                    }
                )

        return SearchResult(
            evidence=normalize_evidence_items(raw_evidence),
            warnings=warnings,
        )
