from demuse.services.audio import skipped_audio_analysis
from demuse.services.llm import MockLLMProvider
from demuse.services.reports import build_report_json, render_markdown_report


def test_markdown_report_mentions_prompt_variants() -> None:
    markdown = render_markdown_report(
        {
            "song": {"song_name": "Test", "singer": None, "writer": None},
            "evidence_summary": {
                "source_count": 0,
                "confidence": "low",
                "limitations": ["No evidence"],
                "observed_evidence": [],
            },
            "music_analysis": {
                "composition": [],
                "harmony": [],
                "rhythm": [],
                "arrangement": [],
                "vocal": [],
                "emotion": [],
                "beginner_explanation": [],
            },
            "audio_analysis": skipped_audio_analysis(),
            "ai_music_prompts": {"universal": "u", "professional": "p", "minimal": "m"},
            "style_tags": [],
        }
    )

    assert "Universal" in markdown
    assert "Professional" in markdown
    assert "Minimal" in markdown


def test_report_json_uses_canonical_sections() -> None:
    llm_result = MockLLMProvider().analyze_sync(song={"song_name": "Test"}, evidence=[])

    report = build_report_json(
        song={"song_name": "Test", "singer": "Singer", "writer": None},
        evidence=[],
        llm_result=llm_result,
        audio_analysis=skipped_audio_analysis(),
    )

    assert list(report) == [
        "song",
        "evidence_summary",
        "music_analysis",
        "audio_analysis",
        "ai_music_prompts",
        "style_tags",
    ]
    assert report["song"] == {"song_name": "Test", "singer": "Singer", "writer": None}
    assert report["evidence_summary"]["source_count"] == 0
    assert report["music_analysis"] == llm_result["music_analysis"]
    assert report["audio_analysis"]["status"] == "skipped"
    assert report["audio_analysis"]["future_supported_inputs"] == [
        "uploaded_audio_file",
        "local_audio_path",
        "approved_source_url",
    ]
    assert report["ai_music_prompts"] == llm_result["ai_music_prompts"]
    assert report["style_tags"] == llm_result["style_tags"]
