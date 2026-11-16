-- OE4, pieza B: ventanas de mantenimiento (04_Source_of_Truth/mantenimientos.yaml).
-- Un drift que nace dentro de una ventana vigente se guarda con el ticket y no genera aviso.
-- La ventana no aprueba el cambio: el operador igual decide con Actualizar SoT o Rollback.
-- Seguro en volúmenes ya inicializados. En PRD, respaldar antes: pg_dump -t audit_events.

ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS maintenance_ticket TEXT;  -- CHG-1234

-- La API la escribe solo al insertar (GRANT INSERT ya cubre la tabla completa): no se agrega
-- permiso de UPDATE, para que un evento no pueda marcarse «en mantenimiento» después.
