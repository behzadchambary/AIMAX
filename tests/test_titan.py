import pytest

from aimax.titan import titan_completion, titan_status


def test_titan_rejects_unknown_mode():
    with pytest.raises(ValueError, match="mode"):
        titan_completion([{"role": "user", "content": "hello"}], mode="tool")


def test_titan_filters_invalid_messages_and_uses_local_text_runtime(monkeypatch):
    import aimax.titan as titan

    def fake(messages, temperature=0.7):
        assert messages[0]["role"] == "system"
        assert "central AIMAX TITAN" in messages[0]["content"]
        assert messages[1:] == [{"role": "user", "content": "hello"}]
        return "ok", "local-test-model"

    monkeypatch.setattr(titan, "local_chat_completion", fake)
    assert titan.titan_completion([
        {"role": "user", "content": "hello"},
        {"role": "system", "content": object()},
        {"role": "tool", "content": "not allowed"},
    ]) == ("ok", "local-test-model")


def test_titan_only_accepts_chat_and_admin_modes():
    from aimax.titan import MODES
    assert MODES == {"chat", "admin"}


def test_titan_status_never_advertises_missing_local_modalities(monkeypatch):
    import aimax.titan as titan
    monkeypatch.setattr(titan, "local_model_configured", lambda: True)
    monkeypatch.setattr(titan, "local_model_status", lambda: {"configured": True, "api_key_required": False})
    monkeypatch.setattr(titan, "modality_status", lambda: {
        "vision": False, "transcription": False, "speech": False,
        "image_generation": False, "music_generation": False,
        "device": "cpu", "gpu_available": False, "external_api_calls": False,
    })
    status = titan_status({"AI_PROVIDER_CONFIGURED": True})
    assert status["engine"] == "AIMAX TITAN"
    assert status["architecture"] == "native_self_hosted_multimodal_runtime"
    assert status["external_ai_services_enabled"] is False
    assert status["api_keys_required"] is False
    assert status["gpu_execution"]["concurrency"] == 1
    assert status["modes"] == ["main_chat", "admin_assistant"]
    assert status["capabilities"]["text_reasoning"] is True
    assert status["capabilities"]["programming_assistance"] is True
    assert status["capabilities"]["image_understanding"] is False
    assert status["capabilities"]["music_generation"] is False
    assert status["capabilities"]["live_voice"] is False
    assert status["execution_engines_connected"] is False


def test_titan_routes_images_to_local_vision_only(monkeypatch):
    import aimax.titan as titan
    monkeypatch.setattr(titan, "analyze_images", lambda prompt, images: (prompt + " local vision", "vision-local"))
    def forbidden(*args, **kwargs):
        raise AssertionError("text/provider router must not process image input")
    monkeypatch.setattr(titan, "local_chat_completion", forbidden)
    data_url = "data:image/png;base64," + ("A" * 64)
    result = titan.titan_completion([{
        "role": "user",
        "content": [
            {"type": "text", "text": "Describe this"},
            {"type": "image_url", "image_url": {"url": data_url}},
        ],
    }])
    assert result[0].endswith("Describe this local vision")
    assert result[1] == "vision-local"


def test_titan_rejects_unsafe_image_urls(monkeypatch):
    import aimax.titan as titan
    def fake(messages, temperature=0.7):
        assert messages[-1]["content"] == [{"type": "text", "text": "Check"}]
        return "No image", "local-test-model"
    monkeypatch.setattr(titan, "local_chat_completion", fake)
    titan.titan_completion([{
        "role": "user",
        "content": [
            {"type": "text", "text": "Check"},
            {"type": "image_url", "image_url": {"url": "file:///etc/passwd"}},
        ],
    }])


def test_titan_bounds_old_context_but_preserves_system_and_latest_turn(monkeypatch):
    from aimax.titan import _bound_context
    monkeypatch.setenv("AIMAX_TITAN_CONTEXT_CHAR_BUDGET", "8000")
    messages = [
        {"role": "system", "content": "policy"},
        {"role": "user", "content": "old-" + "x" * 6000},
        {"role": "assistant", "content": "old-answer-" + "y" * 6000},
        {"role": "user", "content": "latest question"},
    ]
    bounded = _bound_context(messages)
    assert bounded[0] == messages[0]
    assert bounded[-1] == messages[-1]
    assert len(bounded) < len(messages)


def test_titan_keeps_image_blocks_when_bounding_text_context(monkeypatch):
    from aimax.titan import _bound_context
    monkeypatch.setenv("AIMAX_TITAN_CONTEXT_CHAR_BUDGET", "8000")
    image = {"role": "user", "content": [
        {"type": "text", "text": "Describe this"},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
    ]}
    bounded = _bound_context([{"role": "system", "content": "policy"}, image])
    assert bounded[-1]["content"][1]["type"] == "image_url"
