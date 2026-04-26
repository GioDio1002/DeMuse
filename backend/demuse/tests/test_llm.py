import httpx
import pytest

from demuse.services.audio import skipped_audio_analysis
from demuse.services.llm import (
    LLMProviderError,
    MockLLMProvider,
    OllamaLLMProvider,
    _validate_provider_payload,
)


def valid_provider_payload() -> dict:
    return {
        "music_analysis": {
            "composition": [],
            "harmony": [],
            "rhythm": [],
            "arrangement": [],
            "vocal": [],
            "emotion": [],
            "beginner_explanation": [],
        },
        "ai_music_prompts": {"universal": "u", "professional": "p", "minimal": "m"},
        "style_tags": ["test"],
    }


@pytest.mark.asyncio
async def test_mock_provider_returns_fixed_music_analysis_shape() -> None:
    provider = MockLLMProvider()

    result = await provider.analyze(song={"song_name": "Test"}, evidence=[])

    assert "music_analysis" in result
    assert "ai_music_prompts" in result
    assert set(result["music_analysis"]) == {
        "composition",
        "harmony",
        "rhythm",
        "arrangement",
        "vocal",
        "emotion",
        "beginner_explanation",
    }
    assert set(result["ai_music_prompts"]) == {"universal", "professional", "minimal"}


@pytest.mark.asyncio
async def test_ollama_provider_reports_unavailable_when_connection_fails() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    provider = OllamaLLMProvider(
        base_url="http://ollama.invalid",
        model="llama3:latest",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(LLMProviderError) as exc_info:
        await provider.analyze(song={"song_name": "Test"}, evidence=[])

    assert exc_info.value.error_code == "unavailable"
    assert "unavailable" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_ollama_provider_repairs_malformed_json_once() -> None:
    responses = [
        httpx.Response(200, json={"response": '{"music_analysis": {"composition": []'}),
        httpx.Response(
            200,
            json={
                "response": (
                    '{"music_analysis":{"composition":[],"harmony":[],"rhythm":[],'
                    '"arrangement":[],"vocal":[],"emotion":[],"beginner_explanation":[]},'
                    '"ai_music_prompts":{"universal":"u","professional":"p","minimal":"m"},'
                    '"style_tags":["test"]}'
                )
            },
        ),
    ]
    calls = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return responses.pop(0)

    provider = OllamaLLMProvider(
        base_url="http://ollama.test",
        model="llama3:latest",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    result = await provider.analyze(song={"song_name": "Test"}, evidence=[])

    assert len(calls) == 2
    assert result["ai_music_prompts"] == {"universal": "u", "professional": "p", "minimal": "m"}


def test_audio_analysis_is_skipped_in_mvp() -> None:
    payload = skipped_audio_analysis(reason="Audio ingestion is not part of Task 4")

    assert payload["status"] == "skipped"
    assert payload["reason"] == "Audio ingestion is not part of Task 4"
    assert payload["future_supported_inputs"] == ["uploaded_audio_file", "local_audio_path", "approved_source_url"]


def test_provider_payload_rejects_missing_music_analysis_section() -> None:
    payload = valid_provider_payload()
    del payload["music_analysis"]["rhythm"]

    with pytest.raises(LLMProviderError) as exc_info:
        _validate_provider_payload(payload)

    assert exc_info.value.error_code == "invalid_json"
    assert "music_analysis sections" in str(exc_info.value)


def test_provider_payload_rejects_non_list_music_analysis_section() -> None:
    payload = valid_provider_payload()
    payload["music_analysis"]["composition"] = "single string is invalid"

    with pytest.raises(LLMProviderError) as exc_info:
        _validate_provider_payload(payload)

    assert exc_info.value.error_code == "invalid_json"
    assert "music_analysis.composition must be a list" in str(exc_info.value)


def test_provider_payload_rejects_non_string_prompt_value() -> None:
    payload = valid_provider_payload()
    payload["ai_music_prompts"]["minimal"] = None

    with pytest.raises(LLMProviderError) as exc_info:
        _validate_provider_payload(payload)

    assert exc_info.value.error_code == "invalid_json"
    assert "ai_music_prompts.minimal must be a string" in str(exc_info.value)
