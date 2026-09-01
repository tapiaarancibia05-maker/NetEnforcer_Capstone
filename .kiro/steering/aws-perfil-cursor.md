---
inclusion: always
---

# AWS CLI — perfil canónico de este proyecto

- **Usuario IAM:** `Cursor` (cuenta `217722172106`)
- **Perfil CLI:** `cursor` (también está como `[default]` en esta máquina)
- **Región por defecto:** `us-east-1` (ADR-001)
- **No usar** el perfil `cristian` para operaciones del laboratorio salvo que el usuario lo pida.

## Al trabajar con AWS

1. Preferir `aws ... --profile cursor` si hay duda de qué perfil está activo.
2. Verificar con `aws sts get-caller-identity` → ARN debe terminar en `user/Cursor`.
3. Access keys solo en `~\.aws\` o variables locales; nunca en Git, bitácora ni `.env.example`.
4. La contraseña de consola IAM no configura la CLI.
