"""Criptografia de credenciais SMTP em repouso."""

import base64
import hashlib
import logging
import os

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)
SMTP_ENC_PREFIX = "enc:v1:"


def _get_fernet_key() -> bytes:
    key = (getattr(settings, "SMTP_ENCRYPTION_KEY", "") or os.getenv("SMTP_ENCRYPTION_KEY", "")).strip()
    if key:
        return key.encode("ascii")

    is_development = (
        getattr(settings, "DEBUG", False) or getattr(settings, "IS_TESTING", False)
    ) and not getattr(settings, "IS_PRODUCTION", False)
    if is_development:
        secret_key = getattr(settings, "SECRET_KEY", "")
        if secret_key:
            derived = hashlib.pbkdf2_hmac(
                "sha256",
                secret_key.encode("utf-8"),
                b"condogestao-smtp-dev-salt-v1",
                200_000,
            )
            logger.warning(
                "SMTP_ENCRYPTION_KEY ausente; chave de desenvolvimento derivada de SECRET_KEY."
            )
            return base64.urlsafe_b64encode(derived)

    raise ImproperlyConfigured("SMTP_ENCRYPTION_KEY não configurada em produção.")


def _get_fernet() -> Fernet:
    """Retorna Fernet com a chave configurada no momento da chamada."""
    return Fernet(_get_fernet_key())


def is_encrypted_secret(value: str) -> bool:
    return isinstance(value, str) and value.startswith(SMTP_ENC_PREFIX)


def encrypt_secret(plaintext: str) -> str:
    if not plaintext:
        return ""
    if is_encrypted_secret(plaintext):
        return plaintext
    token = _get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")
    return SMTP_ENC_PREFIX + token


def decrypt_secret(stored_value: str) -> str:
    if not stored_value:
        return ""
    if not is_encrypted_secret(stored_value):
        logger.info("Credencial SMTP legada em texto puro encontrada.")
        return stored_value

    try:
        token = stored_value[len(SMTP_ENC_PREFIX):].encode("ascii")
        return _get_fernet().decrypt(token).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError(
            "Não foi possível descriptografar a senha SMTP configurada."
        ) from exc
