"""Local preprocessing for image, WAV audio, and video into TITAN tensors.

No pretrained models or hosted inference are used. Audio features are computed
with torch STFT and a locally constructed mel filterbank.
"""
from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from io import BytesIO
from pathlib import Path

import torch
import torch.nn.functional as F


def load_image(path: str | Path, size: int = 112) -> torch.Tensor:
    if size < 8:
        raise ValueError("Image size must be at least 8 pixels.")
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Image preprocessing requires Pillow.") from exc
    with Image.open(path) as image:
        image = image.convert("RGB")
        image.thumbnail((size, size))
        canvas = Image.new("RGB", (size, size), (0, 0, 0))
        canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
        values = torch.frombuffer(bytearray(canvas.tobytes()), dtype=torch.uint8)
        return values.reshape(size, size, 3).permute(2, 0, 1).float().div_(255).unsqueeze(0)


def _read_wav(path: str | Path) -> tuple[torch.Tensor, int]:
    with wave.open(str(path), "rb") as stream:
        channels = stream.getnchannels()
        rate = stream.getframerate()
        width = stream.getsampwidth()
        frames = stream.readframes(stream.getnframes())
    if channels < 1 or rate < 1:
        raise ValueError("Invalid WAV channel count or sample rate.")
    if width == 1:
        data = torch.tensor(list(frames), dtype=torch.float32).sub_(128).div_(128)
    elif width == 2:
        import array
        values = array.array("h")
        values.frombytes(frames)
        data = torch.tensor(values.tolist(), dtype=torch.float32).div_(32768)
    elif width == 4:
        import array
        values = array.array("i")
        values.frombytes(frames)
        data = torch.tensor(values.tolist(), dtype=torch.float32).div_(2147483648)
    else:
        raise ValueError("Only 8/16/32-bit PCM WAV files are supported.")
    if data.numel() % channels:
        raise ValueError("WAV sample count is not divisible by channel count.")
    mono = data.reshape(-1, channels).mean(dim=1)
    return mono, rate


def _read_audio(path: str | Path, target_rate: int = 16000) -> tuple[torch.Tensor, int]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    try:
        return _read_wav(source)
    except (wave.Error, EOFError, OSError):
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(source),
            "-vn", "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1",
            "-ar", str(target_rate), "pipe:1",
        ]
        try:
            result = subprocess.run(command, check=True, capture_output=True, timeout=180)
        except FileNotFoundError as exc:
            raise RuntimeError("Non-WAV audio decoding requires FFmpeg on PATH.") from exc
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"FFmpeg could not decode audio: {exc.stderr.decode(errors='replace')[:300]}") from exc
        if not result.stdout:
            raise ValueError("Audio decoder returned no samples.")
        samples = torch.frombuffer(bytearray(result.stdout), dtype=torch.int16).float().div_(32768)
        return samples, target_rate

def _hz_to_mel(value: torch.Tensor) -> torch.Tensor:
    return 2595.0 * torch.log10(1.0 + value / 700.0)


def _mel_filterbank(sample_rate: int, n_fft: int, n_mels: int) -> torch.Tensor:
    low = _hz_to_mel(torch.tensor(0.0))
    high = _hz_to_mel(torch.tensor(sample_rate / 2.0))
    points = torch.linspace(low, high, n_mels + 2)
    hz = 700.0 * (torch.pow(10.0, points / 2595.0) - 1.0)
    bins = torch.floor((n_fft + 1) * hz / sample_rate).long()
    bank = torch.zeros(n_mels, n_fft // 2 + 1)
    for index in range(n_mels):
        left, center, right = bins[index:index + 3].tolist()
        center = max(center, left + 1)
        right = max(right, center + 1)
        for column in range(left, min(center, bank.shape[1])):
            bank[index, column] = (column - left) / (center - left)
        for column in range(center, min(right, bank.shape[1])):
            bank[index, column] = (right - column) / (right - center)
    return bank


def load_audio_features(
    path: str | Path, *, sample_rate: int = 16000, n_mels: int = 80,
    max_frames: int = 256,
) -> torch.Tensor:
    if sample_rate < 1000 or n_mels < 8 or max_frames < 1:
        raise ValueError("Invalid audio feature configuration.")
    waveform, source_rate = _read_audio(path, sample_rate)
    if waveform.numel() == 0:
        raise ValueError("Audio file contains no samples.")
    if source_rate != sample_rate:
        new_length = max(1, round(waveform.numel() * sample_rate / source_rate))
        waveform = F.interpolate(
            waveform.view(1, 1, -1), size=new_length, mode="linear", align_corners=False
        ).view(-1)
    n_fft, hop = 400, 160
    if waveform.numel() < n_fft:
        waveform = F.pad(waveform, (0, n_fft - waveform.numel()))
    spectrum = torch.stft(
        waveform, n_fft=n_fft, hop_length=hop, win_length=n_fft,
        window=torch.hann_window(n_fft), return_complex=True,
    ).abs().pow(2)
    mel = _mel_filterbank(sample_rate, n_fft, n_mels) @ spectrum
    features = torch.log(mel.clamp_min(1e-8))
    if features.shape[-1] > max_frames:
        features = F.adaptive_avg_pool1d(features.unsqueeze(0), max_frames).squeeze(0)
    return features.unsqueeze(0)


def load_video_frames(
    path: str | Path, *, size: int = 112, max_frames: int = 4,
    sample_fps: float = 0.5,
) -> torch.Tensor:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Video preprocessing requires Pillow.") from exc
    if size < 8 or max_frames < 1 or sample_fps <= 0:
        raise ValueError("Invalid video sampling configuration.")
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    try:
        probe = subprocess.run([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(source),
        ], check=True, capture_output=True, text=True, timeout=30)
        duration = float(probe.stdout.strip())
    except FileNotFoundError as exc:
        raise RuntimeError("Video preprocessing requires FFmpeg and ffprobe on PATH.") from exc
    except (subprocess.CalledProcessError, ValueError) as exc:
        raise ValueError("Could not determine video duration for even temporal sampling.") from exc
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Video duration must be finite and positive.")
    effective_fps = min(sample_fps, max_frames / duration)
    with tempfile.TemporaryDirectory(prefix="titan-video-") as directory:
        pattern = str(Path(directory) / "frame-%04d.png")
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(source),
            "-vf", f"fps={effective_fps:.8f},scale={size}:{size}:force_original_aspect_ratio=decrease,pad={size}:{size}:(ow-iw)/2:(oh-ih)/2",
            "-frames:v", str(max_frames), pattern,
        ]
        try:
            subprocess.run(command, check=True, capture_output=True, timeout=120)
        except FileNotFoundError as exc:
            raise RuntimeError("Video preprocessing requires FFmpeg on PATH.") from exc
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"FFmpeg could not decode video: {exc.stderr.decode(errors='replace')[:300]}") from exc
        frames = sorted(Path(directory).glob("frame-*.png"))
        if not frames:
            raise ValueError("No video frames could be decoded.")
        tensors = [load_image(frame, size).squeeze(0) for frame in frames]
        return torch.stack(tensors).unsqueeze(0)
