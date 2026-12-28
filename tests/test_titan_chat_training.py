import json
import tempfile
import unittest
from pathlib import Path

import torch

from titan_core.chat_data import ChatTurnDataset
from titan_core.config import ModelConfig
from titan_core.model import TitanLanguageModel


class TitanChatTrainingTests(unittest.TestCase):
    def test_only_assistant_response_tokens_contribute_to_loss(self):
        dataset = ChatTurnDataset([{"messages": [
            {"role": "system", "content": "be concise"},
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi there"},
        ]}], block_size=64)
        inputs, targets = dataset[0]
        self.assertEqual(inputs.shape, (64,))
        self.assertEqual(targets.shape, (64,))
        self.assertTrue(torch.any(targets != -100))
        self.assertTrue(torch.any(targets == -100))
        model = TitanLanguageModel(ModelConfig(block_size=64, n_layer=1, n_head=1, n_embd=16, dropout=0.0))
        _, loss = model(inputs.unsqueeze(0), targets.unsqueeze(0))
        self.assertTrue(torch.isfinite(loss))

    def test_jsonl_loader(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chat.jsonl"
            path.write_text(json.dumps({"messages": [
                {"role": "user", "content": "سلام"},
                {"role": "assistant", "content": "درود"},
            ]}, ensure_ascii=False) + "\n", encoding="utf-8")
            dataset = ChatTurnDataset.from_jsonl(path, 64)
            self.assertEqual(len(dataset), 1)

    def test_rejects_malformed_conversation(self):
        with self.assertRaises(ValueError):
            ChatTurnDataset([{"messages": [{"role": "user", "content": "hello"}]}], 64)


if __name__ == "__main__":
    unittest.main()
