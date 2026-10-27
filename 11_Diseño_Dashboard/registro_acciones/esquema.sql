-- Registro histórico de acciones manuales del dashboard: Rollback y Actualizar SoT.
-- Una fila por intento, aplicado o rechazado. Solo se agregan filas: los triggers
-- impiden modificar o borrar registros, para que sirva como evidencia de auditoría.
-- Motor: SQLite 3 (incluido en Python). Formato de origen: registro_acciones.jsonl.

CREATE TABLE IF NOT EXISTS acciones (
    id                  TEXT PRIMARY KEY,                    -- RB-0001 (rollback), SOT-0001 (actualizar SoT)
    ts                  TEXT NOT NULL,                       -- UTC, ISO 8601: 2026-10-26T23:44:03Z
    action              TEXT NOT NULL CHECK (action IN ('rollback', 'sot_update')),
    device_id           TEXT NOT NULL,
    user                TEXT NOT NULL DEFAULT '',            -- campo "Usuario" del modal
    note                TEXT NOT NULL DEFAULT '',            -- campo "Nota" del modal
    trigger_mode        TEXT NOT NULL DEFAULT '',            -- "trigger" del JSON; solo 'manual' se aplica
    client_ip           TEXT,                                -- IP de origen de la solicitud
    result              TEXT NOT NULL CHECK (result IN ('applied', 'no_change', 'rejected')),
    http_status         INTEGER NOT NULL,
    detail              TEXT,                                -- motivo del rechazo (NULL si se aplicó)
    status_before       TEXT,                                -- sync | drift | no-data | unmonitored
    status_after        TEXT,
    sot_commit_before   TEXT,
    sot_commit_after    TEXT,
    reviewed_last_check TEXT,                                -- extract que el usuario tenía en pantalla
    lines_removed       TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(lines_removed)),
    lines_restored      TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(lines_restored)),
    loaded_at           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS ix_acciones_ts ON acciones (ts);
CREATE INDEX IF NOT EXISTS ix_acciones_equipo ON acciones (device_id, ts);
CREATE INDEX IF NOT EXISTS ix_acciones_usuario ON acciones (user, ts);

CREATE TRIGGER IF NOT EXISTS acciones_sin_update BEFORE UPDATE ON acciones
BEGIN
    SELECT RAISE(ABORT, 'registro histórico: las filas no se modifican');
END;

CREATE TRIGGER IF NOT EXISTS acciones_sin_delete BEFORE DELETE ON acciones
BEGIN
    SELECT RAISE(ABORT, 'registro histórico: las filas no se borran');
END;
