"""Instruction/chat dataset with loss applied only to assistant responses."""
from __future__ import annotations

import json
from pathlib import Path

import torch
from torch.utils.data import Dataset

from .tokenizer import ByteTokenizer


class ChatTurnDataset(Dataset):
    """One next-token training sample per assistant turn in JSONL conversations.

    Each line must contain {"messages": [{"role": ..., "content": ...}]}.
    Only assistant response bytes contribute to the loss; system/user bytes are
    context, not training targets.
    """

    def __init__(self, conversations: list[dict], block_size: int, tokenizer=None) -> None:
        if block_size < 8:
            raise ValueError("block_size must be at least 8.")
        self.block_size = int(block_size)
        tokenizer = tokenizer or ByteTokenizer()
        self.samples: list[tuple[torch.Tensor, torch.Tensor]] = []
        for conversation_index, conversation in enumerate(conversations):
            messages = conversation.get("messages") if isinstance(conversation, dict) else None
            if not isinstance(messages, list) or not messages:
                raise ValueError(f"Conversation {conversation_index + 1} has no messages list.")
            context: list[int] = []
            assistant_count = 0
            for message in messages:
                if not isinstance(message, dict):
                    raise ValueError("Each message must be an object.")
                role, content = message.get("role"), message.get("content")
                if role not in {"system", "user", "assistant"} or not isinstance(content, str):
                    raise ValueError("Messages require role system/user/assistant and string content.")
                header = tokenizer.encode(("" if not context else "\n") + role.capitalize() + ":")
                body = tokenizer.encode(content)
                ending = tokenizer.encode("\\n")
                if role == "assistant" and body:
                    assistant_count += 1
                    prefix = context + header
                    target = body + ending
                    # Always reserve one context token so the first answer byte
                    # has a preceding position from which it can be predicted.
                    target = target[: self.block_size - 1]
                    prefix = prefix[-(self.block_size - len(target)):]
                    if not prefix:
                        prefix = header[-1:]
                        target = target[: self.block_size - 1]
                    combined = prefix + target
                    inputs = combined[:-1]
                    labels = [-100] * (len(prefix) - 1) + target
                    inputs = inputs[: self.block_size]
                    labels = labels[: self.block_size]
                    pad = self.block_size - len(inputs)
                    inputs += [0] * pad
                    labels += [-100] * pad
                    self.samples.append((torch.tensor(inputs, dtype=torch.long), torch.tensor(labels, dtype=torch.long)))
                context.extend(header)
                context.extend(body)
                context.extend(ending)
            if assistant_count == 0:
                raise ValueError(f"Conversation {conversation_index + 1} has no non-empty assistant response.")
        if not self.samples:
            raise ValueError("No assistant response samples were found.")

    @classmethod
    def from_jsonl(cls, path: str | Path, block_size: int, tokenizer=None) -> "ChatTurnDataset":
        conversations = []
        with Path(path).open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON on line {line_number}.") from exc
                conversations.append(item)
        if not conversations:
            raise ValueError("Chat dataset is empty.")
        return cls(conversations, block_size, tokenizer=tokenizer)

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.samples[index]
