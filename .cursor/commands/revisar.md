---
name: revisar
description: Sync GitHub → local y revisar mensajes nuevos del buzón R2
---

Revisa si hay actualizaciones en GitHub y actualiza mi repo local y luego revisa si tengo mensajes nuevos.

Pasos obligatorios (en este orden):

1. `git fetch origin --prune` y `git pull` de la rama actual (si estás en `main`, alinear con `origin/main`).
2. Informar si había commits nuevos o si ya estaba al día (SHA corto).
3. Leer `09_Planificacion/Mensajes_Equipo/Cristian_R2.md` y listar solo mensajes con estado `nuevo` (número, de quién, fecha Chile, asunto y resumen breve).
4. Si no hay `nuevo`, decirlo explícitamente.
5. No marques como leído ni respondas salvo que yo lo pida.
