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
