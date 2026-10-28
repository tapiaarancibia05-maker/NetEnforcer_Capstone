-- Control de cambios (PMBOK): expediente de decisiones promote + rollback.
-- Complementa sot_promote_events (legacy promotes). Git sigue siendo la SoT.
-- Seguro en volúmenes ya inicializados: solo CREATE IF NOT EXISTS.

CREATE TABLE IF NOT EXISTS change_control_events (
    id                   BIGSERIAL PRIMARY KEY,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    audit_id             TEXT NOT NULL,
    action               TEXT NOT NULL,
    host_id              TEXT NOT NULL,
    kind                 TEXT NOT NULL DEFAULT '',
    ambiente             TEXT NOT NULL DEFAULT '',
    status               TEXT NOT NULL,
    operator             TEXT NOT NULL,
    reason               TEXT NOT NULL,
    ticket               TEXT NOT NULL DEFAULT '',
    sot_commit           TEXT,
    sot_relpath          TEXT,
    verification_status  TEXT,
    change_count         INTEGER NOT NULL DEFAULT 0,
    diff_summary         TEXT,
    detail               TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_cce_audit_id
    ON change_control_events (audit_id);

CREATE INDEX IF NOT EXISTS idx_cce_created
    ON change_control_events (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_cce_host
    ON change_control_events (host_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_cce_action
    ON change_control_events (action, created_at DESC);

COMMENT ON TABLE change_control_events IS
    'Expediente de control de cambios (promote|rollback); SoT canónica = Git';

COMMENT ON COLUMN change_control_events.action IS
    'promote = incorporar extract a SoT; rollback = devolver equipo a SoT';
