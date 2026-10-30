"""Crea cuentas desde el servidor, con clave temporal que se muestra una sola vez.

Uso en la EC2 (lee ``.env``):
    python -m netenforcer.dashboard.auth.bootstrap isidora "Isidora" admin
"""

from __future__ import annotations

import argparse

from netenforcer.config.settings import get_settings
from netenforcer.dashboard.auth import security
from netenforcer.dashboard.auth.routes import PERMISSIONS, USERNAME_RE, build_runtime


def main(argv: list[str] | None = None) -> int:
    """Crea una cuenta; no modifica una que ya existe."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("name")
    parser.add_argument("role", choices=sorted(PERMISSIONS))
    args = parser.parse_args(argv)
    username = args.username.strip().lower()
    if not USERNAME_RE.match(username):
        parser.error("usuario no válido")
    runtime = build_runtime(get_settings())
    if runtime is None:
        parser.error("define AUTH_PROVIDER en .env")
    if runtime.store.get_user(username):
        print(f"{username}: ya existe, no se modifica")
        return 1
    password = security.temp_password()
    runtime.store.create_user(username, args.name, args.role, security.hash_password(password))
    runtime.store.add_event("usuario_creado", username, "bootstrap", None, args.role)
    print(f"{username} ({args.role}) clave temporal: {password}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
