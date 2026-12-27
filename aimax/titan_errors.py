"""Typed errors shared by the self-hosted AIMAX TITAN runtime."""

class ProviderNotConfigured(RuntimeError):
    """A required local model or runtime dependency is missing."""


class ProviderError(RuntimeError):
    """A local inference operation failed."""
