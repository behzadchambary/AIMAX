import pytest

@pytest.fixture(autouse=True)
def legacy_media_transport_tests(monkeypatch):
    monkeypatch.setenv("AIMAX_TITAN_ENGINE", "hybrid")

import pytest

from aimax.titan_media import (
    MediaNotConfigured, MediaProviderError, transcribe_audio, synthesize_speech,
)


class Response:
    content = b"mp3-bytes"
    headers = {"Content-Type": "audio/mpeg"}
    def raise_for_status(self): pass
    def json(self): return {"text": "سلام، این یک آزمایش است."}


def test_transcription_uses_configured_model_and_multipart(monkeypatch):
    monkeypatch.setenv("AIMAX_TITAN_TRANSCRIPTION_URL", "https://provider.test/v1/audio/transcriptions")
    monkeypatch.setenv("AIMAX_TITAN_TRANSCRIPTION_MODEL", "whisper-test")
    monkeypatch.setenv("AIMAX_TITAN_API_KEY", "secret-test")
    calls = {}
    def fake_post(url, **kwargs):
        calls.update(url=url, **kwargs)
        return Response()
    import aimax.titan_media as media
    monkeypatch.setattr(media.requests, "post", fake_post)
    result = transcribe_audio(b"audio", "voice.webm", "audio/webm")
    assert result == {"text": "سلام، این یک آزمایش است.", "model": "whisper-test"}
    assert calls["data"] == {"model": "whisper-test"}
    assert calls["files"]["file"][0] == "voice.webm"
    assert calls["headers"]["Authorization"] == "Bearer secret-test"


def test_transcription_fails_closed_when_not_configured(monkeypatch):
    monkeypatch.delenv("AIMAX_TITAN_TRANSCRIPTION_URL", raising=False)
    monkeypatch.delenv("AIMAX_TITAN_TRANSCRIPTION_MODEL", raising=False)
    with pytest.raises(MediaNotConfigured):
        transcribe_audio(b"audio", "voice.wav", "audio/wav")


def test_speech_output_is_binary_and_reports_mime(monkeypatch):
    monkeypatch.setenv("AIMAX_TITAN_SPEECH_URL", "https://provider.test/v1/audio/speech")
    monkeypatch.setenv("AIMAX_TITAN_SPEECH_MODEL", "tts-test")
    import aimax.titan_media as media
    monkeypatch.setattr(media.requests, "post", lambda *a, **k: Response())
    raw, mime, model = synthesize_speech("سلام")
    assert raw == b"mp3-bytes"
    assert mime == "audio/mpeg"
    assert model == "tts-test"


def test_image_generation_uses_b64_json_contract(monkeypatch):
    import base64
    import aimax.titan_media as media
    monkeypatch.setenv("AIMAX_TITAN_IMAGE_URL", "https://provider.test/v1/images/generations")
    monkeypatch.setenv("AIMAX_TITAN_IMAGE_MODEL", "image-test")
    class ImageResponse(Response):
        def json(self):
            return {"data":[{"b64_json":base64.b64encode(b"png-data").decode()}]}
    monkeypatch.setattr(media.requests, "post", lambda *a, **k: ImageResponse())
    raw, mime, model = media.generate_image("a blue geometric bird")
    assert (raw, mime, model) == (b"png-data", "image/png", "image-test")


def test_music_generation_accepts_audio_response(monkeypatch):
    import aimax.titan_media as media
    monkeypatch.setenv("AIMAX_TITAN_MUSIC_URL", "https://provider.test/v1/music")
    monkeypatch.setenv("AIMAX_TITAN_MUSIC_MODEL", "music-test")
    class MusicResponse(Response):
        content = b"music-bytes"
        headers = {"Content-Type":"audio/mpeg"}
    calls = {}
    def fake_post(url, **kwargs):
        calls.update(kwargs)
        return MusicResponse()
    monkeypatch.setattr(media.requests, "post", fake_post)
    raw, mime, model = media.generate_music("cinematic ambient", 45, "mp3")
    assert raw == b"music-bytes"
    assert mime == "audio/mpeg"
    assert model == "music-test"
    assert calls["json"]["duration"] == 45
