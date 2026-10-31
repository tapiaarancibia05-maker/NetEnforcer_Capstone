-- Permisos del rol de la API de login (variable AUTH_DSN).
-- El rol netenforcer_auth se crea fuera de Git (provision-auth-db-ec2.sh) con
-- LOGIN y password desde secretos.env; este archivo solo aplica GRANT.
-- No toca el expediente (change_control_events / sot_promote_events).

GRANT CONNECT ON DATABASE sot_history TO netenforcer_auth;
GRANT USAGE ON SCHEMA public TO netenforcer_auth;

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
    auth_users,
    auth_sessions,
    auth_trusted_devices
    TO netenforcer_auth;

-- Registro de auditoría: la API no debe poder borrar ni reescribir eventos.
GRANT SELECT, INSERT ON TABLE auth_events TO netenforcer_auth;

-- Interruptor MFA y solicitudes de Actualizar SoT (login / NOC).
GRANT SELECT, INSERT, UPDATE ON TABLE auth_settings TO netenforcer_auth;
GRANT SELECT, INSERT, UPDATE ON TABLE sot_update_requests TO netenforcer_auth;

GRANT USAGE, SELECT ON SEQUENCE auth_trusted_devices_id_seq TO netenforcer_auth;
GRANT USAGE, SELECT ON SEQUENCE auth_events_id_seq TO netenforcer_auth;
GRANT USAGE, SELECT ON SEQUENCE sot_update_requests_id_seq TO netenforcer_auth;
