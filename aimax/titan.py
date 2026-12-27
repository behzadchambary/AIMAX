"""AIMAX TITAN: one central reasoning/conversation engine.

All user-facing assistants call this same engine. Chat, tool-specialist and
admin modes are server-selected instruction profiles, not separate models.
Tool execution and privileged admin actions remain outside this module.
"""
from __future__ import annotations

from typing import Iterable, Mapping
from .providers import chat_completion, ProviderNotConfigured, ProviderError

MODES = frozenset({"chat", "tool", "admin"})

def titan_completion(messages: Iterable[Mapping[str, object]], *, mode: str = "chat",
                     temperature: float = 0.7):
    """Run one bounded text conversation through the configured TITAN brain."""
    if mode not in MODES:
        raise ValueError("Unsupported TITAN assistant mode")
    safe_messages = []
    for item in messages:
        if not isinstance(item, Mapping):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in {"system", "user", "assistant"} or not isinstance(content, str):
            continue
        safe_messages.append({"role": role, "content": content[:12000]})
    if not safe_messages or not any(item["role"] == "user" for item in safe_messages):
        raise ValueError("TITAN requires at least one user message")
    # The mode is intentionally not an authority grant. Admin permissions are
    # enforced by the calling route before this function is reached.
    return chat_completion(safe_messages, temperature=temperature)

def titan_status(config):
    """Expose safe capability/configuration status; never expose credentials."""
    return {
        "engine": "AIMAX TITAN",
        "architecture": "single_shared_reasoning_engine",
        "provider_configured": bool(config.get("AI_PROVIDER_CONFIGURED")),
        "modes": ["chat", "tool_specialist", "admin_assistant"],
        "capabilities": {
            "text_reasoning": True,
            "tool_guidance": True,
            "admin_proposals": True,
            "image_understanding": False,
            "audio_input": False,
            "audio_output": False,
            "live_voice": False,
            "video_understanding": False,
            "file_understanding": False,
            "image_generation": False,
            "music_generation": False,
            "file_creation": False
        },
        "note": "Multimodal and media capabilities remain disabled until their real model adapters are integrated and tested."
    }
