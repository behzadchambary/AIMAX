"""Self-hosted local multimodal models for AIMAX TITAN.

Every model is loaded from a local filesystem path with local_files_only enabled.
No model download, external inference endpoint, or API credential is used here.
"""
from __future__ import annotations

import base64
import io
import os
import importlib.util
import tempfile
import threading
import wave
from pathlib import Path

from .titan_errors import LocalModelNotConfigured, LocalInferenceError
from .titan_gpu import gpu_inference_slot

_lock = threading.RLock()
_models = {}



class LocalModalityNotConfigured(LocalModelNotConfigured):
    pass


class LocalModalityError(LocalInferenceError):
    pass


def _model_path(env_name: str) -> Path:
    raw = os.getenv(env_name, "").strip()
    path = Path(raw).expanduser() if raw else None
    if path is None or not path.is_absolute() or not path.exists():
        raise LocalModalityNotConfigured({"vision":"مدل بینایی محلی نصب نشده است.","transcription":"مدل تبدیل گفتار به متن محلی نصب نشده است.","speech":"مدل تولید گفتار محلی نصب نشده است.","image_generation":"مدل تولید تصویر محلی نصب نشده است.","music_generation":"مدل تولید موسیقی محلی نصب نشده است."}.get(env_name.replace("AIMAX_TITAN_", "").replace("_MODEL_PATH", "").lower(), "مدل محلی این قابلیت نصب نشده است."))
    return path.resolve()


def _device():
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def modality_status() -> dict:
    paths = {
        "vision": "AIMAX_TITAN_VISION_MODEL_PATH",
        "transcription": "AIMAX_TITAN_WHISPER_MODEL_PATH",
        "speech": "AIMAX_TITAN_TTS_MODEL_PATH",
        "image_generation": "AIMAX_TITAN_IMAGE_MODEL_PATH",
        "music_generation": "AIMAX_TITAN_MUSIC_MODEL_PATH",
    }
    dependencies = {
        "vision": ("torch", "transformers", "PIL"),
        "transcription": ("torch", "faster_whisper"),
        "speech": ("piper_tts", "onnxruntime", "numpy"),
        "image_generation": ("torch", "diffusers", "safetensors"),
        "music_generation": ("torch", "stable_audio_3", "soundfile"),
    }
    status = {}
    for key, env_name in paths.items():
        raw = os.getenv(env_name, "").strip()
        path = Path(raw).expanduser() if raw else None
        files_present = bool(path and path.is_absolute() and path.exists())
        if files_present and key == "vision":
            files_present = path.is_dir() and (path / "config.json").is_file() and any(path.rglob("*.safetensors"))
        elif files_present and key == "transcription":
            files_present = path.is_dir() and (path / "config.json").is_file() and (path / "model.bin").is_file()
        elif files_present and key == "speech":
            files_present = path.is_dir() and (path / "onnx" / "model.onnx.json").is_file() and (path / "onnx" / "model.onnx").is_file()
        elif files_present and key == "image_generation":
            files_present = path.is_dir() and (path / "model_index.json").is_file()
        elif files_present and key == "music_generation":
            hf_cache = Path(os.getenv("HF_HUB_CACHE", str(Path(os.getenv("HF_HOME", str(path))).expanduser() / "hub"))).expanduser()
            cache = hf_cache / "models--stabilityai--stable-audio-3-small-music" / "snapshots"
            files_present = cache.is_dir() and any(cache.iterdir())
        packages_ready = all(importlib.util.find_spec(package) is not None for package in dependencies[key])
        status[key] = files_present and packages_ready
    status["device"] = _device()
    status["gpu_available"] = status["device"] == "cuda"
    status["external_api_calls"] = False
    return status


def _inference_lock(key):
    return gpu_inference_slot()


def _load(key, path, loader):
    cache_key = (key, str(path), os.getenv("AIMAX_TITAN_DEVICE", "auto"))
    with _lock:
        if cache_key not in _models:
            try:
                with gpu_inference_slot():
                    _models[cache_key] = loader(path)
            except LocalModalityNotConfigured:
                raise
            except Exception as exc:
                raise LocalModalityError(f"بارگذاری مدل محلی {key} ناموفق بود.") from exc
        return _models[cache_key]


def _decode_image(value: str):
    from PIL import Image
    if not isinstance(value, str) or not value.startswith("data:image/") or "," not in value:
        raise ValueError("تصویر باید به صورت data URL محلی ارسال شود.")
    header, encoded = value.split(",", 1)
    if ";base64" not in header:
        raise ValueError("قالب تصویر معتبر نیست.")
    raw = base64.b64decode(encoded, validate=True)
    if not raw or len(raw) > 6 * 1024 * 1024:
        raise ValueError("اندازه تصویر معتبر نیست.")
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    image.thumbnail((1536, 1536))
    return image


def analyze_images(prompt: str, images: list[str]) -> tuple[str, str]:
    path = _model_path("AIMAX_TITAN_VISION_MODEL_PATH")
    def loader(model_path):
        import torch
        from transformers import AutoProcessor
        try:
            from transformers import AutoModelForImageTextToText as ModelClass
        except ImportError:
            from transformers import AutoModelForVision2Seq as ModelClass
        processor = AutoProcessor.from_pretrained(str(model_path), local_files_only=True, trust_remote_code=False)
        model = ModelClass.from_pretrained(
            str(model_path), local_files_only=True, trust_remote_code=False,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto" if torch.cuda.is_available() else None,
        )
        if not torch.cuda.is_available():
            model.to("cpu")
        return processor, model
    processor, model = _load("vision", path, loader)
    try:
        import torch
        from transformers import pipeline
        decoded = [_decode_image(item) for item in images[:6]]
        # Prefer the model's native chat template when provided (Qwen/LLaVA family).
        messages = [{"role": "user", "content": [{"type": "text", "text": prompt}] +
                     [{"type": "image"} for _ in decoded]}]
        if hasattr(processor, "apply_chat_template"):
            rendered = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
            inputs = processor(text=rendered, images=decoded, return_tensors="pt")
        else:
            inputs = processor(text=prompt, images=decoded, return_tensors="pt")
        device = next(model.parameters()).device
        inputs = {k: v.to(device) if hasattr(v, "to") else v for k, v in inputs.items()}
        with _inference_lock("vision"), torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=1024, do_sample=False)
        if "input_ids" in inputs and output.shape[-1] > inputs["input_ids"].shape[-1]:
            output = output[:, inputs["input_ids"].shape[-1]:]
        answer = processor.batch_decode(output, skip_special_tokens=True)[0]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("empty vision output")
        return answer.strip(), path.name
    except Exception as exc:
        raise LocalModalityError("تحلیل تصویر با مدل بینایی محلی ناموفق بود؛ سازگاری مدل و قالب گفتگو را بررسی کنید.") from exc


def transcribe_audio(data: bytes, filename: str, content_type: str) -> dict:
    if not data or len(data) > 20 * 1024 * 1024:
        raise ValueError("حجم فایل صوتی باید کمتر از ۲۰ مگابایت باشد.")
    path = _model_path("AIMAX_TITAN_WHISPER_MODEL_PATH")
    def loader(model_path):
        from faster_whisper import WhisperModel
        device = _device()
        compute = os.getenv("AIMAX_TITAN_WHISPER_COMPUTE_TYPE", "float16" if device == "cuda" else "int8")
        return WhisperModel(str(model_path), device=device, compute_type=compute)
    model = _load("whisper", path, loader)
    suffix = Path(filename).suffix or ".audio"
    with tempfile.NamedTemporaryFile(suffix=suffix) as stream:
        stream.write(data)
        stream.flush()
        try:
            with _inference_lock("whisper"):
                segments, info = model.transcribe(stream.name, beam_size=5, vad_filter=True)
                text = " ".join(segment.text.strip() for segment in segments).strip()
        except Exception as exc:
            raise LocalModalityError("تبدیل گفتار به متن با مدل محلی ناموفق بود.") from exc
    if not text:
        raise LocalModalityError("مدل محلی گفتار متنی تشخیص نداد.")
    return {"text": text, "model": path.name, "language": getattr(info, "language", None)}


def synthesize_speech(text: str, voice: str = "") -> tuple[bytes, str, str]:
    if not text or len(text) > 8000:
        raise ValueError("متن گفتار باید بین ۱ تا ۸۰۰۰ نویسه باشد.")
    path = _model_path("AIMAX_TITAN_TTS_MODEL_PATH")
    def loader(model_path):
        from piper_tts import PiperVoice
        if model_path.is_dir():
            candidates = [model_path / "onnx" / "model.onnx", model_path / "model.onnx"]
            model_file = next((item for item in candidates if item.is_file()), None)
            if model_file is None:
                model_file = next(iter(model_path.rglob("*.onnx")), None)
            config_file = model_path / "onnx" / "model.onnx.json"
        else:
            model_file = model_path
            config_file = model_path.with_suffix(".onnx.json")
        if model_file is None or not model_file.is_file() or not config_file.is_file():
            raise LocalModalityNotConfigured("فایل مدل ONNX و config.json گفتار فارسی پیدا نشد.")
        import onnxruntime
        use_cuda = "CUDAExecutionProvider" in onnxruntime.get_available_providers()
        return PiperVoice.load(str(model_file), config_path=str(config_file), use_cuda=use_cuda)
    synthesizer = _load("tts", path, loader)
    try:
        speaker_id = int(voice) if str(voice).strip().isdigit() else 0
        speaker_count = int(getattr(synthesizer.config, "num_speakers", 1))
        if not 0 <= speaker_id < max(1, speaker_count):
            speaker_id = 0
        buffer = io.BytesIO()
        from piper_tts import SynthesisConfig
        synthesis_config = SynthesisConfig(speaker_id=speaker_id)
        with _inference_lock("tts"), wave.open(buffer, "wb") as wav_file:
            synthesizer.synthesize_wav(text, wav_file, syn_config=synthesis_config)
        return buffer.getvalue(), "audio/wav", path.name
    except Exception as exc:
        raise LocalModalityError("تولید گفتار فارسی با مدل محلی ناموفق بود.") from exc


def generate_image(prompt: str, size: str = "1024x1024") -> tuple[bytes, str, str]:
    if not prompt or len(prompt) > 4000:
        raise ValueError("توضیحات تصویر معتبر نیست.")
    dimensions = {"512x512": (512, 512), "768x768": (768, 768),
                  "1024x1024": (1024, 1024), "1024x1536": (1024, 1536),
                  "1536x1024": (1536, 1024)}
    if size not in dimensions:
        raise ValueError("ابعاد تصویر پشتیبانی نمی‌شود.")
    path = _model_path("AIMAX_TITAN_IMAGE_MODEL_PATH")
    def loader(model_path):
        import torch
        from diffusers import DiffusionPipeline
        pipe = DiffusionPipeline.from_pretrained(
            str(model_path), torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            local_files_only=True, use_safetensors=True,
        )
        if torch.cuda.is_available():
            pipe.enable_model_cpu_offload()
        else:
            if hasattr(pipe, "enable_attention_slicing"):
                pipe.enable_attention_slicing()
        return pipe
    pipe = _load("image_generation", path, loader)
    try:
        width, height = dimensions[size]
        class_name = type(pipe).__name__.lower()
        is_flux = "flux" in class_name
        guidance = 1.0 if "flux2" in class_name else (0.0 if is_flux else 7.0)
        with _inference_lock("image_generation"):
            result = pipe(prompt=prompt, width=width, height=height,
                          num_inference_steps=4 if is_flux else 30,
                          guidance_scale=guidance)
        buffer = io.BytesIO()
        result.images[0].save(buffer, format="PNG")
        return buffer.getvalue(), "image/png", path.name
    except Exception as exc:
        raise LocalModalityError("تولید تصویر با مدل محلی ناموفق بود.") from exc


def generate_music(prompt: str, duration: int = 20, output_format: str = "wav") -> tuple[bytes, str, str]:
    if not prompt or len(prompt) > 2000 or not 5 <= int(duration) <= 120:
        raise ValueError("توضیحات یا مدت موسیقی معتبر نیست.")
    if output_format != "wav":
        raise ValueError("خروجی موسیقی محلی فعلاً WAV است.")
    cache_root = _model_path("AIMAX_TITAN_MUSIC_MODEL_PATH")
    def loader(_model_path):
        # The Stable Audio 3 package resolves model artifacts from the local HF cache.
        # Offline mode is forced before import so a cache miss can never trigger a download.
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        from stable_audio_3 import StableAudioModel
        return StableAudioModel.from_pretrained("small-music", device=_device(), model_half=True)
    model = _load("music_generation", cache_root, loader)
    try:
        import numpy as np
        import soundfile as sf
        with _inference_lock("music_generation"):
            audio = model.generate(prompt=prompt, duration=int(duration), steps=8, cfg_scale=1.0)
        samples = audio[0].detach().float().cpu().numpy().T
        sample_rate = int(model.model.sample_rate)
        buffer = io.BytesIO()
        sf.write(buffer, np.asarray(samples), sample_rate, format="WAV")
        return buffer.getvalue(), "audio/wav", "stable-audio-3-small-music"
    except Exception as exc:
        raise LocalModalityError("تولید موسیقی با مدل محلی Stable Audio 3 ناموفق بود.") from exc
