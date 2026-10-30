"""Proveedores de clave intercambiables: se eligen con ``AUTH_PROVIDER``."""

from __future__ import annotations

from typing import Any, Mapping, Protocol

from netenforcer.dashboard.auth.security import verify_password


class ProviderUnavailable(Exception):
    """El proveedor no puede responder: no se concede el acceso."""


class AuthProvider(Protocol):
    """Valida la clave; usuarios, roles y MFA siguen en el dashboard."""

    name: str

    def verify(self, user: Mapping[str, Any] | None, password: str) -> bool:
        """True si la clave corresponde al usuario."""
        ...


class LocalProvider:
    """Clave guardada con Argon2 en ``auth_users``."""

    name = "local"

    def verify(self, user: Mapping[str, Any] | None, password: str) -> bool:
        return verify_password(user.get("password_hash") if user else None, password)


class RadiusProvider:
    """Reservado para el módulo AAA: mientras no exista, no concede acceso."""

    name = "radius"

    def verify(self, user: Mapping[str, Any] | None, password: str) -> bool:
        raise ProviderUnavailable("El proveedor RADIUS aún no está disponible")


_PROVIDERS: dict[str, type[LocalProvider] | type[RadiusProvider]] = {
    "local": LocalProvider,
    "radius": RadiusProvider,
}


def get_provider(name: str) -> AuthProvider:
    """Proveedor configurado.

    Raises:
        ValueError: Si el nombre no existe.
    """
    try:
        return _PROVIDERS[name]()
    except KeyError as exc:
        raise ValueError(f"AUTH_PROVIDER no válido: {name}") from exc
