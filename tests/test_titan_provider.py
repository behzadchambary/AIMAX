import pytest

from aimax.providers import chat_completion, ProviderNotConfigured


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": "TITAN local ready"}}]}


def test_local_runtime_accepts_private_network_endpoint_without_cloud_key(monkeypatch):
    monkeypatch.setenv("AIMAX_TITAN_RUNTIME", "local")
    monkeypatch.setenv("AIMAX_TITAN_BASE_URL", "http://titan-inference:11434/v1")
    monkeypatch.setenv("AIMAX_TITAN_MODEL", "qwen-local")
    monkeypatch.delenv("AIMAX_TITAN_API_KEY", raising=False)
    calls = {}

    def fake_post(url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return FakeResponse()

    import aimax.providers as providers
    monkeypatch.setattr(providers.requests, "post", fake_post)
    answer, model = chat_completion([{"role": "user", "content": "hello"}])
    assert answer == "TITAN local ready"
    assert model == "qwen-local"
    assert calls["url"] == "http://titan-inference:11434/v1/chat/completions"
    assert "Authorization" not in calls["headers"]


def test_auto_runtime_still_requires_key_for_non_loopback_endpoint(monkeypatch):
    monkeypatch.setenv("AIMAX_TITAN_RUNTIME", "auto")
    monkeypatch.setenv("AIMAX_TITAN_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("AIMAX_TITAN_MODEL", "model")
    monkeypatch.delenv("AIMAX_TITAN_API_KEY", raising=False)
    with pytest.raises(ProviderNotConfigured):
        chat_completion([{"role": "user", "content": "hello"}])
