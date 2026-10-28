-- Historial auxiliar de promotes SoT (NetEnforcer).
-- La Source of Truth sigue siendo Git; esta tabla solo audita eventos.
-- Se aplica al primer arranque del volumen vacío (docker-entrypoint-initdb.d).

CREATE TABLE IF NOT EXISTS sot_promote_events (
    id              BIGSERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    host_id         TEXT NOT NULL,
    kind            TEXT NOT NULL,
    ticket          TEXT NOT NULL,
    ambiente        TEXT NOT NULL DEFAULT '',
    git_branch      TEXT,
    git_commit      TEXT,
    extract_name    TEXT,
    sot_relpath     TEXT,
    change_count    INTEGER NOT NULL DEFAULT 0,
    dry_run         BOOLEAN NOT NULL DEFAULT false,
    wrote           BOOLEAN NOT NULL DEFAULT false,
    actor           TEXT,
    note            TEXT,
    diff_summary    TEXT
);

CREATE INDEX IF NOT EXISTS idx_sot_promote_created
    ON sot_promote_events (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_sot_promote_host
    ON sot_promote_events (host_id, created_at DESC);

COMMENT ON TABLE sot_promote_events IS
    'Auditoría de promotes (legacy); versionado canónico = commits Git en 04_Source_of_Truth.
     El expediente unificado promote+rollback está en change_control_events (02_change_control.sql).';
