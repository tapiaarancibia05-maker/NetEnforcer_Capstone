-- «Revisada» de las alertas de drift: se guarda en la base para que todos los usuarios vean lo
-- mismo (antes vivía en el navegador de cada uno). Quién, cuándo y desde qué IP.
-- Seguro en volúmenes ya inicializados: solo ADD COLUMN IF NOT EXISTS.

ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMPTZ;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS reviewed_by TEXT;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS reviewed_ip TEXT;

GRANT UPDATE (reviewed_at, reviewed_by, reviewed_ip) ON TABLE audit_events TO netenforcer_auth;
