import pytest

from aimax.titan_local_media import modality_status, analyze_images, LocalModalityNotConfigured


def test_vision_requires_a_local_model_directory(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_VISION_MODEL_PATH", str(tmp_path / "not-installed"))
    with pytest.raises(LocalModalityNotConfigured, match="بینایی"):
        analyze_images("Describe this", ["data:image/png;base64,AAAA"])


def test_modality_status_does_not_advertise_missing_models(monkeypatch, tmp_path):
    for name in (
        "AIMAX_TITAN_VISION_MODEL_PATH",
        "AIMAX_TITAN_WHISPER_MODEL_PATH",
        "AIMAX_TITAN_TTS_MODEL_PATH",
        "AIMAX_TITAN_IMAGE_MODEL_PATH",
        "AIMAX_TITAN_MUSIC_MODEL_PATH",
    ):
        monkeypatch.setenv(name, str(tmp_path / "missing"))
    status = modality_status()
    for name in ("vision", "transcription", "speech", "image_generation", "music_generation"):
        assert status[name] is False
    assert status["external_api_calls"] is False


def test_titan_accepts_only_main_chat_and_admin_modes():
    from aimax.titan import MODES
    assert MODES == {"chat", "admin"}
