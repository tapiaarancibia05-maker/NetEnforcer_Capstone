# Modelo de datos — NetEnforcer

La persistencia estructurada del laboratorio vive en **PostgreSQL 16** (`db-sot`),
nodo Containerlab detrás de `fw1`. **No sustituye** la Source of Truth: el
versionado canónico de configuraciones sigue en Git (`04_Source_of_Truth/`).

| Documento | Contenido |
|---|---|
| [`Modelo_Datos_db-sot.md`](Modelo_Datos_db-sot.md) | Tablas, roles, DSN, estado observado en PRD |

Scripts SQL de arranque / migración:

`05_Laboratorio/dev/propuesta_ha/db-sot/init/` (`01` … `09`).

Guía operativa del nodo: `05_Laboratorio/dev/propuesta_ha/db-sot/README.md`.
