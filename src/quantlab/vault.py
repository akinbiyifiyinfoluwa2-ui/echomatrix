"""Authenticated encryption primitives for provider credential documents.

The encryption key must be supplied by the deployment environment and must never
be stored in the database or source repository.
"""

from cryptography.fernet import Fernet, InvalidToken


class VaultConfigurationError(RuntimeError):
    """Raised when the vault encryption key is absent or invalid."""


def encrypt_document(plaintext: bytes, key: str | bytes | None) -> str:
    """Encrypt a credential document with Fernet authenticated encryption."""
    if not key:
        raise VaultConfigurationError("QUANTLAB_VAULT_KEY is not configured")
    try:
        fernet = Fernet(key.encode("ascii") if isinstance(key, str) else key)
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise VaultConfigurationError("QUANTLAB_VAULT_KEY is invalid") from exc
    return fernet.encrypt(plaintext).decode("ascii")


def decrypt_document(ciphertext: str, key: str | bytes | None) -> bytes:
    """Decrypt a vault document; invalid keys or altered ciphertext fail closed."""
    if not key:
        raise VaultConfigurationError("QUANTLAB_VAULT_KEY is not configured")
    try:
        fernet = Fernet(key.encode("ascii") if isinstance(key, str) else key)
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise VaultConfigurationError("QUANTLAB_VAULT_KEY is invalid") from exc
    try:
        return fernet.decrypt(ciphertext.encode("ascii"))
    except (InvalidToken, UnicodeEncodeError) as exc:
        raise VaultConfigurationError("Vault document could not be authenticated") from exc
