# Plan de cierre — Auditoría QA 2026-10-28 (R2 Cristian)

Fuente: `auditoria_2026-10-28_2008_QA.pdf` (no subir el PDF a Git).

## Orden de trabajo

| # | ID | Acción | Estado |
|---|-----|--------|--------|
| 1 | SYS-02 | Evidenciar logrotate 90d (`/etc/logrotate.d/netenforcer-syslog`) — FP del scanner (buscaba otro nombre) | **hecho** (sandbox) |
| 2 | RAD-01 | Secreto RADIUS fuerte en `secretos.env` + clients lab; sin `testing123` activo en contenedor | **hecho** (sandbox); scripts deploy/fix cargan secret y lo aplican |
| 3 | AWS-01 | SG lab (`sg-075ba623ce876bced`): UDP 500/4500 solo WAN MX; quitado HTTP 80 a `0.0.0.0/0` | **hecho** |
| 4 | AWS-04 | VPC Flow Logs `fl-0ea862831cc0f80ea` → `/netenforcer/vpc-flow-logs` (90d) | **hecho** |
| 5 | AWS-07 | Política contraseñas IAM: 14+, complejidad, age 90, reuse 5 | **hecho** |
| 6 | AWS-12 | Budget `NetEnforcer-Creditos` 100 USD/mes + alertas 40/80 % a `gi.borzone@duocuc.cl` y `cri.tapiaa@duocuc.cl` | **hecho** (faltan correos Duoc de Constanza e Isidora) |
| 7 | GH-05 | Password Postgres fuera de Git + rotada en QA; baseline sin esas líneas | **hecho** (PR #36) |
| 7b | GH-08 | `.secrets.baseline` (entropía `ssm-sync-*.json`, etc.) | **en rama** |
| 8 | GH-06 | `.github/CODEOWNERS` por rol | **en rama** |
| 9 | AWS-10 / AWS-11 | Rotar/documentar keys `cristian`; uso de `Cursor` | manual / reunión |
| 10 | AWS-09 | MFA consola (Constanza, Isidora, Cursor) | equipo |
| 11 | GH-01 | Protección `main` (GitHub Pro / Student Pack) | dueño repo |
| 12 | AWS-06 | GuardDuty | riesgo aceptado si no hay suscripción |

## Evidencia rápida SYS-02 / RAD-01 (sandbox `i-030df5c146b501406`)

- Logrotate: `/etc/logrotate.d/netenforcer-syslog` → `daily` + `rotate 90`.
- RADIUS: contenedor `clab-netenforcer-dev-radius`; `testing123` ausente post-rotación.
- Secreto: solo en `/etc/netenforcer/secretos.env` (+ `.env` app); **no** en Git.

## Fuera de este lote

- Hallazgos R1 (Constanza) y Meraki aceptados (R4).
- NLB temporal de debug acceso público (costo): decidir apagar aparte.
- Lab canónico (`netenforcer-lab`) estaba `stopped`: aplicar mismo RAD-01 al encenderlo / redeploy.

## Cierre demo QA / créditos AWS (meta 02/12) — deploy key write

Observación Msg 28 (Giovanni): la deploy key `qa-sot-write-sandbox` puede escribir en
**todo** el repo (incluida `main`) mientras GH-01 no esté activo. Decisión R2 (31/10):
opción 2 — clave solo mientras se use Actualizar SoT / video; retiro al cerrar.

| # | Acción | Estado |
|---|--------|--------|
| A | Retirar deploy key en GitHub (Settings → Deploy keys) | pendiente cierre |
| B | Borrar clave privada en sandbox (`/etc/netenforcer/github-qa-sot-deploy` o path vigente) | pendiente cierre |
| C | Verificar que esa clave ya no autentica (`git ls-remote` falla) | pendiente cierre |
| D | Con Pro/Student Pack: proteger `main` (GH-01) — cierra el riesgo de raíz | pendiente Pro |
