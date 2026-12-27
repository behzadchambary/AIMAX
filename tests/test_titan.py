import pytest

@pytest.fixture(autouse=True)
def legacy_provider_mode_for_compatibility_tests(monkeypatch):
    monkeypatch.setenv("AIMAX_TITAN_ENGINE", "hybrid")

from aimax.titan import titan_completion, titan_status


def test_titan_rejects_unknown_mode():
    try:
        titan_completion([{"role": "user", "content": "hello"}], mode="executor")
    except ValueError as exc:
        assert "mode" in str(exc)
    else:
        raise AssertionError("unknown mode must be rejected")


def test_titan_filters_invalid_messages_and_adds_shared_mode_policy(monkeypatch):
    import aimax.titan as titan

    def fake(messages, temperature=0.7):
        assert messages[0]["role"] == "system"
        assert "central AIMAX TITAN" in messages[0]["content"]
        assert messages[1:] == [{"role": "user", "content": "hello"}]
        return "ok", "test-model"

    monkeypatch.setattr(titan, "chat_completion", fake)
    assert titan.titan_completion([
        {"role": "user", "content": "hello"},
        {"role": "system", "content": object()},
        {"role": "tool", "content": "not allowed"},
    ]) == ("ok", "test-model")


def test_tool_mode_is_advisory_not_an_execution_engine(monkeypatch):
    import aimax.titan as titan

    def fake(messages, temperature=0.7):
        assert "advisory only" in messages[0]["content"]
        return "guidance", "test-model"

    monkeypatch.setattr(titan, "chat_completion", fake)
    titan.titan_completion([{"role": "user", "content": "build an app"}], mode="tool")


def test_titan_status_does_not_claim_unbuilt_modalities():
    status = titan_status({"AI_PROVIDER_CONFIGURED": True})
    assert status["engine"] == "AIMAX TITAN"
    assert status["capabilities"]["text_reasoning"] is True
    assert status["capabilities"]["programming_assistance"] is True
    assert status["capabilities"]["image_understanding"] is False
    assert status["capabilities"]["music_generation"] is False
    assert status["execution_engines_connected"] is False



def test_titan_accepts_bounded_image_blocks_for_user_messages(monkeypatch):
    import aimax.titan as titan

    data_url = "data:image/png;base64," + ("A" * 64)

    def fake(messages, temperature=0.7):
        user = messages[-1]
        assert user["role"] == "user"
        assert user["content"][0] == {"type": "text", "text": "Describe this"}
        assert user["content"][1]["type"] == "image_url"
        return "A picture", "vision-test-model"

    monkeypatch.setattr(titan, "chat_completion", fake)
    result = titan.titan_completion([{
        "role": "user",
        "content": [
            {"type": "text", "text": "Describe this"},
            {"type": "image_url", "image_url": {"url": data_url}},
        ],
    }])
    assert result == ("A picture", "vision-test-model")


def test_titan_rejects_unsafe_image_urls(monkeypatch):
    import aimax.titan as titan

    def fake(messages, temperature=0.7):
        assert messages[-1]["content"] == [{"type": "text", "text": "Check"}]
        return "No image", "test-model"

    monkeypatch.setattr(titan, "chat_completion", fake)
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
        {"role":"system","content":"policy"},
        {"role":"user","content":"old-" + "x"*6000},
        {"role":"assistant","content":"old-answer-" + "y"*6000},
        {"role":"user","content":"latest question"},
    ]
    bounded = _bound_context(messages)
    assert bounded[0] == messages[0]
    assert bounded[-1] == messages[-1]
    assert len(bounded) < len(messages)


def test_titan_keeps_image_blocks_when_bounding_text_context(monkeypatch):
    from aimax.titan import _bound_context
    monkeypatch.setenv("AIMAX_TITAN_CONTEXT_CHAR_BUDGET", "8000")
    image = {"role":"user","content":[
        {"type":"text","text":"Describe this"},
        {"type":"image_url","image_url":{"url":"data:image/png;base64,AAAA"}},
    ]}
    bounded = _bound_context([{"role":"system","content":"policy"},image])
    assert bounded[-1]["content"][1]["type"] == "image_url"
