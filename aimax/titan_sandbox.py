"""Disposable, network-denied Render Sandbox runner for user-approved code checks."""
import asyncio
import os
import tempfile
from pathlib import Path, PurePosixPath

from render import RenderAsync
from render.sandbox import SandboxExecExit, SandboxExecOutput


async def run_code_in_sandbox(files, command, timeout_seconds=120, output_limit=262144):
    if not os.getenv("RENDER_API_KEY") or not os.getenv("RENDER_WORKSPACE_ID"):
        raise RuntimeError("Render Sandbox is not configured: set RENDER_API_KEY and RENDER_WORKSPACE_ID.")
    if not 1 <= len(files) <= 40:
        raise ValueError("Provide between 1 and 40 source files.")
    total = sum(len(item["content"].encode("utf-8")) for item in files)
    if total > 2 * 1024 * 1024:
        raise ValueError("Source upload exceeds the 2 MiB limit.")
    sandbox = None
    stdout, stderr = [], []
    used = {"stdout": 0, "stderr": 0}
    exit_code = None
    cleanup_error = None
    sandboxes = RenderAsync().sandboxes
    try:
        sandbox = await sandboxes.create(timeout_seconds=min(max(int(timeout_seconds), 30), 300),
                                          network_policy="deny-all")
        await sandboxes.wait_until_running(sandbox.id, timeout_seconds=90)
        with tempfile.TemporaryDirectory(prefix="aimax-titan-sandbox-") as temp:
            root = Path(temp)
            for item in files:
                rel = PurePosixPath(item["path"])
                if rel.is_absolute() or not rel.parts or any(p in ("", ".", "..") for p in rel.parts):
                    raise ValueError("Unsafe source path.")
                if any(p.startswith(".") for p in rel.parts):
                    raise ValueError("Hidden files are not accepted by this endpoint.")
                dest = root.joinpath(*rel.parts)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(item["content"], encoding="utf-8")
            await sandboxes.copy_to(sandbox.id, str(root), "/workspace")
        guest_command = "cd /workspace && timeout -k 2 " + str(min(max(int(timeout_seconds), 30), 300)) + " " + command
        async def collect():
            nonlocal exit_code
            async for event in sandboxes.exec(sandbox.id, guest_command):
                if isinstance(event, SandboxExecOutput):
                    target = stdout if event.stream == "stdout" else stderr
                    key = event.stream if event.stream in used else "stdout"
                    remaining = output_limit - used[key]
                    if remaining > 0:
                        chunk = event.data[:remaining]
                        target.append(chunk)
                        used[key] += len(chunk)
                elif isinstance(event, SandboxExecExit):
                    exit_code = event.exit_code
        await asyncio.wait_for(collect(), timeout=min(max(int(timeout_seconds), 30), 300) + 60)
        if exit_code is None:
            raise RuntimeError("Sandbox execution ended without a confirmed exit event.")
        return {"sandbox_id": sandbox.id, "exit_code": exit_code,
                "stdout": "".join(stdout), "stderr": "".join(stderr),
                "output_truncated": used["stdout"] >= output_limit or used["stderr"] >= output_limit,
                "network_policy": "deny-all"}
    finally:
        if sandbox is not None:
            try:
                await asyncio.wait_for(sandboxes.terminate(sandbox.id), timeout=15)
            except Exception as exc:
                cleanup_error = str(exc)
        if cleanup_error:
            # Never hide a workload failure; callers must surface cleanup uncertainty.
            raise RuntimeError("Sandbox cleanup was not confirmed for " + sandbox.id + ": " + cleanup_error)
