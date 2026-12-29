import sys
import types

import pytest

from aimax.titan_local import local_model_configured, local_chat_completion, LocalModelNotConfigured
from aimax.titan_local_media import LocalModalityNotConfigured


def test_local_runtime_requires_an_existing_absolute_model_file(monkeypatch, tmp_path):
    missing = tmp_path / "missing.gguf"
    monkeypatch.setenv("AIMAX_TITAN_MODEL_PATH", str(missing))
    assert local_model_configured() is False
    with pytest.raises(LocalModelNotConfigured):
        local_chat_completion([{"role": "user", "content": "hello"}])


def test_local_runtime_loads_gguf_without_api_key(monkeypatch, tmp_path):
    model_path = tmp_path / "titan-test.gguf"
    model_path.write_bytes(b"test model placeholder")
    calls = {}

    class FakeLlama:
        def __init__(self, **kwargs):
            calls["load"] = kwargs

        def create_chat_completion(self, **kwargs):
            calls["chat"] = kwargs
            return {"choices": [{"message": {"content": "پاسخ محلی TITAN"}}]}

    monkeypatch.setitem(sys.modules, "llama_cpp", types.SimpleNamespace(Llama=FakeLlama))
    monkeypatch.setenv("AIMAX_TITAN_MODEL_PATH", str(model_path))
    monkeypatch.delenv("AIMAX_TITAN_API_KEY", raising=False)
    monkeypatch.delenv("AIMAX_AI_API_KEY", raising=False)

    answer, model = local_chat_completion([{"role": "user", "content": "سلام"}])
    assert answer == "پاسخ محلی TITAN"
    assert model == "titan-test.gguf"
    assert calls["load"]["model_path"] == str(model_path)
    assert calls["chat"]["messages"] == [{"role": "user", "content": "سلام"}]


def test_self_hosted_titan_never_uses_provider_router(monkeypatch, tmp_path):
    import aimax.titan as titan

    model_path = tmp_path / "local.gguf"
    model_path.write_bytes(b"test")
    monkeypatch.setenv("AIMAX_TITAN_ENGINE", "self_hosted")
    monkeypatch.setenv("AIMAX_TITAN_MODEL_PATH", str(model_path))

    def local(messages, temperature=0.7):
        assert messages[0]["role"] == "system"
        return "local-only", "local.gguf"

    def forbidden(*args, **kwargs):
        raise AssertionError("external provider router must not be called")

    import importlib.util
    assert importlib.util.find_spec("aimax.providers") is None
    monkeypatch.setattr(titan, "local_chat_completion", local)
    assert titan.titan_completion([{"role": "user", "content": "hello"}]) == ("local-only", "local.gguf")


def test_self_hosted_status_hides_all_external_providers_and_modalities(monkeypatch, tmp_path):
    from aimax.titan import titan_status
    import aimax.titan_local as local_runtime
    monkeypatch.setattr(local_runtime, "_runtime_available", lambda: True)

    model_path = tmp_path / "local.gguf"
    model_path.write_bytes(b"test")
    monkeypatch.setenv("AIMAX_TITAN_ENGINE", "self_hosted")
    monkeypatch.setenv("AIMAX_TITAN_MODEL_PATH", str(model_path))
    monkeypatch.setenv("AIMAX_TITAN_API_KEY", "must-not-be-used")
    status = titan_status({"AI_PROVIDER_CONFIGURED": True})
    assert status["architecture"] == "native_self_hosted_multimodal_runtime"
    assert status["external_ai_services_enabled"] is False
    assert status["api_keys_required"] is False
    assert status["capabilities"]["text_reasoning"] is True
    assert status["capabilities"]["image_understanding"] is False
    assert status["capabilities"]["audio_input"] is False
    assert status["capabilities"]["image_generation"] is False


def test_self_hosted_mode_rejects_images_until_local_vision_adapter_exists(monkeypatch, tmp_path):
    import aimax.titan as titan

    model_path = tmp_path / "local.gguf"
    model_path.write_bytes(b"test")
    monkeypatch.setenv("AIMAX_TITAN_ENGINE", "self_hosted")
    monkeypatch.setenv("AIMAX_TITAN_MODEL_PATH", str(model_path))
    with pytest.raises(LocalModalityNotConfigured, match="بینایی"):
        titan.titan_completion([{"role": "user", "content": [
            {"type": "text", "text": "Describe"},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
        ]}])




def test_private_device_runtime_uses_authenticated_openai_compatible_endpoint(monkeypatch):
    import aimax.titan_local as runtime

    captured = {}
    class Response:
        def raise_for_status(self): pass
        def json(self):
            return {"choices": [{"message": {"content": "پاسخ از دستگاه خصوصی"}}]}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return Response()

    monkeypatch.setattr(runtime.requests, "post", fake_post)
    monkeypatch.delenv("AIMAX_TITAN_MODEL_PATH", raising=False)
    monkeypatch.setenv("AIMAX_TITAN_REMOTE_URL", "https://private-device.example")
    monkeypatch.setenv("AIMAX_TITAN_REMOTE_TOKEN", "x" * 64)
    answer, model = runtime.local_chat_completion([{"role": "user", "content": "سلام"}])
    assert answer == "پاسخ از دستگاه خصوصی"
    assert model == "AIMAX private device model"
    assert captured["url"] == "https://private-device.example/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer " + "x" * 64
    assert captured["json"]["messages"][0]["content"] == "سلام"


def test_private_device_runtime_rejects_http_and_short_tokens(monkeypatch):
    from aimax.titan_local import local_model_configured
    monkeypatch.delenv("AIMAX_TITAN_MODEL_PATH", raising=False)
    monkeypatch.setenv("AIMAX_TITAN_REMOTE_URL", "http://unsafe.example")
    monkeypatch.setenv("AIMAX_TITAN_REMOTE_TOKEN", "short")
    assert local_model_configured() is False
