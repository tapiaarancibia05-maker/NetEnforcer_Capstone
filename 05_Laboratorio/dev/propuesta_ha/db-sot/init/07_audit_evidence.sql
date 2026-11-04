-- Evidencia de los eventos de auditoría (.txt que genera la API).
-- context / sot_commit: se guardan al detectar el drift, para que la evidencia muestre lo que
-- se vio en ese momento aunque el equipo cambie después.
-- exported_*: última descarga (quién, cuándo, desde qué IP) y cuántas van; visible para todos.
-- Seguro en volúmenes ya inicializados: solo ADD COLUMN IF NOT EXISTS.

ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS context TEXT;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS sot_commit TEXT;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS exported_at TIMESTAMPTZ;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS exported_by TEXT;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS exported_ip TEXT;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS export_count INTEGER NOT NULL DEFAULT 0;

GRANT UPDATE (exported_at, exported_by, exported_ip, export_count)
    ON TABLE audit_events TO netenforcer_auth;
