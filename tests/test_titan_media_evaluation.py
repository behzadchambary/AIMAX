import tempfile
import unittest
import wave
import shutil
import subprocess
from pathlib import Path

import torch

from titan_core.evaluate import is_abstention, normalize, token_f1
from titan_core.media import load_audio_features, load_image, load_video_frames


class TitanMediaAndEvaluationTests(unittest.TestCase):
    def test_persian_and_english_normalization(self):
        self.assertEqual(normalize("  سلام، TITAN! "), normalize("سلام titan"))
        self.assertEqual(token_f1("سلام دنیا", "سلام دنیا"), 1.0)
        self.assertGreater(token_f1("the blue sky", "blue sky"), 0.5)
        self.assertTrue(is_abstention("اطلاعات کافی ندارم"))
        self.assertTrue(is_abstention("I cannot determine this from the evidence."))
        self.assertFalse(is_abstention("The answer is Paris."))

    def test_local_image_preprocessing(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.png"
            Image.new("RGB", (32, 24), (20, 40, 60)).save(path)
            tensor = load_image(path, size=32)
            self.assertEqual(tuple(tensor.shape), (1, 3, 32, 32))
            self.assertTrue(torch.isfinite(tensor).all())
            self.assertGreaterEqual(float(tensor.min()), 0.0)
            self.assertLessEqual(float(tensor.max()), 1.0)

    def test_local_mp3_audio_decoding_when_ffmpeg_is_available(self):
        if shutil.which("ffmpeg") is None:
            self.skipTest("FFmpeg is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tone.mp3"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                "-i", "sine=frequency=440:duration=1", "-y", str(path),
            ], check=True, capture_output=True, timeout=30)
            features = load_audio_features(path, max_frames=32)
            self.assertEqual(features.shape[0:2], (1, 80))
            self.assertLessEqual(features.shape[-1], 32)
            self.assertTrue(torch.isfinite(features).all())
    def test_local_video_frame_extraction_when_ffmpeg_is_available(self):
        if shutil.which("ffmpeg") is None:
            self.skipTest("FFmpeg is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=red:s=64x64:d=1:r=2",
                "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=1:r=2",
                "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0,format=yuv420p[v]",
                "-map", "[v]", "-y", str(path),
            ], check=True, capture_output=True, timeout=30)
            frames = load_video_frames(path, size=32, max_frames=2, sample_fps=1.0)
            self.assertEqual(tuple(frames.shape), (1, 2, 3, 32, 32))
            self.assertTrue(torch.isfinite(frames).all())
            self.assertGreater(float((frames[:, 0] - frames[:, 1]).abs().mean()), 0.1)

    def test_local_wav_to_log_mel_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tone.wav"
            sample_rate = 16000
            samples = bytearray()
            import math, struct
            for index in range(3200):
                value = int(12000 * math.sin(2 * math.pi * 440 * index / sample_rate))
                samples.extend(struct.pack("<h", value))
            with wave.open(str(path), "wb") as stream:
                stream.setnchannels(1)
                stream.setsampwidth(2)
                stream.setframerate(sample_rate)
                stream.writeframes(bytes(samples))
            features = load_audio_features(path, max_frames=32)
            self.assertEqual(features.shape[0:2], (1, 80))
            self.assertLessEqual(features.shape[-1], 32)
            self.assertTrue(torch.isfinite(features).all())


if __name__ == "__main__":
    unittest.main()
