"""Acceso a las tablas ``auth_*`` de db-sot."""

from __future__ import annotations

from typing import Any


class StoreUnavailable(Exception):
    """La base no responde: la API rechaza el acceso (no deja pasar sin validar)."""


_UPDATABLE = {
    "display_name",
    "role",
    "password_hash",
    "mfa_secret_enc",
    "mfa_enrolled",
    "mfa_last_step",
    "active",
    "failed_attempts",
    "locked_until",
    "last_login_at",
    "must_change_password",
}


class AuthStore:
    """Consultas a Postgres; cada operación usa su propia conexión."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def _run(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        try:
            import psycopg
            from psycopg.rows import dict_row

            with psycopg.connect(self._dsn, connect_timeout=5, row_factory=dict_row) as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, params)
                    return list(cur.fetchall()) if cur.description else []
        except Exception as exc:
            raise StoreUnavailable("La base de usuarios no responde") from exc

    def get_user(self, username: str) -> dict[str, Any] | None:
        rows = self._run("SELECT * FROM auth_users WHERE username = %s", (username,))
        return rows[0] if rows else None

    def list_users(self) -> list[dict[str, Any]]:
        return self._run(
            """
            SELECT u.*,
                (SELECT count(*) FROM auth_sessions s
                  WHERE s.username = u.username AND s.expires_at > now()) AS sessions,
                (SELECT count(*) FROM auth_trusted_devices d
                  WHERE d.username = u.username AND d.expires_at > now()) AS trusted_devices
            FROM auth_users u ORDER BY u.username
            """
        )

    def create_user(self, username: str, name: str, role: str, password_hash: str) -> None:
        self._run(
            "INSERT INTO auth_users (username, display_name, role, password_hash, "
            "must_change_password) VALUES (%s, %s, %s, %s, TRUE)",
            (username, name, role, password_hash),
        )

    def update_user(self, username: str, **fields: Any) -> None:
        unknown = set(fields) - _UPDATABLE
        if unknown:
            raise ValueError(f"Campos no permitidos: {sorted(unknown)}")
        assignments = ", ".join(f"{name} = %s" for name in fields)
        self._run(
            f"UPDATE auth_users SET {assignments} WHERE username = %s",
            (*fields.values(), username),
        )

    def delete_user(self, username: str) -> None:
        self._run("DELETE FROM auth_users WHERE username = %s", (username,))

    def active_admins(self, excluding: str) -> int:
        rows = self._run(
            "SELECT count(*) AS n FROM auth_users "
            "WHERE role = 'admin' AND active AND username <> %s",
            (excluding,),
        )
        return int(rows[0]["n"])

    def get_mfa_switch(self) -> dict[str, Any] | None:
        rows = self._run("SELECT * FROM auth_settings WHERE id = 1")
        return rows[0] if rows else None

    def set_mfa_switch(
        self, required: bool, disabled_by: str | None, reason: str | None, reactivate_at: Any
    ) -> None:
        self._run(
            "INSERT INTO auth_settings (id, mfa_required, disabled_by, reason, reactivate_at) "
            "VALUES (1, %s, %s, %s, %s) ON CONFLICT (id) DO UPDATE SET "
            "mfa_required = EXCLUDED.mfa_required, disabled_by = EXCLUDED.disabled_by, "
            "reason = EXCLUDED.reason, reactivate_at = EXCLUDED.reactivate_at, updated_at = now()",
            (required, disabled_by, reason, reactivate_at),
        )

    def add_session(self, token_hash: str, username: str, expires_at: Any) -> None:
        self._run(
            "INSERT INTO auth_sessions (token_hash, username, expires_at) VALUES (%s, %s, %s)",
            (token_hash, username, expires_at),
        )

    def get_session(self, token_hash: str) -> dict[str, Any] | None:
        rows = self._run("SELECT * FROM auth_sessions WHERE token_hash = %s", (token_hash,))
        return rows[0] if rows else None

    def touch_session(self, token_hash: str) -> None:
        self._run(
            "UPDATE auth_sessions SET last_activity_at = now() WHERE token_hash = %s",
            (token_hash,),
        )

    def delete_session(self, token_hash: str) -> None:
        self._run("DELETE FROM auth_sessions WHERE token_hash = %s", (token_hash,))

    def delete_user_sessions(self, username: str, keep: str | None = None) -> None:
        self._run(
            "DELETE FROM auth_sessions WHERE username = %s AND token_hash <> %s",
            (username, keep or ""),
        )

    def add_device(self, token_hash: str, username: str, expires_at: Any) -> None:
        self._run(
            "INSERT INTO auth_trusted_devices (token_hash, username, expires_at) "
            "VALUES (%s, %s, %s)",
            (token_hash, username, expires_at),
        )

    def device_valid(self, token_hash: str, username: str) -> bool:
        rows = self._run(
            "SELECT 1 AS ok FROM auth_trusted_devices "
            "WHERE token_hash = %s AND username = %s AND expires_at > now()",
            (token_hash, username),
        )
        return bool(rows)

    def delete_devices(self, username: str) -> None:
        self._run("DELETE FROM auth_trusted_devices WHERE username = %s", (username,))

    def add_event(
        self, event: str, username: str, actor: str | None, ip: str | None, detail: str = ""
    ) -> None:
        self._run(
            "INSERT INTO auth_events (event, username, actor, ip, detail) "
            "VALUES (%s, %s, %s, %s, %s)",
            (event, username, actor, ip, detail),
        )
