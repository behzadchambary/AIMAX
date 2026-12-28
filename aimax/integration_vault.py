"""Authenticated encryption for provider credentials.

The encryption key must be a URL-safe base64 encoded 32-byte value supplied
through AIMAX_INTEGRATION_ENCRYPTION_KEY. Ciphertext is bound to the owning
user/provider pair as AES-GCM associated data to prevent record swapping.
"""
import base64
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class CredentialVaultError(RuntimeError):
    pass

def _key():
    value = os.getenv("AIMAX_INTEGRATION_ENCRYPTION_KEY", "").strip()
    if not value:
        raise CredentialVaultError("Credential vault is not configured.")
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except Exception as exc:
        raise CredentialVaultError("Credential vault key must be URL-safe base64.") from exc
    if len(raw) != 32:
        raise CredentialVaultError("Credential vault key must decode to exactly 32 bytes.")
    return raw

def encrypt_credential(secret: str, *, user_id: int, provider: str) -> str:
    if not isinstance(secret, str) or not secret or len(secret) > 20000:
        raise CredentialVaultError("Credential value is empty or too large.")
    if not provider or len(provider) > 40 or int(user_id) <= 0:
        raise CredentialVaultError("Credential owner metadata is invalid.")
    nonce = os.urandom(12)
    aad = f"aimax-credential:v1:{int(user_id)}:{provider}".encode("utf-8")
    ciphertext = AESGCM(_key()).encrypt(nonce, secret.encode("utf-8"), aad)
    return "v1." + base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii").rstrip("=")

def decrypt_credential(envelope: str, *, user_id: int, provider: str) -> str:
    if not isinstance(envelope, str) or not envelope.startswith("v1."):
        raise CredentialVaultError("Credential envelope version is unsupported.")
    try:
        packed = base64.urlsafe_b64decode(envelope[3:] + "=" * (-len(envelope[3:]) % 4))
        if len(packed) < 29:
            raise ValueError("short ciphertext")
        nonce, ciphertext = packed[:12], packed[12:]
        aad = f"aimax-credential:v1:{int(user_id)}:{provider}".encode("utf-8")
        return AESGCM(_key()).decrypt(nonce, ciphertext, aad).decode("utf-8")
    except CredentialVaultError:
        raise
    except Exception as exc:
        raise CredentialVaultError("Credential could not be authenticated or decrypted.") from exc
