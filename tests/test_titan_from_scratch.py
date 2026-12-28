import tempfile
import unittest
from pathlib import Path

import torch

from titan_core.config import ModelConfig
from titan_core.data import TokenBlockDataset, prepare_corpus
from titan_core.model import TitanLanguageModel
from titan_core.tokenizer import ByteTokenizer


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
            source.write_text("سلام world " * 20, encoding="utf-8")
            written = prepare_corpus(source, output)
            self.assertEqual(written, output.stat().st_size)
            dataset = TokenBlockDataset(output, block_size=8)
            x, y = dataset[0]
            self.assertEqual(tuple(x.shape), (8,))
            self.assertEqual(tuple(y.shape), (8,))
            self.assertTrue(torch.equal(x[1:], y[:-1]))


if __name__ == "__main__":
    unittest.main()
