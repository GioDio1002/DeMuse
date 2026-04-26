from time import sleep

from demuse.services.evidence import normalize_evidence_items
from demuse.services.search import ManualStubAdapter, SearchAdapter, SearchOrchestrator


def test_normalize_evidence_dedupes_content() -> None:
    raw = [
        {
            "source_platform": "stub",
            "content": " Same content ",
            "evidence_type": "review",
            "confidence": 1.2,
        },
        {
            "source_platform": "stub",
            "content": "same   content",
            "evidence_type": "review",
            "confidence": 0.9,
        },
    ]

    normalized = normalize_evidence_items(raw)

    assert len(normalized) == 1
    assert normalized[0].confidence == 1


def test_normalize_evidence_clamps_confidence_to_zero_and_one() -> None:
    raw = [
        {
            "source_platform": "stub",
            "content": "too high",
            "evidence_type": "review",
            "confidence": 2,
        },
        {
            "source_platform": "stub",
            "content": "too low",
            "evidence_type": "review",
            "confidence": -0.5,
        },
    ]

    normalized = normalize_evidence_items(raw)

    assert [item.confidence for item in normalized] == [1, 0]


def test_normalize_evidence_skips_items_missing_required_fields() -> None:
    raw = [
        {"content": "missing source", "evidence_type": "review", "confidence": 0.5},
        {"source_platform": "stub", "evidence_type": "review", "confidence": 0.5},
        {"source_platform": "stub", "content": "missing type", "confidence": 0.5},
        {
            "source_platform": "stub",
            "content": "valid",
            "evidence_type": "review",
            "confidence": 0.5,
        },
    ]

    normalized = normalize_evidence_items(raw)

    assert len(normalized) == 1
    assert normalized[0].content == "valid"


def test_normalize_evidence_copies_metadata_dict() -> None:
    metadata = {"album": "Fantasy"}
    raw = [
        {
            "source_platform": "stub",
            "content": "valid",
            "evidence_type": "review",
            "confidence": 0.5,
            "metadata": metadata,
        },
    ]

    normalized = normalize_evidence_items(raw)
    metadata["album"] = "Mutated"

    assert normalized[0].metadata == {"album": "Fantasy"}


def test_manual_stub_adapter_returns_attributed_evidence() -> None:
    adapter = ManualStubAdapter()

    items = adapter.search(song_name="晴天", singer="周杰伦", writer=None)

    assert len(items) == 3
    assert {item["evidence_type"] for item in items} == {
        "credits",
        "background",
        "platform_metadata",
    }
    assert all(item["source_platform"] == "manual_stub" for item in items)
    assert all("晴天" in item["content"] for item in items)


class BrokenAdapter(SearchAdapter):
    source_platform = "broken_stub"

    def search(
        self,
        *,
        song_name: str,
        singer: str | None = None,
        writer: str | None = None,
    ) -> list[dict]:
        raise RuntimeError("adapter exploded")


def test_search_orchestrator_isolates_failed_adapters() -> None:
    orchestrator = SearchOrchestrator(adapters=[BrokenAdapter(), ManualStubAdapter()])

    result = orchestrator.search(song_name="晴天", singer="周杰伦", writer=None)

    assert result.evidence
    assert all(item.source_platform == "manual_stub" for item in result.evidence)
    assert result.warnings == [
        {
            "adapter": "broken_stub",
            "error": "adapter exploded",
            "error_type": "RuntimeError",
        }
    ]


def test_search_orchestrator_allows_explicit_empty_adapter_list() -> None:
    orchestrator = SearchOrchestrator(adapters=[])

    result = orchestrator.search(song_name="晴天", singer="周杰伦", writer=None)

    assert result.evidence == []
    assert result.warnings == []


class SlowAdapter(SearchAdapter):
    source_platform = "slow_stub"

    def search(
        self,
        *,
        song_name: str,
        singer: str | None = None,
        writer: str | None = None,
    ) -> list[dict]:
        sleep(0.2)
        return [
            {
                "source_platform": self.source_platform,
                "content": "too late",
                "evidence_type": "review",
                "confidence": 0.5,
            }
        ]


def test_search_orchestrator_enforces_adapter_timeout() -> None:
    orchestrator = SearchOrchestrator(
        adapters=[SlowAdapter(), ManualStubAdapter()],
        timeout_seconds=0.01,
    )

    result = orchestrator.search(song_name="晴天", singer="周杰伦", writer=None)

    assert result.evidence
    assert all(item.source_platform == "manual_stub" for item in result.evidence)
    assert result.warnings == [
        {
            "adapter": "slow_stub",
            "error": "adapter timed out after 0.01s",
            "error_type": "TimeoutError",
        }
    ]
