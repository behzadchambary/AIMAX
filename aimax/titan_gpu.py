"""Single-node GPU admission control shared by all local TITAN models."""
from __future__ import annotations

import threading
from contextlib import contextmanager

_GPU_SLOT = threading.Lock()


@contextmanager
def gpu_inference_slot():
    """Serialize model loading and inference to avoid overlapping GPU allocations."""
    with _GPU_SLOT:
        yield
