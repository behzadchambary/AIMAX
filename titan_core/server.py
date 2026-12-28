"""Authenticated local HTTP serving endpoint for TITAN's trained chat model.

The server binds to loopback by default. Non-loopback binding requires an
explicit bearer token so an accidentally exposed model is not unauthenticated.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import threading
import uuid
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import torch

from .bpe_tokenizer import tokenizer_from_checkpoint
from .chat import ChatSession
from .inference import load_model

MAX_BODY_BYTES = 16_384
MAX_SESSIONS = 256
MAX_CONCURRENT_GENERATIONS = 1


def create_server(
    model: torch.nn.Module,
    device: torch.device,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    bearer_token: str | None = None,
    checkpoint_step: int = 0,
    tokenizer: Any | None = None,
) -> ThreadingHTTPServer:
    if host not in {"127.0.0.1", "::1", "localhost"} and not bearer_token:
        raise ValueError("A bearer token is required when binding outside loopback.")
    sessions: OrderedDict[str, ChatSession] = OrderedDict()
    sessions_lock = threading.Lock()
    model_lock = threading.Lock()
    generation_slots = threading.BoundedSemaphore(MAX_CONCURRENT_GENERATIONS)

    class Handler(BaseHTTPRequestHandler):
        server_version = "TITANLocal/1.0"

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self) -> bool:
            if not bearer_token:
                return True
            supplied = self.headers.get("Authorization", "")
            expected = f"Bearer {bearer_token}"
            return secrets.compare_digest(supplied, expected)

        def do_GET(self) -> None:
            if self.path != "/health":
                self._json(404, {"error": "not_found"})
                return
            self._json(200, {
                "status": "ready", "engine": "TITAN", "checkpoint_step": checkpoint_step,
                "ready_for_inference": True,
                "quality_validated": False,
                "readiness_scope": "process_and_checkpoint_loaded_only",
            })

        def do_POST(self) -> None:
            if self.path != "/v1/chat":
                self._json(404, {"error": "not_found"})
                return
            if not self._authorized():
                self._json(401, {"error": "unauthorized"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._json(400, {"error": "invalid_content_length"})
                return
            if length < 1 or length > MAX_BODY_BYTES:
                self._json(413 if length > MAX_BODY_BYTES else 400, {"error": "invalid_body_size"})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json(400, {"error": "invalid_json"})
                return
            if not isinstance(payload, dict) or not isinstance(payload.get("message"), str):
                self._json(400, {"error": "message_must_be_a_string"})
                return
            message = payload["message"].strip()
            if not message:
                self._json(400, {"error": "message_must_not_be_empty"})
                return
            evidence = payload.get("evidence")
            if evidence is not None and (not isinstance(evidence, str) or len(evidence) > 8000):
                self._json(400, {"error": "evidence_must_be_a_string_under_8000_characters"})
                return
            conversation_id = payload.get("conversation_id") or str(uuid.uuid4())
            if not isinstance(conversation_id, str) or len(conversation_id) > 128:
                self._json(400, {"error": "invalid_conversation_id"})
                return
            with sessions_lock:
                session = sessions.get(conversation_id)
                if session is None:
                    session = ChatSession(model=model, device=device, **({"tokenizer": tokenizer} if tokenizer is not None else {}))
                    sessions[conversation_id] = session
                sessions.move_to_end(conversation_id)
                while len(sessions) > MAX_SESSIONS:
                    sessions.popitem(last=False)
            if not generation_slots.acquire(blocking=False):
                self._json(503, {"error": "model_busy", "retry_after_seconds": 2})
                return
            try:
                with model_lock:
                    answer = session.reply(message, evidence=evidence)
            except (ValueError, RuntimeError) as exc:
                self._json(400, {"error": "generation_failed", "detail": str(exc)[:300]})
                return
            finally:
                generation_slots.release()
            self._json(200, {"engine": "TITAN", "conversation_id": conversation_id, "answer": answer})

        def log_message(self, format: str, *args: Any) -> None:
            # Avoid logging user prompts or authorization headers.
            return

    return ThreadingHTTPServer((host, port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--device", default=None)
    args = parser.parse_args()
    model, device, checkpoint = load_model(args.checkpoint, args.device)
    token = os.environ.get("TITAN_API_TOKEN")
    server = create_server(
        model, device, host=args.host, port=args.port,
        bearer_token=token, checkpoint_step=int(checkpoint["step"]),
        tokenizer=tokenizer_from_checkpoint(checkpoint),
    )
    print(f"TITAN API listening on http://{args.host}:{args.port}")
    print("POST /v1/chat | GET /health | local checkpoint only")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
