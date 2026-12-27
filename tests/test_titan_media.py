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

def test_persian_piper_tts_uses_onnx_config_and_local_speaker(monkeypatch, tmp_path):
    import sys
    import types
    import wave

    from aimax.titan_local_media import synthesize_speech

    model_dir = tmp_path / "tts"
    onnx_dir = model_dir / "onnx"
    onnx_dir.mkdir(parents=True)
    model_file = onnx_dir / "model.onnx"
    config_file = onnx_dir / "model.onnx.json"
    model_file.write_bytes(b"onnx")
    config_file.write_text("{}", encoding="utf-8")
    calls = {}

    class FakeVoice:
        config = types.SimpleNamespace(num_speakers=7)

        def synthesize_wav(self, text, wav_file, syn_config=None):
            calls["text"] = text
            calls["speaker_id"] = syn_config.speaker_id
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(22050)
            wav_file.writeframes(b"\\x00\\x00" * 8)

    class FakeVoiceFactory:
        @staticmethod
        def load(path, config_path=None, use_cuda=False):
            calls["model_path"] = path
            calls["config_path"] = config_path
            calls["use_cuda"] = use_cuda
            return FakeVoice()

    class FakeSynthesisConfig:
        def __init__(self, speaker_id=0):
            self.speaker_id = speaker_id

    monkeypatch.setitem(sys.modules, "piper_tts", types.SimpleNamespace(
        PiperVoice=FakeVoiceFactory, SynthesisConfig=FakeSynthesisConfig
    ))
    monkeypatch.setitem(sys.modules, "onnxruntime", types.SimpleNamespace(
        get_available_providers=lambda: ["CPUExecutionProvider"]
    ))
    monkeypatch.setenv("AIMAX_TITAN_TTS_MODEL_PATH", str(model_dir))

    audio, mime, model = synthesize_speech("سلام", "3")
    assert audio.startswith(b"RIFF")
    assert mime == "audio/wav"
    assert model == "tts"
    assert calls["model_path"] == str(model_file)
    assert calls["config_path"] == str(config_file)
    assert calls["speaker_id"] == 3
    assert calls["use_cuda"] is False
