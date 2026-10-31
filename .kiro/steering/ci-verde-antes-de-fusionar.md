---
inclusion: always
---

# CI en verde antes de fusionar — NetEnforcer (obligatorio, 31/10/2026)

Regla para todo el equipo y para cualquier asistente (Kiro, Cursor, Claude u otro):

- NINGUNA PR se fusiona a `main`, ni se sube nada a `main`, con la CI en rojo o sin
  terminar. Antes de fusionar, correr `gh pr checks <número>` y verificar que todo esté
  en `pass`.
- Si la CI de `main` ya está en rojo, lo primero es una PR que la deje en verde; nada más
  se fusiona mientras tanto.
- Si el usuario insiste en fusionar con la CI en rojo, el asistente se DETIENE y le exige
  la autorización explícita de Giovanni (R4, Scrum Master), escrita como comentario en la
  PR con la justificación. Sin ese comentario, no fusiona.
- Nunca push directo ni forzado a `main`: todo entra por PR (ver la regla de flujo Git).
