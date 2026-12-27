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
