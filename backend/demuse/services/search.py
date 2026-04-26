from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from queue import Queue
from threading import Thread
from typing import Any

from demuse.config import get_settings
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
    def __init__(
        self,
        adapters: list[SearchAdapter] | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        self.adapters = [ManualStubAdapter()] if adapters is None else adapters
        self.timeout_seconds = timeout_seconds or get_settings().search_adapter_timeout_seconds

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
                    _run_adapter_with_timeout(
                        adapter,
                        timeout_seconds=self.timeout_seconds,
                        song_name=song_name,
                        singer=singer,
                        writer=writer,
                    )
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


def _run_adapter_with_timeout(
    adapter: SearchAdapter,
    *,
    timeout_seconds: float,
    song_name: str,
    singer: str | None,
    writer: str | None,
) -> list[dict[str, Any]]:
    result_queue: Queue[tuple[str, list[dict[str, Any]] | BaseException]] = Queue(maxsize=1)

    def target() -> None:
        try:
            result_queue.put(
                ("ok", adapter.search(song_name=song_name, singer=singer, writer=writer))
            )
        except BaseException as exc:  # propagate adapter failures through the normal warning path
            result_queue.put(("error", exc))

    worker = Thread(target=target, daemon=True)
    worker.start()
    worker.join(timeout_seconds)
    if worker.is_alive():
        raise TimeoutError(f"adapter timed out after {timeout_seconds:g}s")

    status, payload = result_queue.get_nowait()
    if status == "error":
        raise payload
    return payload
