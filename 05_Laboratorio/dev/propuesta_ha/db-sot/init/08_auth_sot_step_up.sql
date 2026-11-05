-- Segundo MFA (verificación "step-up") al Actualizar SoT, por usuario (control DSH-01).
-- Se activa solo para la cuenta de administrador del sitio (Admin PRD); el resto queda en false.
-- La API no puede cambiar esta marca (no está entre los campos editables del portal de usuarios):
-- se asigna con SQL por quien administra la base, por ejemplo:
--   UPDATE auth_users SET sot_step_up = true WHERE username = '<admin del sitio>';
-- Seguro en volúmenes ya inicializados: solo ADD COLUMN IF NOT EXISTS.

ALTER TABLE auth_users ADD COLUMN IF NOT EXISTS sot_step_up BOOLEAN NOT NULL DEFAULT false;

COMMENT ON COLUMN auth_users.sot_step_up IS
    'true = pide un código MFA nuevo justo antes de aplicar Actualizar SoT';
