"""Primitivas de seguridad: hash de claves, tokens, cifrado del secreto MFA y TOTP."""

from __future__ import annotations

import hashlib
import secrets
import time

import pyotp
import segno
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from cryptography.fernet import Fernet

_hasher = PasswordHasher()
# Se verifica contra este hash si el usuario no existe: así no se delata por el tiempo de respuesta.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))
ISSUER = "NetEnforcer"


def hash_password(password: str) -> str:
    """Hash Argon2 de la clave."""
    return _hasher.hash(password)


def verify_password(stored_hash: str | None, password: str) -> bool:
    """Compara la clave con su hash; sin hash, gasta el mismo tiempo y responde False."""
    try:
        return _hasher.verify(stored_hash or _DUMMY_HASH, password) and bool(stored_hash)
    except (Argon2Error, InvalidHashError):
        return False


def new_token() -> str:
    """Token aleatorio para cookies de sesión o de dispositivo."""
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    """En la base solo queda el hash: quien la lea no puede usar el token."""
    return hashlib.sha256(token.encode()).hexdigest()


def temp_password() -> str:
    """Clave temporal aleatoria; se muestra una sola vez."""
    return secrets.token_urlsafe(12)


class SecretBox:
    """Cifra el secreto MFA con la clave de ``AUTH_SECRET_KEY`` (fuera de Git)."""

    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode())

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode()).decode()

    def decrypt(self, value: str) -> str:
        return self._fernet.decrypt(value.encode()).decode()


def new_mfa_secret() -> str:
    """Secreto TOTP nuevo, propio de cada persona."""
    return pyotp.random_base32()


def totp_step(
    secret: str, code: str, last_step: int | None, now: float | None = None
) -> int | None:
    """Valida el código y devuelve su paso de tiempo.

    Args:
        secret: Secreto TOTP en base32.
        code: Código ingresado.
        last_step: Último paso aceptado; un código ya usado no vale dos veces.
        now: Hora a evaluar (por defecto, la actual).

    Returns:
        El paso aceptado, o None si el código no sirve.
    """
    totp = pyotp.TOTP(secret)
    moment = time.time() if now is None else now
    current = int(moment // totp.interval)
    clean = str(code or "").strip().replace(" ", "")
    for step in (current - 1, current, current + 1):
        if secrets.compare_digest(totp.at(step * totp.interval), clean):
            return step if last_step is None or step > last_step else None
    return None


def otpauth_uri(secret: str, username: str) -> str:
    """URI que leen Google o Microsoft Authenticator."""
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=ISSUER)


def qr_svg(uri: str) -> str:
    """QR de la URI como SVG en línea, para enrolar el MFA en la pantalla de acceso."""
    return segno.make(uri, error="m").svg_inline(scale=4, border=2, dark="#000", light="#fff")
