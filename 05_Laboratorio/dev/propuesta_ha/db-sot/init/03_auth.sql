-- Acceso al NOC: usuarios, sesiones, dispositivos recordados, eventos y solicitudes de SoT.
-- Solo tablas nuevas auth_* y sot_update_requests: no toca el expediente de control de cambios.
-- Seguro en volúmenes ya inicializados: solo CREATE IF NOT EXISTS.

CREATE TABLE IF NOT EXISTS auth_users (
    username         TEXT PRIMARY KEY,
    display_name     TEXT NOT NULL,
    role             TEXT NOT NULL CHECK (role IN ('lector', 'auditor', 'operador', 'admin')),
    provider         TEXT NOT NULL DEFAULT 'local',
    password_hash    TEXT,
    mfa_secret_enc   TEXT,
    mfa_enrolled     BOOLEAN NOT NULL DEFAULT FALSE,
    mfa_last_step    BIGINT,
    must_change_password BOOLEAN NOT NULL DEFAULT TRUE,
    active           BOOLEAN NOT NULL DEFAULT TRUE,
    failed_attempts  INTEGER NOT NULL DEFAULT 0,
    locked_until     TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash        TEXT PRIMARY KEY,
    username          TEXT NOT NULL REFERENCES auth_users (username) ON DELETE CASCADE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_activity_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at        TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_user ON auth_sessions (username);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_expires ON auth_sessions (expires_at);

CREATE TABLE IF NOT EXISTS auth_trusted_devices (
    id          BIGSERIAL PRIMARY KEY,
    username    TEXT NOT NULL REFERENCES auth_users (username) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at  TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_devices_user ON auth_trusted_devices (username);

-- Sin FK a auth_users: el historial se conserva aunque se elimine la cuenta.
CREATE TABLE IF NOT EXISTS auth_events (
    id          BIGSERIAL PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    event       TEXT NOT NULL,
    username    TEXT NOT NULL,
    actor       TEXT,
    ip          TEXT,
    detail      TEXT
);

CREATE INDEX IF NOT EXISTS idx_auth_events_created ON auth_events (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_auth_events_user ON auth_events (username, created_at DESC);

-- Interruptor del MFA al ingresar: sin fila, el MFA es obligatorio.
CREATE TABLE IF NOT EXISTS auth_settings (
    id            INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    mfa_required  BOOLEAN NOT NULL DEFAULT TRUE,
    disabled_by   TEXT,
    reason        TEXT,
    reactivate_at TIMESTAMPTZ,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Solicitud de actualización de SoT: el operador la crea y un admin la resuelve con MFA.
CREATE TABLE IF NOT EXISTS sot_update_requests (
    id            BIGSERIAL PRIMARY KEY,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    host_id       TEXT NOT NULL,
    requested_by  TEXT NOT NULL,
    reason        TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'approved', 'rejected')),
    resolved_by   TEXT,
    resolved_at   TIMESTAMPTZ,
    resolution    TEXT,
    audit_id      TEXT
);

CREATE INDEX IF NOT EXISTS idx_sot_requests_status ON sot_update_requests (status, created_at DESC);

COMMENT ON TABLE sot_update_requests IS
    'Solicitudes de Actualizar SoT; SoT canónica = Git, expediente = change_control_events';
