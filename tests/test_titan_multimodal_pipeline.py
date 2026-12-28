import json
import tempfile
import unittest
from pathlib import Path
from argparse import Namespace

import torch

from titan_core.bpe_tokenizer import BPETokenizer, tokenizer_from_checkpoint
from titan_core.config import ModelConfig
from titan_core.model import TitanLanguageModel
from titan_core.multimodal import ModalityConfig
from titan_core.train import save_checkpoint
from titan_core.evaluate_multimodal import evaluate_multimodal
from titan_core.multimodal_data import build_multimodal_manifest, validate_multimodal_manifest
from titan_core.provenance import sha256_file, write_manifest
from titan_core.train_multimodal import prepare_record, train
from titan_core.unified_inference import load_unified_model
from titan_core.tokenizer import ByteTokenizer


class TitanMultimodalPipelineTests(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        self.Image = Image

    def test_paired_image_preprocessing_and_manifest_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "sample.png"
            self.Image.new("RGB", (40, 40), (200, 30, 20)).save(image)
            data = root / "pairs.jsonl"
            rows = [{"kind":"image", "path":"sample.png", "language":"en", "prompt":"What is shown?", "answer":"A red square."}]
            data.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
            manifest = build_multimodal_manifest(
                data, rights_basis="user-owned", rights_reference="owner-created test sample",
                source_description="Synthetic unit test pair", languages=["en"],
            )
            manifest_path = root / "manifest.json"
            write_manifest(manifest, manifest_path)
            checked = validate_multimodal_manifest(data, manifest_path)
            self.assertEqual(len(checked["multimodal_assets"]), 1)
            inputs, targets, modalities = prepare_record(rows[0], ByteTokenizer(), 256, root)
            self.assertEqual(tuple(inputs.shape)[0], 1)
            self.assertEqual(tuple(targets.shape), tuple(inputs.shape))
            self.assertEqual(tuple(modalities["images"].shape), (1, 3, 112, 112))
            _, _, cached_modalities = prepare_record(rows[0], ByteTokenizer(), 256, root)
            self.assertIs(modalities["images"], cached_modalities["images"])
            image.write_bytes(image.read_bytes() + b"tamper")
            with self.assertRaises(ValueError):
                validate_multimodal_manifest(data, manifest_path)

    def test_one_step_multimodal_training_and_checkpoint_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "sample.png"
            self.Image.new("RGB", (40, 40), (10, 100, 200)).save(image)
            data = root / "pairs.jsonl"
            rows = [
                {"kind":"image", "path":"sample.png", "language":"en", "prompt":f"Describe item {i}", "answer":f"A blue object number {i}."}
                for i in range(4)
            ]
            data.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
            tokenizer_path = root / "bpe.json"
            bpe = BPETokenizer.train(
                ["Describe item blue object number red square TITAN. " * 80],
                vocab_size=260, min_frequency=2,
            )
            bpe.save(tokenizer_path)
            manifest = build_multimodal_manifest(
                data, rights_basis="user-owned", rights_reference="synthetic test data",
                source_description="Synthetic multimodal training smoke test", languages=["en"],
                tokenizer_path=tokenizer_path,
            )
            manifest_path = root / "manifest.json"
            write_manifest(manifest, manifest_path)
            base_config = ModelConfig(vocab_size=bpe.vocab_size, block_size=256, n_layer=1, n_head=1, n_embd=16, dropout=0.0)
            base_model = TitanLanguageModel(base_config)
            base_optimizer = torch.optim.AdamW(base_model.parameters(), lr=1e-3)
            base_checkpoint = root / "base.pt"
            save_checkpoint(base_checkpoint, base_model, base_optimizer, 1, 1.0, 100, bpe.to_dict(), "base-corpus-sha", sha256_file(tokenizer_path))
            checkpoint = root / "unified.pt"
            args = Namespace(
                data=str(data), manifest=str(manifest_path), output=str(checkpoint), resume=None, tokenizer=None, base_checkpoint=str(base_checkpoint),
                steps=1, gradient_accumulation_steps=2, block_size=256, layers=1, heads=1, embedding=16,
                dropout=0.0, learning_rate=1e-3, weight_decay=0.0, grad_clip=1.0,
                validation_fraction=0.25, max_video_frames=2, max_eval_examples=2,
                eval_every=1, save_every=1, log_every=1, seed=3, device="cpu",
            )
            train(args)
            model, device, meta = load_unified_model(checkpoint, "cpu")
            self.assertEqual(meta["step"], 1)
            best_checkpoint = root / "unified.best.pt"
            self.assertTrue(best_checkpoint.is_file())
            _, _, best_meta = load_unified_model(best_checkpoint, "cpu")
            self.assertEqual(best_meta["checkpoint_kind"], "best-inference")
            self.assertEqual(best_meta["step"], 1)
            self.assertIsNotNone(meta["last_validation_loss"])
            self.assertGreaterEqual(meta["best_validation_loss"], 0.0)
            self.assertIn("image/en", meta["validation_by_group"])
            self.assertEqual(meta["base_checkpoint_sha256"], sha256_file(base_checkpoint))
            self.assertEqual(device.type, "cpu")
            self.assertEqual(model.config.block_size, 256)
            self.assertGreater(model.config.vocab_size, 256)
            self.assertEqual(tokenizer_from_checkpoint(meta).decode(tokenizer_from_checkpoint(meta).encode("TITAN blue")), "TITAN blue")
            report = evaluate_multimodal(str(checkpoint), str(data), str(manifest_path), device_name="cpu", max_new_tokens=2)
            self.assertEqual(report["sample_count"], 4)
            self.assertEqual(len(report["checkpoint_sha256"]), 64)
            self.assertIn("image/en", report["groups"])
            args.resume = str(checkpoint)
            args.steps = 2
            train(args)
            _, _, resumed = load_unified_model(checkpoint, "cpu")
            self.assertEqual(resumed["step"], 2)


if __name__ == "__main__":
    unittest.main()
