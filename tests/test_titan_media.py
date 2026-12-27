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
