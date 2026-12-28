import unittest

import torch

from titan_core.chat import ChatSession
from titan_core.config import ModelConfig
from titan_core.model import TitanLanguageModel


class TitanChatRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.config = ModelConfig(block_size=96, n_layer=1, n_head=1, n_embd=16, dropout=0.0)
        self.model = TitanLanguageModel(self.config)
        self.model.eval()
        self.session = ChatSession(self.model, torch.device("cpu"))

    def test_chat_returns_string_and_records_history(self):
        answer = self.session.reply("سلام", max_new_tokens=3, top_k=4)
        self.assertIsInstance(answer, str)
        self.assertEqual(len(self.session.history), 1)
        self.assertEqual(self.session.history[0][0], "سلام")

    def test_evidence_mode_is_included_in_prompt(self):
        prompt = self.session._format_prompt(
            "Answer only using the supplied evidence.\\nEvidence: Paris is in France.\\nQuestion: Where is Paris?"
        )
        rendered = self.session.tokenizer.decode(prompt)
        self.assertIn("Paris is in France", rendered)
        self.assertIn("Where is Paris?", rendered)

    def test_chat_rejects_oversized_evidence(self):
        with self.assertRaises(ValueError):
            self.session.reply("question", evidence="x" * 8001)

    def test_chat_rejects_empty_message(self):
        with self.assertRaises(ValueError):
            self.session.reply("  ")

    def test_generation_sampling_parameters_are_validated(self):
        prompt = torch.tensor([[1, 2, 3]], dtype=torch.long)
        with self.assertRaises(ValueError):
            self.model.generate(prompt, max_new_tokens=1, top_p=0)
        with self.assertRaises(ValueError):
            self.model.generate(prompt, max_new_tokens=1, repetition_penalty=0.5)

    def test_generation_rejects_out_of_range_token_ids(self):
        with self.assertRaises(ValueError):
            self.model.generate(torch.tensor([[999]], dtype=torch.long), max_new_tokens=1)


if __name__ == "__main__":
    unittest.main()
