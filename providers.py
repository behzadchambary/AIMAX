"""AI provider adapter placeholder.

Keep provider keys on the server in environment variables. Never put API keys in
static/app.js or return them from an API endpoint.
"""
import os

def provider_status():
    return {
        "provider_configured": bool(os.getenv("AI_API_KEY")),
        "message": "Connect and implement a supported AI provider before generation."
    }

def generate_text(prompt: str):
    if not os.getenv("AI_API_KEY"):
        raise RuntimeError("AI provider is not configured.")
    raise NotImplementedError("Provider request/response adapter is not implemented yet.")
