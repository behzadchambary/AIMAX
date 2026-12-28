"""Stage 3: approval-gated agent workspace primitives.

The planner can propose typed actions, but it cannot execute arbitrary shell
commands. Integrations must be explicitly registered by the host application.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Mapping


class ActionKind(str, Enum):
    REPO_READ = "github.read"
    REPO_WRITE = "github.write"
    BROWSER_NAVIGATE = "browser.navigate"
    BROWSER_INTERACT = "browser.interact"
    RENDER_INSPECT = "render.inspect"
    RENDER_DEPLOY = "render.deploy"
    LOCAL_TEST = "workspace.test"
    FILE_WRITE = "workspace.file_write"
    DESTRUCTIVE = "workspace.destructive"


class ApprovalLevel(str, Enum):
    NONE = "none"
    USER = "user"
    OWNER = "owner"


_APPROVALS = {
    ActionKind.REPO_READ: ApprovalLevel.NONE,
    ActionKind.RENDER_INSPECT: ApprovalLevel.NONE,
    ActionKind.BROWSER_NAVIGATE: ApprovalLevel.USER,
    ActionKind.BROWSER_INTERACT: ApprovalLevel.USER,
    ActionKind.LOCAL_TEST: ApprovalLevel.USER,
    ActionKind.REPO_WRITE: ApprovalLevel.USER,
    ActionKind.FILE_WRITE: ApprovalLevel.USER,
    ActionKind.RENDER_DEPLOY: ApprovalLevel.OWNER,
    ActionKind.DESTRUCTIVE: ApprovalLevel.OWNER,
}


@dataclass(frozen=True)
class ActionProposal:
    kind: ActionKind
    target: str
    payload: Mapping[str, Any] = field(default_factory=dict)
    reason: str = ""

    def __post_init__(self) -> None:
        if not self.target.strip():
            raise ValueError("action target cannot be empty")
        if len(self.target) > 2048:
            raise ValueError("action target is too long")
        if len(self.reason) > 2000:
            raise ValueError("action reason is too long")
        # Payload must be JSON-safe before it can enter the audit trail.
        json.dumps(dict(self.payload), ensure_ascii=False)

    @property
    def approval_level(self) -> ApprovalLevel:
        return _APPROVALS[self.kind]

    @property
    def fingerprint(self) -> str:
        body = {
            "kind": self.kind.value,
            "target": self.target,
            "payload": dict(self.payload),
            "reason": self.reason,
        }
        raw = json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


@dataclass
class ActionRecord:
    action_id: str
    proposal: ActionProposal
    status: str
    created_at: float
    approved_by: str | None = None
    result: Any = None
    error: str | None = None


class ApprovalRequired(PermissionError):
    pass


class WorkspaceExecutor:
    """Executes only registered action handlers and enforces approval gates."""

    def __init__(
        self,
        audit_path: str | Path,
        handlers: Mapping[ActionKind, Callable[[ActionProposal], Any]] | None = None,
    ) -> None:
        self.audit_path = Path(audit_path)
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.handlers = dict(handlers or {})
        self.records: dict[str, ActionRecord] = {}

    def register(
        self, kind: ActionKind, handler: Callable[[ActionProposal], Any]
    ) -> None:
        if kind in self.handlers:
            raise ValueError(f"handler already registered for {kind.value}")
        self.handlers[kind] = handler

    def propose(self, proposal: ActionProposal) -> ActionRecord:
        record = ActionRecord(
            action_id=str(uuid.uuid4()),
            proposal=proposal,
            status="awaiting_approval" if proposal.approval_level != ApprovalLevel.NONE else "proposed",
            created_at=time.time(),
        )
        self.records[record.action_id] = record
        self._audit("proposed", record)
        return record

    def approve(self, action_id: str, approver: str, *, owner: bool = False) -> ActionRecord:
        record = self._get(action_id)
        if record.status != "awaiting_approval":
            raise ValueError("action is not awaiting approval")
        if not approver.strip():
            raise ValueError("approver identity is required")
        if record.proposal.approval_level == ApprovalLevel.OWNER and not owner:
            raise ApprovalRequired("this action requires owner approval")
        record.approved_by = approver
        record.status = "approved"
        self._audit("approved", record)
        return record

    def execute(self, action_id: str) -> ActionRecord:
        record = self._get(action_id)
        if record.status == "awaiting_approval":
            raise ApprovalRequired("explicit approval is required before execution")
        if record.status not in {"proposed", "approved"}:
            raise ValueError(f"action cannot execute from status {record.status}")
        handler = self.handlers.get(record.proposal.kind)
        if handler is None:
            raise RuntimeError(f"no integration handler registered for {record.proposal.kind.value}")
        if record.proposal.approval_level != ApprovalLevel.NONE and record.status != "approved":
            raise ApprovalRequired("action must be approved before execution")
        record.status = "running"
        self._audit("started", record)
        try:
            record.result = handler(record.proposal)
            record.status = "succeeded"
            self._audit("succeeded", record)
        except Exception as exc:
            record.status = "failed"
            record.error = f"{type(exc).__name__}: {exc}"
            self._audit("failed", record)
            raise
        return record

    def _get(self, action_id: str) -> ActionRecord:
        try:
            return self.records[action_id]
        except KeyError as exc:
            raise KeyError("unknown action id") from exc

    def _audit(self, event: str, record: ActionRecord) -> None:
        item = {
            "event": event,
            "action_id": record.action_id,
            "kind": record.proposal.kind.value,
            "target": record.proposal.target,
            "fingerprint": record.proposal.fingerprint,
            "status": record.status,
            "created_at": record.created_at,
            "approved_by": record.approved_by,
            "timestamp": time.time(),
        }
        # Append-only, restrictive local permissions; payloads/secrets are omitted.
        fd = os.open(self.audit_path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(item, ensure_ascii=False) + "\n")


def resolve_workspace_path(root: str | Path, relative_path: str) -> Path:
    """Resolve a workspace-relative path and reject traversal/symlink escapes."""
    base = Path(root).resolve()
    candidate = (base / relative_path).resolve()
    if candidate != base and base not in candidate.parents:
        raise PermissionError("path escapes the authorized workspace")
    return candidate
