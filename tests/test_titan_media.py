import pytest

from aimax.titan_media import (
    MediaNotConfigured, transcribe_audio, synthesize_speech,
    generate_image, generate_music, realtime_session,
)


def test_audio_transcription_requires_local_model_path(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_WHISPER_MODEL_PATH", str(tmp_path / "missing-whisper"))
    with pytest.raises(MediaNotConfigured):
        transcribe_audio(b"audio-bytes", "voice.wav", "audio/wav")


def test_speech_synthesis_requires_local_model_path(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_TTS_MODEL_PATH", str(tmp_path / "missing-tts"))
    with pytest.raises(MediaNotConfigured):
        synthesize_speech("سلام")


def test_image_generation_requires_local_model_path(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_IMAGE_MODEL_PATH", str(tmp_path / "missing-image"))
    with pytest.raises(MediaNotConfigured):
        generate_image("a blue geometric bird")


def test_music_generation_requires_local_model_path(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_MUSIC_MODEL_PATH", str(tmp_path / "missing-music"))
    with pytest.raises(MediaNotConfigured):
        generate_music("cinematic ambient", 20, "wav")


def test_music_generation_rejects_non_wav_until_local_encoder_is_added():
    with pytest.raises(ValueError, match="WAV"):
        generate_music("cinematic ambient", 20, "mp3")


def test_realtime_session_is_honest_about_turn_based_voice(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_WHISPER_MODEL_PATH", str(tmp_path / "missing-whisper"))
    monkeypatch.setenv("AIMAX_TITAN_TTS_MODEL_PATH", str(tmp_path / "missing-tts"))
    with pytest.raises(MediaNotConfigured):
        realtime_session()


def test_no_remote_inference_credentials_are_read(monkeypatch, tmp_path):
    monkeypatch.setenv("AIMAX_TITAN_API_KEY", "must-not-be-used")
    monkeypatch.setenv("AIMAX_AI_API_KEY", "must-not-be-used")
    monkeypatch.setenv("AIMAX_TITAN_WHISPER_MODEL_PATH", str(tmp_path / "missing"))
    with pytest.raises(MediaNotConfigured):
        transcribe_audio(b"audio-bytes", "voice.wav", "audio/wav")
