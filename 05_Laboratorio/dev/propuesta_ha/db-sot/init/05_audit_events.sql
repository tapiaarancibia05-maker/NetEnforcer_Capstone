-- Eventos de auditoría del NOC: drift por línea, acciones (Rollback / Actualizar SoT) y
-- estados de enlaces. Antes se armaban en el navegador y se perdían al recargar.
-- Seguro en volúmenes ya inicializados: solo CREATE IF NOT EXISTS.

CREATE TABLE IF NOT EXISTS audit_events (
    id           BIGSERIAL PRIMARY KEY,
    event_id     TEXT NOT NULL,               -- DR-1104-001 · AC-1104-001 · EN-1104-001
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    category     TEXT NOT NULL CHECK (category IN ('drift', 'accion', 'enlace')),
    host_id      TEXT NOT NULL,               -- equipo (drift/acción) o id del enlace
    dedupe_key   TEXT,                        -- drift/enlace: mismo hallazgo abierto = una fila
    operation    TEXT,                        -- drift: added | removed
    line         TEXT,                        -- drift: línea de configuración
    state        TEXT,                        -- enlace: down | degraded | drift | …
    description  TEXT NOT NULL DEFAULT '',
    username     TEXT,                        -- quién hizo el cambio o ejecutó la acción
    source_ip    TEXT,                        -- desde dónde
    channel      TEXT,                        -- ssh | meraki | dashboard
    changed_at   TIMESTAMPTZ,                 -- hora del cambio según la evidencia
    action       TEXT,                        -- acción: rollback | promote
    status       TEXT,                        -- acción: applied | noop | rejected
    reason       TEXT,                        -- acción: nota del operador (el porqué)
    ref          TEXT,                        -- acción: registro RB-… / SOT-…
    resolved_at  TIMESTAMPTZ,                 -- drift/enlace: cuándo dejó de verse
    resolved_by  TEXT                         -- event_id de la acción que lo resolvió
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_audit_events_event_id ON audit_events (event_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_audit_events_open
    ON audit_events (dedupe_key) WHERE resolved_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_audit_events_cat ON audit_events (category, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_events_host ON audit_events (host_id, created_at DESC);

COMMENT ON TABLE audit_events IS
    'Eventos de auditoría del NOC (drift, acciones, enlaces); la API no borra filas';

-- La API (rol de AUTH_DSN) inserta y lee; solo puede completar la atribución y cerrar el hallazgo.
GRANT SELECT, INSERT ON TABLE audit_events TO netenforcer_auth;
GRANT UPDATE (username, source_ip, channel, changed_at, resolved_at, resolved_by)
    ON TABLE audit_events TO netenforcer_auth;
GRANT USAGE, SELECT ON SEQUENCE audit_events_id_seq TO netenforcer_auth;
