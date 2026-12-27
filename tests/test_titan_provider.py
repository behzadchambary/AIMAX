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


def test_provider_pool_fails_over_by_priority_without_exposing_secrets(monkeypatch):
    import json
    import requests
    import aimax.providers as providers

    monkeypatch.setenv("AIMAX_TITAN_PROVIDERS_JSON", json.dumps([
        {"id":"primary","base_url":"http://primary.internal/v1","model":"large-model","runtime":"local","priority":1,"capabilities":["text"]},
        {"id":"backup","base_url":"http://backup.internal/v1","model":"backup-model","runtime":"local","priority":2,"capabilities":["text"]},
    ]))
    monkeypatch.setenv("AIMAX_TITAN_PROVIDER_RETRIES", "1")
    calls=[]
    def fake_post(url, **kwargs):
        calls.append(url)
        if "primary" in url:
            raise requests.ConnectionError("primary unavailable")
        return FakeResponse()
    monkeypatch.setattr(providers.requests, "post", fake_post)
    answer, model=providers.chat_completion([{"role":"user","content":"hello"}])
    assert answer=="TITAN local ready"
    assert model=="backup-model"
    assert calls==[
        "http://primary.internal/v1/chat/completions",
        "http://backup.internal/v1/chat/completions",
    ]
    status=providers.provider_status()
    assert status["configured_count"]==2
    assert "key" not in str(status).lower()


def test_provider_pool_routes_vision_only_to_vision_capable_models(monkeypatch):
    import json
    import aimax.providers as providers

    monkeypatch.setenv("AIMAX_TITAN_PROVIDERS_JSON", json.dumps([
        {"id":"text-only","base_url":"http://text.internal/v1","model":"text-model","runtime":"local","priority":1,"capabilities":["text"]},
        {"id":"vision","base_url":"http://vision.internal/v1","model":"vision-model","runtime":"local","priority":2,"capabilities":["text","vision"]},
    ]))
    calls=[]
    def fake_post(url, **kwargs):
        calls.append(url)
        return FakeResponse()
    monkeypatch.setattr(providers.requests, "post", fake_post)
    answer, model=providers.chat_completion([{"role":"user","content":[
        {"type":"text","text":"Describe"},
        {"type":"image_url","image_url":{"url":"data:image/png;base64,AAAA"}},
    ]}])
    assert answer=="TITAN local ready"
    assert model=="vision-model"
    assert calls==["http://vision.internal/v1/chat/completions"]


def test_invalid_provider_pool_fails_closed(monkeypatch):
    import aimax.providers as providers
    monkeypatch.setenv("AIMAX_TITAN_PROVIDERS_JSON", "{not-json")
    assert providers.provider_configured("text") is False
    with pytest.raises(ProviderNotConfigured):
        providers.chat_completion([{"role":"user","content":"hello"}])


def test_provider_pool_can_target_a_specific_provider(monkeypatch):
    import json
    import aimax.providers as providers
    monkeypatch.setenv("AIMAX_TITAN_PROVIDERS_JSON", json.dumps([
        {"id":"one","base_url":"http://one.internal/v1","model":"model-one","runtime":"local","capabilities":["text"]},
        {"id":"two","base_url":"http://two.internal/v1","model":"model-two","runtime":"local","capabilities":["text"]},
    ]))
    calls=[]
    monkeypatch.setattr(providers.requests, "post", lambda url, **kwargs: (calls.append(url) or FakeResponse()))
    answer, model=providers.chat_completion([{"role":"user","content":"test"}],provider_id="two")
    assert model=="model-two"
    assert calls==["http://two.internal/v1/chat/completions"]
    with pytest.raises(ProviderNotConfigured):
        providers.chat_completion([{"role":"user","content":"test"}],provider_id="missing")


def test_local_runtime_rejects_public_unauthenticated_endpoint(monkeypatch):
    import json
    import aimax.providers as providers
    monkeypatch.setenv("AIMAX_TITAN_PROVIDERS_JSON", json.dumps([
        {"id":"unsafe","base_url":"https://public-model.example/v1","model":"model","runtime":"local","capabilities":["text"]}
    ]))
    assert providers.provider_configured("text") is False
    with pytest.raises(ProviderNotConfigured):
        providers.chat_completion([{"role":"user","content":"hello"}])
