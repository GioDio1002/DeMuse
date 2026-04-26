import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any

import httpx

from demuse.services.prompts import build_json_repair_prompt, build_music_analysis_prompt

MUSIC_ANALYSIS_KEYS = (
    "composition",
    "harmony",
    "rhythm",
    "arrangement",
    "vocal",
    "emotion",
    "beginner_explanation",
)

PROMPT_KEYS = ("universal", "professional", "minimal")


class LLMProviderError(RuntimeError):
    def __init__(self, message: str, *, error_code: str = "provider_error") -> None:
        super().__init__(message)
        self.error_code = error_code


class LLMProvider(ABC):
    @abstractmethod
    async def analyze(self, song: dict[str, Any], evidence: list[Any]) -> dict[str, Any]:
        """Analyze a song and normalized evidence into the DeMuse report fragment."""


class MockLLMProvider(LLMProvider):
    provider = "mock"
    model = "deterministic-mock"

    async def analyze(self, song: dict[str, Any], evidence: list[Any]) -> dict[str, Any]:
        return self.analyze_sync(song=song, evidence=evidence)

    def analyze_sync(self, song: dict[str, Any], evidence: list[Any]) -> dict[str, Any]:
        song_name = song.get("song_name") or "Unknown song"
        singer = song.get("singer") or "unknown singer"
        evidence_count = len(evidence)
        return {
            "music_analysis": {
                "composition": [
                    f"Deterministic mock composition reading for {song_name}.",
                    f"Uses {evidence_count} observed evidence item(s) as context.",
                ],
                "harmony": ["Stable pop harmony placeholder with explicit uncertainty."],
                "rhythm": ["Moderate pulse placeholder; no direct audio timing was analyzed."],
                "arrangement": ["Layered arrangement placeholder inferred from metadata only."],
                "vocal": [f"Vocal perspective is attributed to {singer} when available."],
                "emotion": ["Reflective and accessible emotional framing for MVP reports."],
                "beginner_explanation": [
                    "This mock provider returns fixed categories so tests do not need a live model."
                ],
            },
            "ai_music_prompts": {
                "universal": f"Create a clear, emotionally direct song inspired by {song_name}.",
                "professional": (
                    f"Produce a polished arrangement study for {song_name} with separated sections, "
                    "controlled dynamics, and evidence-aware caveats."
                ),
                "minimal": f"Minimal motif for {song_name}: voice, pulse, and one harmonic color.",
            },
            "style_tags": ["deterministic", "mvp", "evidence-aware"],
        }


class OllamaLLMProvider(LLMProvider):
    provider = "ollama"

    def __init__(
        self,
        *,
        base_url: str = "http://localhost:11434",
        model: str = "llama3:latest",
        timeout: float = 20.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._client = client

    async def analyze(self, song: dict[str, Any], evidence: list[Any]) -> dict[str, Any]:
        prompt = build_music_analysis_prompt(song, evidence)
        raw_response = await self._generate(prompt)
        try:
            return _validate_provider_payload(_parse_json_text(raw_response))
        except LLMProviderError:
            repaired_response = await self._generate(build_json_repair_prompt(raw_response))
            return _validate_provider_payload(_parse_json_text(repaired_response))

    async def _generate(self, prompt: str) -> str:
        request_payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        client = self._client or httpx.AsyncClient(timeout=self.timeout)
        close_client = self._client is None
        try:
            response = await client.post(f"{self.base_url}/api/generate", json=request_payload)
            response.raise_for_status()
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout) as exc:
            raise LLMProviderError(
                f"Ollama provider is unavailable: {exc}", error_code="unavailable"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise LLMProviderError(
                f"Ollama provider returned HTTP {exc.response.status_code}", error_code="http_error"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Ollama provider error: {exc}", error_code="provider_error") from exc
        finally:
            if close_client:
                await client.aclose()

        try:
            payload = response.json()
        except json.JSONDecodeError as exc:
            raise LLMProviderError("Ollama returned a non-JSON HTTP response") from exc

        if isinstance(payload.get("response"), str):
            return payload["response"]
        message = payload.get("message")
        if isinstance(message, dict) and isinstance(message.get("content"), str):
            return message["content"]
        raise LLMProviderError("Ollama response did not include generated text")


async def analyze_with_mock(song: dict[str, Any], evidence: list[Any]) -> dict[str, Any]:
    return await MockLLMProvider().analyze(song=song, evidence=evidence)


def analyze_with_mock_sync(song: dict[str, Any], evidence: list[Any]) -> dict[str, Any]:
    return asyncio.run(analyze_with_mock(song=song, evidence=evidence))


def _parse_json_text(text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(_strip_code_fence(text))
    except json.JSONDecodeError as exc:
        raise LLMProviderError("LLM response was not valid JSON", error_code="invalid_json") from exc
    if not isinstance(parsed, dict):
        raise LLMProviderError("LLM response JSON must be an object", error_code="invalid_json")
    return parsed


def _strip_code_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        return "\n".join(lines).strip()
    return stripped


def _validate_provider_payload(payload: dict[str, Any]) -> dict[str, Any]:
    prompts = payload.get("ai_music_prompts")
    analysis = payload.get("music_analysis")
    if not isinstance(prompts, dict) or set(prompts) != set(PROMPT_KEYS):
        raise LLMProviderError("LLM response missing required prompt variants", error_code="invalid_json")
    if not isinstance(analysis, dict):
        raise LLMProviderError("LLM response missing music_analysis", error_code="invalid_json")

    if set(analysis) != set(MUSIC_ANALYSIS_KEYS):
        raise LLMProviderError(
            "LLM response missing required music_analysis sections", error_code="invalid_json"
        )

    for key in MUSIC_ANALYSIS_KEYS:
        if not isinstance(analysis[key], list):
            raise LLMProviderError(
                f"LLM response music_analysis.{key} must be a list", error_code="invalid_json"
            )

    for key in PROMPT_KEYS:
        if not isinstance(prompts[key], str):
            raise LLMProviderError(
                f"LLM response ai_music_prompts.{key} must be a string",
                error_code="invalid_json",
            )

    style_tags = payload.get("style_tags", [])
    if not isinstance(style_tags, list):
        style_tags = []
    return {
        "music_analysis": {key: analysis[key] for key in MUSIC_ANALYSIS_KEYS},
        "ai_music_prompts": {key: prompts[key] for key in PROMPT_KEYS},
        "style_tags": [str(tag) for tag in style_tags],
    }
