# Consola R4 — NetEnforcer

Panel de mando de R4 (ciberseguridad, pruebas y Scrum Master): inicio de sesión, revisiones de
infraestructura, línea base y auditorías, con guardas de seguridad y explicación de cada paso.

## Cómo se usa

```powershell
cd 07_Pruebas\Consola_R4
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4.py            # menú (pregunta QA o PRD)
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4.py inicio      # inicio de sesión en tablas
..\..\03_Codigo_Fuente\venv\Scripts\python.exe r4.py inicio --json
```

Dependencias: `requirements-r4.txt` (click, rich, requests). AWS se consulta con la CLI `aws` y el
perfil personal; la API key de Meraki se lee de la variable de usuario `MERAKI_API_KEY` y nunca se muestra.

## Diseño

- **Una consola, varios módulos:** `consola_r4/nucleo.py` (contexto, guardas, riesgo, registro) y un
  módulo por área (`inicio.py`; próximos: infraestructura, auditoría, Git).
- **Entorno al iniciar:** QA por defecto; PRD exige escribir `PRD`.
- **Guardas:** identidad AWS = usuario IAM personal (nunca el perfil `cursor`); nunca en `main`.
- **Niveles de riesgo:** 🟢 lectura · 🟡 cambio local o en la rama · 🔴 cambio compartido o en un
  equipo real (pide escribir `CONFIRMO`, o `PRD` en producción, y muestra la reversión).
- **Modo aprendizaje:** cada opción explica qué hace, por qué y el comando real equivalente.
- **Registro:** cada acción queda en `Local_NoGit/R4/consola/registro_acciones.jsonl`.
- **Configuración personal** (perfil, rama, IDs): `Local_NoGit/R4/consola/config.json` (fuera de Git).

## Etapas

| Etapa | Contenido | Estado |
|---|---|---|
| A | Núcleo + inicio de sesión (Git, mensajes, EC2, Meraki) | ✅ |
| A2 | Respaldo en Git (commit, push, PR) y cierre de sesión | Pendiente |
| B | Infraestructura y línea base (estado de equipos, respaldos AMI/Meraki, cumplimiento) | Pendiente |
| C | Auditoría (envuelve `07_Pruebas/Auditoria_Seguridad`) y mensajes de corrección | Pendiente |
| D | Preparación de la defensa (preguntas de la comisión) | Pendiente |
