import unittest

import torch

from titan_core.config import ModelConfig
from titan_core.multimodal import ModalityConfig
from titan_core.unified import TitanUnifiedModel


class TitanUnifiedModelTests(unittest.TestCase):
    def setUp(self):
        self.config = ModelConfig(
            vocab_size=256, block_size=64, n_layer=2, n_head=2, n_embd=32, dropout=0.0
        )
        self.modal = ModalityConfig(
            hidden_size=32, patch_size=8, audio_features=16,
            max_video_frames=3, dropout=0.0
        )

    def test_text_only_forward_and_loss(self):
        model = TitanUnifiedModel(self.config, self.modal)
        tokens = torch.randint(0, 256, (2, 8))
        logits, loss = model(tokens, tokens)
        self.assertEqual(tuple(logits.shape), (2, 8, 256))
        self.assertTrue(torch.isfinite(loss))

    def test_image_conditioned_text_forward(self):
        model = TitanUnifiedModel(self.config, self.modal)
        tokens = torch.randint(0, 256, (2, 5))
        images = torch.randn(2, 3, 16, 16)
        logits, loss = model(tokens, tokens, {"images": images})
        self.assertEqual(tuple(logits.shape), (2, 5, 256))
        self.assertTrue(torch.isfinite(loss))

    def test_audio_video_conditioned_text_forward(self):
        model = TitanUnifiedModel(self.config, self.modal)
        tokens = torch.randint(0, 256, (1, 4))
        audio = torch.randn(1, 16, 9)
        video = torch.randn(1, 2, 3, 16, 16)
        logits, _ = model(tokens, modalities={
            "audio_features": audio, "video_frames": video
        })
        self.assertEqual(tuple(logits.shape), (1, 4, 256))

    def test_multimodal_prefix_backpropagates(self):
        model = TitanUnifiedModel(self.config, self.modal)
        tokens = torch.randint(0, 256, (1, 4))
        images = torch.randn(1, 3, 16, 16)
        _, loss = model(tokens, tokens, {"images": images})
        loss.backward()
        self.assertIsNotNone(model.modality_encoder.vision.patch.weight.grad)
        self.assertGreater(model.modality_encoder.vision.patch.weight.grad.abs().sum().item(), 0)

    def test_combined_context_limit_is_enforced(self):
        config = ModelConfig(block_size=8, n_layer=1, n_head=1, n_embd=16)
        modal = ModalityConfig(hidden_size=16, patch_size=2, audio_features=8)
        model = TitanUnifiedModel(config, modal)
        tokens = torch.randint(0, 256, (1, 5))
        images = torch.randn(1, 3, 4, 4)  # four visual prefix tokens
        with self.assertRaises(ValueError):
            model(tokens, modalities={"images": images})

    def test_generation_preserves_prompt_and_length(self):
        model = TitanUnifiedModel(self.config, self.modal)
        prompt = torch.randint(0, 256, (1, 3))
        output = model.generate(prompt, max_new_tokens=2, top_k=5)
        self.assertEqual(tuple(output.shape), (1, 5))
        self.assertTrue(torch.equal(output[:, :3], prompt))


if __name__ == "__main__":
    unittest.main()
