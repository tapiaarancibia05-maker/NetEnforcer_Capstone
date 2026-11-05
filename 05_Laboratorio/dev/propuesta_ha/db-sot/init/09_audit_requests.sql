-- Solicitudes de Actualizar SoT (pestaña Solicitudes de Eventos de auditoría).
-- El operador solicita; un administrador aprueba (con su Actualizar SoT, y segundo MFA si su
-- cuenta lo exige) o rechaza con motivo. Si el drift cambia antes, la solicitud vence.
-- Se guardan en audit_events (categoría «solicitud», ID SO-MMDD-NNN) para tener Historial y
-- evidencia como el resto. Seguro en volúmenes ya inicializados.

ALTER TABLE audit_events DROP CONSTRAINT IF EXISTS audit_events_category_check;
ALTER TABLE audit_events ADD CONSTRAINT audit_events_category_check
    CHECK (category IN ('drift', 'accion', 'enlace', 'solicitud'));

ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS drift_fingerprint TEXT;  -- drift solicitado
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS decided_by TEXT;         -- admin que resolvió
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS decided_ip TEXT;
ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS decision_note TEXT;      -- motivo del rechazo / vencimiento

-- Estados de una solicitud en «status»: pending | approved | rejected | expired.
GRANT UPDATE (status, ref, decided_by, decided_ip, decision_note)
    ON TABLE audit_events TO netenforcer_auth;
