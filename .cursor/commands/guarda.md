---
name: guarda
description: Respaldo local + GitHub si hace falta (sync / push / bundle)
---

Realiza respaldo en repo local y GitHub si es necesario.

Pasos obligatorios (en este orden):

1. `git fetch origin --prune` y `git status -sb`. Anotar rama actual y si hay cambios sin commit.
2. Si la rama trackea remoto y está **behind**: hacer `git pull` (fast-forward). Informar SHA antes/después.
3. Si hay commits locales **ahead** del remoto: hacer `git push` (sin force). Confirmar que `origin` quedó al día.
4. Si el working tree tiene cambios sin commit: listar archivos (`git status` / diff corto). **No** hagas commit ni push de esos cambios salvo que yo lo pida en este mensaje; indica que el respaldo GitHub de ese trabajo queda pendiente.
5. Respaldo local offline (siempre, si aplica):
   - Crear carpeta `Local_NoGit/respaldos/sesion_YYYY-MM-DD_HHMM/` (gitignored).
   - Escribir `MANIFEST.txt` con SHA de HEAD, rama, y si `main`/`origin/main` coinciden.
   - `git bundle create …/netenforcer-main.bundle main origin/main` (y `origin/prd/sot` si existe) y verificar el bundle.
6. Resumen final en 3–5 líneas: ¿GitHub al día? ¿bundle creado? ¿algo pendiente de commit?
7. Recordar apagar EC2 lab si está `running` y no se está usando (no apagar salvo que yo lo pida).
8. Nunca incluir secretos, passwords ni access keys en bitácora, mensajes ni commits.
