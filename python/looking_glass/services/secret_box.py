"""Encryption at rest for secrets Looking Glass must send onward (Scrying Glass campaign tokens).

The key comes from an environment variable (``scrying_glass.secret_key_env``,
default ``LG_SECRET_KEY``), never from the database or the configuration file.
A Fernet key is derived from it with HKDF-SHA256, so any random string of at
least 32 characters works. Without a key, nothing can be stored or read.
"""
import base64
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

MIN_KEY_LENGTH = 32
_INFO = b"looking-glass/scrying-glass-campaign-tokens/v1"


class SecretBoxError(Exception):
    """Safe message for the admin UI."""


class SecretBox:
    def __init__(self, secret: str):
        if not isinstance(secret, str) or len(secret) < MIN_KEY_LENGTH:
            raise SecretBoxError(f"The encryption key must be at least {MIN_KEY_LENGTH} characters.")
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_INFO).derive(secret.encode("utf-8"))
        self._fernet = Fernet(base64.urlsafe_b64encode(key))

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("ascii")

    def decrypt(self, value: str) -> str:
        try:
            return self._fernet.decrypt(value.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError, UnicodeError):
            raise SecretBoxError("A stored token cannot be decrypted: the encryption key changed. "
                                 "Connect the campaign again with a new token.") from None


def from_environment(env_name: str):
    """SecretBox for the configured variable, or None when it is not set."""
    secret = os.environ.get(env_name, "")
    if not secret:
        return None
    return SecretBox(secret)
