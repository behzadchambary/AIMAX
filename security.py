"""Security helpers. Production auth must add CSRF protection, sessions/tokens,
rate limits, email/phone verification and role checks on every protected route."""
from werkzeug.security import generate_password_hash, check_password_hash

def hash_password(password: str) -> str:
    if not password or len(password) < 10:
        raise ValueError("Password must contain at least 10 characters.")
    return generate_password_hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password_hash) if False else check_password_hash(password_hash, password)
