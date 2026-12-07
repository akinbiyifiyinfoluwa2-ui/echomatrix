"""Authenticated credential-vault encryption tests."""

import pytest
from cryptography.fernet import Fernet

from quantlab.vault import (
    VaultConfigurationError,
    decrypt_document,
    encrypt_document,
)


def test_vault_round_trip_encrypts_and_decrypts_document() -> None:
    key = Fernet.generate_key()
    plaintext = b'{"provider":"gemini","api_key":"test-only-secret"}'
    ciphertext = encrypt_document(plaintext, key)
    assert ciphertext != plaintext.decode()
    assert "test-only-secret" not in ciphertext
    assert decrypt_document(ciphertext, key) == plaintext


def test_vault_requires_encryption_key() -> None:
    with pytest.raises(VaultConfigurationError, match="not configured"):
        encrypt_document(b"credential", None)


def test_vault_rejects_invalid_key() -> None:
    with pytest.raises(VaultConfigurationError, match="invalid"):
        encrypt_document(b"credential", "not-a-fernet-key")


def test_vault_rejects_tampered_ciphertext() -> None:
    key = Fernet.generate_key()
    ciphertext = encrypt_document(b"credential", key)
    altered = ciphertext[:-2] + ("AA" if ciphertext[-2:] != "AA" else "BB")
    with pytest.raises(VaultConfigurationError, match="authenticated"):
        decrypt_document(altered, key)
