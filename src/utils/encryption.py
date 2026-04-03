from cryptography.fernet import Fernet, InvalidToken
from typing import Optional
from src.core.config import settings
import base64
import os


def _get_fernet() -> Fernet:
    """Get Fernet instance using the configured encryption key."""
    key = settings.encryption_key
    if not key:
        # Generate a stable key from secret_key if not set
        import hashlib
        raw = hashlib.sha256(settings.secret_key.encode()).digest()
        key = base64.urlsafe_b64encode(raw).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(value: str) -> str:
    """Encrypt a string value. Returns base64-encoded ciphertext."""
    f = _get_fernet()
    return f.encrypt(value.encode()).decode()


def decrypt(value: str) -> Optional[str]:
    """Decrypt a string value. Returns None if decryption fails."""
    if not value:
        return None
    try:
        f = _get_fernet()
        return f.decrypt(value.encode()).decode()
    except (InvalidToken, Exception):
        return None


def generate_encryption_key() -> str:
    """Generate a new Fernet encryption key."""
    return Fernet.generate_key().decode()
