import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

import torch

from titan_core.chat_data import ChatTurnDataset
from titan_core.config import ModelConfig
from titan_core.model import TitanLanguageModel
from titan_core.inference import load_model
from titan_core.provenance import create_manifest, write_manifest
from titan_core.train_chat import train_chat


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


    def test_one_step_instruction_training_saves_loadable_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "chats.jsonl"
            rows = []
            for index in range(4):
                rows.append(json.dumps({"messages": [
                    {"role": "user", "content": f"question {index}"},
                    {"role": "assistant", "content": f"answer {index}"},
                ]}))
            data.write_text("\n".join(rows) + "\n", encoding="utf-8")
            manifest = create_manifest(
                data, data, rights_basis="user-owned",
                rights_reference="test owner-created data",
                source_description="Synthetic test conversations", languages=["en"],
            )
            manifest_path = root / "chats.manifest.json"
            write_manifest(manifest, manifest_path)
            checkpoint = root / "titan-chat.pt"
            args = Namespace(
                data=str(data), manifest=str(manifest_path), output=str(checkpoint), base_checkpoint=None,
                steps=1, batch_size=2, block_size=64, layers=1, heads=1,
                embedding=16, dropout=0.0, learning_rate=1e-3, weight_decay=0.0,
                grad_clip=1.0, validation_fraction=0.25, eval_every=1,
                save_every=1, log_every=1, seed=7, device="cpu",
            )
            train_chat(args)
            model, device, loaded = load_model(checkpoint, "cpu")
            self.assertEqual(loaded["step"], 1)
            self.assertEqual(device.type, "cpu")
            self.assertEqual(model.config.block_size, 64)

if __name__ == "__main__":
    unittest.main()
