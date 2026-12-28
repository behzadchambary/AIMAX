import tempfile
import unittest
from pathlib import Path

import torch

from titan_core.config import ModelConfig
from titan_core.data import TokenBlockDataset, prepare_corpus
from titan_core.model import TitanLanguageModel
from titan_core.provenance import create_manifest, validate_manifest, write_manifest
from titan_core.tokenizer import ByteTokenizer
from titan_core.train import estimate_loss, learning_rate_at_step, load_training_checkpoint, save_checkpoint


class TitanFromScratchTests(unittest.TestCase):
    def test_byte_tokenizer_round_trip_persian_and_code(self):
        tokenizer = ByteTokenizer()
        sample = "سلام TITAN 🚀\nprint('hello')"
        self.assertEqual(tokenizer.decode(tokenizer.encode(sample)), sample)
        self.assertEqual(tokenizer.vocab_size, 256)

    def test_model_forward_and_loss(self):
        config = ModelConfig(
            block_size=16, n_layer=2, n_head=2, n_embd=32, dropout=0.0
        )
        model = TitanLanguageModel(config)
        inputs = torch.randint(0, 256, (2, 16))
        targets = torch.randint(0, 256, (2, 16))
        logits, loss = model(inputs, targets)
        self.assertEqual(tuple(logits.shape), (2, 16, 256))
        self.assertIsNotNone(loss)
        self.assertTrue(torch.isfinite(loss))

    def test_model_rejects_context_overflow(self):
        model = TitanLanguageModel(
            ModelConfig(block_size=8, n_layer=1, n_head=1, n_embd=16)
        )
        with self.assertRaises(ValueError):
            model(torch.zeros((1, 9), dtype=torch.long))

    def test_prepare_corpus_and_dataset(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sample.txt"
            output = root / "corpus.bin"
            source.write_text("سلام world " * 100, encoding="utf-8")
            written = prepare_corpus(source, output)
            self.assertEqual(written, output.stat().st_size)
            split = written - 100
            train = TokenBlockDataset(output, block_size=8, start=0, end=split)
            validation = TokenBlockDataset(output, block_size=8, start=split, end=written)
            x, y = train[0]
            self.assertEqual(tuple(x.shape), (8,))
            self.assertEqual(tuple(y.shape), (8,))
            self.assertTrue(torch.equal(x[1:], y[:-1]))
            self.assertEqual(validation.start, split)
            self.assertLess(validation.start, validation.end)

    def test_checkpoint_round_trip_restores_model_and_optimizer(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = ModelConfig(
                block_size=8, n_layer=1, n_head=1, n_embd=16, dropout=0.0
            )
            model = TitanLanguageModel(config)
            optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
            inputs = torch.randint(0, 256, (2, 8))
            _, loss = model(inputs, inputs)
            loss.backward()
            optimizer.step()
            path = Path(temporary) / "checkpoint.pt"
            save_checkpoint(path, model, optimizer, 7, float(loss), 1000)

            restored = TitanLanguageModel(config)
            restored_optimizer = torch.optim.AdamW(restored.parameters(), lr=1e-3)
            step = load_training_checkpoint(
                path, restored, restored_optimizer, torch.device("cpu"), 1000
            )
            self.assertEqual(step, 7)
            for original, recovered in zip(model.parameters(), restored.parameters()):
                self.assertTrue(torch.equal(original, recovered))

    def test_checkpoint_rejects_changed_corpus(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = ModelConfig(
                block_size=8, n_layer=1, n_head=1, n_embd=16, dropout=0.0
            )
            model = TitanLanguageModel(config)
            optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
            path = Path(temporary) / "checkpoint.pt"
            save_checkpoint(path, model, optimizer, 1, 1.0, 1000)
            with self.assertRaises(ValueError):
                load_training_checkpoint(
                    path, model, optimizer, torch.device("cpu"), 1001
                )

    def test_corpus_manifest_validates_checksum_and_rights(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.txt"
            corpus = root / "corpus.bin"
            manifest_path = root / "manifest.json"
            source.write_text("licensed training text " * 20, encoding="utf-8")
            prepare_corpus(source, corpus)
            manifest = create_manifest(
                corpus, source,
                rights_basis="user-owned",
                rights_reference="owner-provided dataset",
                source_description="Owner-created training sample",
                languages=["fa", "en", "fa"],
            )
            write_manifest(manifest, manifest_path)
            checked = validate_manifest(corpus, manifest_path)
            self.assertEqual(checked["languages"], ["en", "fa"])
            corpus.write_bytes(corpus.read_bytes() + b"tamper")
            with self.assertRaises(ValueError):
                validate_manifest(corpus, manifest_path)

    def test_validation_is_deterministic_and_does_not_consume_training_rng(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            corpus = root / "corpus.bin"
            corpus.write_bytes(bytes(range(256)) * 20)
            dataset = TokenBlockDataset(corpus, block_size=8)
            model = TitanLanguageModel(ModelConfig(block_size=8, n_layer=1, n_head=1, n_embd=16, dropout=0.0))
            torch.manual_seed(123)
            before = torch.get_rng_state().clone()
            first = estimate_loss(model, dataset, torch.device("cpu"), batch_size=2, batches=3)
            after = torch.get_rng_state()
            second = estimate_loss(model, dataset, torch.device("cpu"), batch_size=2, batches=3)
            self.assertEqual(first, second)
            self.assertTrue(torch.equal(before, after))
    def test_learning_rate_warmup_and_cosine_decay(self):
        self.assertAlmostEqual(learning_rate_at_step(5, 100, 1e-3, 1e-4, 10), 5e-4)
        self.assertAlmostEqual(learning_rate_at_step(100, 100, 1e-3, 1e-4, 10), 1e-4)
        self.assertGreater(learning_rate_at_step(20, 100, 1e-3, 1e-4, 10), 1e-4)
        with self.assertRaises(ValueError):
            learning_rate_at_step(1, 100, 1e-3, 2e-3, 10)

    def test_other_reviewed_requires_completed_human_review_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.txt"
            corpus = root / "corpus.bin"
            source.write_text("sample " * 20, encoding="utf-8")
            prepare_corpus(source, corpus)
            with self.assertRaises(ValueError):
                create_manifest(
                    corpus, source, rights_basis="other-reviewed",
                    rights_reference="review record", source_description="Reviewed source",
                    languages=["en"],
                )
            review = {"status": "approved", "reviewer": "reviewer-1",
                      "reviewed_at": "2026-12-28T12:00:00Z", "scope": "dataset license and privacy review"}
            manifest = create_manifest(
                corpus, source, rights_basis="other-reviewed",
                rights_reference="review record", source_description="Reviewed source",
                languages=["en"], rights_review=review,
            )
            manifest_path = root / "manifest.json"
            write_manifest(manifest, manifest_path)
            self.assertEqual(validate_manifest(corpus, manifest_path)["rights"]["review"]["status"], "approved")
            manifest["rights"]["review"]["status"] = "pending"
            write_manifest(manifest, manifest_path)
            with self.assertRaises(ValueError):
                validate_manifest(corpus, manifest_path)
    def test_manifest_rejects_missing_rights_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.txt"
            corpus = root / "corpus.bin"
            source.write_text("sample " * 20, encoding="utf-8")
            prepare_corpus(source, corpus)
            with self.assertRaises(ValueError):
                create_manifest(
                    corpus, source,
                    rights_basis="user-owned",
                    rights_reference=" ",
                    source_description="Sample",
                    languages=["en"],
                )


if __name__ == "__main__":
    unittest.main()
