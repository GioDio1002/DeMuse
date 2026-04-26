import json
from datetime import UTC, datetime
from typing import Any

_EVENT_FIELDS = {
    "job_id",
    "stage",
    "source_platform",
    "llm_provider",
    "llm_model",
    "latency_ms",
    "evidence_count",
    "error_message",
}


def log_event(event: str, **fields: Any) -> None:
    payload: dict[str, Any] = {
        "event": event,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    for key in _EVENT_FIELDS:
        value = fields.get(key)
        if value is not None:
            payload[key] = str(value) if key == "job_id" else value
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True), flush=True)
