import tempfile
import unittest
from pathlib import Path

import torch

from titan_core.agentic_workspace import (
    ActionKind, ActionProposal, ApprovalRequired, WorkspaceExecutor,
    resolve_workspace_path,
)
from titan_core.multimodal import ModalityConfig, TitanMultimodalEncoder


class TitanStageTwoTests(unittest.TestCase):
    def setUp(self):
        self.config = ModalityConfig(hidden_size=32, patch_size=8, audio_features=16,
                                     max_video_frames=4, dropout=0.0)

    def test_image_tokens(self):
        model = TitanMultimodalEncoder(self.config)
        output = model(images=torch.randn(2, 3, 32, 32))
        self.assertEqual(tuple(output.shape), (2, 16, 32))

    def test_audio_tokens(self):
        model = TitanMultimodalEncoder(self.config)
        output = model(audio_features=torch.randn(2, 16, 40))
        self.assertEqual(tuple(output.shape), (2, 40, 32))

    def test_video_tokens_include_frame_sequence(self):
        model = TitanMultimodalEncoder(self.config)
        output = model(video_frames=torch.randn(2, 3, 3, 16, 16))
        self.assertEqual(tuple(output.shape), (2, 12, 32))

    def test_fuses_multiple_modalities(self):
        model = TitanMultimodalEncoder(self.config)
        output = model(text=torch.randn(2, 5, 24),
                       images=torch.randn(2, 3, 16, 16),
                       audio_features=torch.randn(2, 16, 7))
        self.assertEqual(tuple(output.shape), (2, 13, 32))

    def test_requires_at_least_one_modality(self):
        with self.assertRaises(ValueError):
            TitanMultimodalEncoder(self.config)()


class TitanStageThreeTests(unittest.TestCase):
    def test_deploy_requires_owner_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            called = []
            executor = WorkspaceExecutor(
                Path(temporary) / "audit.jsonl",
                {ActionKind.RENDER_DEPLOY: lambda proposal: called.append(proposal.target)},
            )
            record = executor.propose(ActionProposal(
                ActionKind.RENDER_DEPLOY, "aimax-production", reason="publish tested release"
            ))
            with self.assertRaises(ApprovalRequired):
                executor.execute(record.action_id)
            with self.assertRaises(ApprovalRequired):
                executor.approve(record.action_id, "operator", owner=False)
            executor.approve(record.action_id, "owner", owner=True)
            result = executor.execute(record.action_id)
            self.assertEqual(result.status, "succeeded")
            self.assertEqual(called, ["aimax-production"])

    def test_read_only_inspection_can_run_without_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            executor = WorkspaceExecutor(
                Path(temporary) / "audit.jsonl",
                {ActionKind.RENDER_INSPECT: lambda proposal: {"healthy": True}},
            )
            record = executor.propose(ActionProposal(
                ActionKind.RENDER_INSPECT, "aimax-staging"
            ))
            self.assertEqual(executor.execute(record.action_id).result, {"healthy": True})

    def test_unregistered_handler_never_executes(self):
        with tempfile.TemporaryDirectory() as temporary:
            executor = WorkspaceExecutor(Path(temporary) / "audit.jsonl")
            record = executor.propose(ActionProposal(
                ActionKind.REPO_READ, "repo/path"
            ))
            with self.assertRaises(RuntimeError):
                executor.execute(record.action_id)

    def test_workspace_path_blocks_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            self.assertEqual(resolve_workspace_path(root, "src/main.py"), root / "src/main.py")
            with self.assertRaises(PermissionError):
                resolve_workspace_path(root, "../outside.txt")


if __name__ == "__main__":
    unittest.main()
