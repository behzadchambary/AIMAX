"""Typed errors for the self-hosted AIMAX TITAN runtime."""

class LocalModelNotConfigured(RuntimeError):
    """A required local model or runtime dependency is missing."""


class LocalInferenceError(RuntimeError):
    """A local inference operation failed."""
