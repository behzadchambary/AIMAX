"""Interactive local chat runtime for a trained TITAN checkpoint.

This module never calls hosted inference APIs. It requires a locally trained
checkpoint; a randomly initialized checkpoint is only a software smoke test.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import torch

from .bpe_tokenizer import tokenizer_from_checkpoint
from .inference import load_model
from .tokenizer import ByteTokenizer


@dataclass
class ChatSession:
    model: torch.nn.Module
    device: torch.device
    tokenizer: ByteTokenizer = field(default_factory=ByteTokenizer)
    system_prompt: str = (
        "You are TITAN, a helpful AI assistant. Answer clearly and honestly. "
        "If you do not know something, say so. Reply in the user's language."
    )
    max_history_turns: int = 8
    history: list[tuple[str, str]] = field(default_factory=list)

    def _format_prompt(self, user_text: str) -> list[int]:
        pieces = [f"System: {self.system_prompt}\n"]
        for question, answer in self.history[-self.max_history_turns:]:
            pieces.append(f"User: {question}\nAssistant: {answer}\n")
        pieces.append(f"User: {user_text}\nAssistant:")
        tokens = self.tokenizer.encode("".join(pieces))
        # Preserve the newest user message when the token context is full.
        return tokens[-self.model.config.block_size:]

    @torch.inference_mode()
    def reply(
        self,
        user_text: str,
        *,
        max_new_tokens: int = 160,
        temperature: float = 0.75,
        top_k: int = 40,
        top_p: float = 0.92,
        repetition_penalty: float = 1.12,
        evidence: str | None = None,
    ) -> str:
        if not isinstance(user_text, str) or not user_text.strip():
            raise ValueError("A non-empty user message is required.")
        if max_new_tokens < 1:
            raise ValueError("max_new_tokens must be positive for chat.")
        if evidence is not None and (not isinstance(evidence, str) or len(evidence) > 8000):
            raise ValueError("Evidence must be a string no longer than 8000 characters.")
        effective_text = user_text.strip()
        if evidence and evidence.strip():
            effective_text = (
                "Answer only using the supplied evidence. If it is insufficient, say so.\\n"
                f"Evidence: {evidence.strip()}\\nQuestion: {effective_text}"
            )
        prompt_ids = self._format_prompt(effective_text)
        input_ids = torch.tensor([prompt_ids], dtype=torch.long, device=self.device)
        output = self.model.generate(
            input_ids,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_k=top_k,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
        )
        answer = self.tokenizer.decode(output[0, len(prompt_ids):].tolist()).strip()
        for marker in ("\nUser:", "\nSystem:"):
            if marker in answer:
                answer = answer.split(marker, 1)[0].strip()
        self.history.append((user_text.strip(), answer))
        if len(self.history) > self.max_history_turns:
            self.history = self.history[-self.max_history_turns:]
        return answer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, help="Path to a trained local TITAN checkpoint")
    parser.add_argument("--device", default=None)
    parser.add_argument("--tokens", type=int, default=160)
    args = parser.parse_args()
    model, device, checkpoint = load_model(Path(args.checkpoint), args.device)
    session = ChatSession(model=model, device=device, tokenizer=tokenizer_from_checkpoint(checkpoint))
    print(f"TITAN local chat | step={checkpoint['step']} | device={device}")
    print("Type /exit to quit. This runtime uses only the local checkpoint.")
    while True:
        try:
            user_text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nTITAN: session closed.")
            break
        if user_text.lower() in {"/exit", "/quit"}:
            break
        if not user_text:
            continue
        try:
            print("\nTITAN: " + session.reply(user_text, max_new_tokens=args.tokens))
        except (ValueError, RuntimeError) as exc:
            print(f"\n[TITAN runtime error: {exc}]")


if __name__ == "__main__":
    main()
