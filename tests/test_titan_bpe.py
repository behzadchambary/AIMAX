import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from titan_core.bpe_tokenizer import BPETokenizer, tokenizer_from_checkpoint
from titan_core.inference import load_model
from titan_core.prepare_bpe_corpus import prepare
from titan_core.provenance import create_manifest, sha256_file, write_manifest
from titan_core.train import train
from titan_core.train_chat import train_chat


class TitanBPETests(unittest.TestCase):
    def test_learned_bpe_round_trip_for_persian_and_english(self):
        sample = "سلام TITAN hello world. " * 20
        tokenizer = BPETokenizer.train([sample], vocab_size=320, min_frequency=2)
        self.assertGreater(tokenizer.vocab_size, 256)
        encoded = tokenizer.encode(sample)
        self.assertEqual(tokenizer.decode(encoded), sample)
        self.assertLess(len(encoded), len(sample.encode("utf-8")))
        restored = BPETokenizer.from_dict(tokenizer.to_dict())
        self.assertEqual(restored.decode(restored.encode(sample)), sample)

    def test_prepare_train_and_reload_learned_token_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "corpus"
            source.mkdir()
            (source / "bilingual.txt").write_text(("سلام به TITAN. Hello from TITAN.\n" * 500), encoding="utf-8")
            corpus = root / "tokens.u16"
            tokenizer_path = root / "tokenizer.json"
            manifest_path = root / "tokens.manifest.json"
            prepare(Namespace(
                source=str(source), output=str(corpus), tokenizer_output=str(tokenizer_path),
                manifest_output=str(manifest_path), vocab_size=260, min_frequency=2,
                rights_basis="user-owned", rights_reference="owner-created synthetic corpus",
                source_description="Synthetic bilingual tokenizer test", languages="fa,en",
            ))
            checkpoint = root / "base.pt"
            args = Namespace(
                corpus=str(corpus), manifest=str(manifest_path), tokenizer=str(tokenizer_path),
                output=str(checkpoint), resume=None, steps=1, batch_size=2, gradient_accumulation_steps=2, block_size=16,
                layers=1, heads=1, embedding=16, dropout=0.0, learning_rate=1e-3,
                min_lr=1e-4, warmup_steps=0, weight_decay=0.0, grad_clip=1.0,
                validation_fraction=0.1, eval_every=1, eval_batches=1, log_every=1,
                save_every=1, seed=7, device="cpu",
            )
            train(args)
            model, _, metadata = load_model(checkpoint, "cpu")
            tokenizer = tokenizer_from_checkpoint(metadata)
            self.assertGreater(model.config.vocab_size, 256)
            self.assertEqual(metadata["corpus_sha256"], sha256_file(corpus))
            best_base_checkpoint = root / "base.best.pt"
            self.assertTrue(best_base_checkpoint.is_file())
            _, _, best_base_meta = load_model(best_base_checkpoint, "cpu")
            self.assertEqual(best_base_meta["best_validation_loss"], best_base_meta["validation_loss"])
            args.resume = str(checkpoint)
            args.steps = 2
            train(args)
            _, _, resumed_meta = load_model(checkpoint, "cpu")
            self.assertEqual(resumed_meta["step"], 2)
            self.assertIsNotNone(resumed_meta["best_validation_loss"])
            self.assertEqual(tokenizer.decode(tokenizer.encode("سلام hello")), "سلام hello")

            chat_data = root / "chats.jsonl"
            chat_rows = [
                {"messages":[
                    {"role":"user","content":f"سلام {i}"},
                    {"role":"assistant","content":f"درود {i}"},
                ]}
                for i in range(4)
            ]
            chat_data.write_text(chr(10).join(__import__("json").dumps(row, ensure_ascii=False) for row in chat_rows) + chr(10), encoding="utf-8")
            chat_manifest = create_manifest(
                chat_data, chat_data, rights_basis="user-owned",
                rights_reference="synthetic owner-authored chat examples",
                source_description="BPE fine tuning smoke test", languages=["fa"],
            )
            chat_manifest_path = root / "chats.manifest.json"
            write_manifest(chat_manifest, chat_manifest_path)
            chat_checkpoint = root / "chat.pt"
            train_chat(Namespace(
                data=str(chat_data), manifest=str(chat_manifest_path),
                output=str(chat_checkpoint), base_checkpoint=str(checkpoint),
                steps=1, batch_size=2, block_size=16, layers=1, heads=1,
                embedding=16, dropout=0.0, learning_rate=1e-3, weight_decay=0.0,
                grad_clip=1.0, validation_fraction=0.25, eval_every=1,
                save_every=1, log_every=1, seed=9, device="cpu",
            ))
            chat_model, _, chat_meta = load_model(chat_checkpoint, "cpu")
            chat_tokenizer = tokenizer_from_checkpoint(chat_meta)
            self.assertEqual(chat_model.config.vocab_size, model.config.vocab_size)
            self.assertEqual(chat_meta["tokenizer_sha256"], sha256_file(tokenizer_path))
            self.assertEqual(chat_tokenizer.decode(chat_tokenizer.encode("درود")), "درود")


if __name__ == "__main__":
    unittest.main()
