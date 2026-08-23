# Prompt para Cursor — setup PC de Constanza (R1)

**Uso:** Constanza abre Cursor **en su computador**, pega el bloque de abajo en un chat nuevo (Agent).  
**Quién entrega este archivo:** Cristian.  
**No incluir en el chat:** contraseñas de consola AWS, access keys, `.pem`, tokens.

Si el equipo dice “GitLab” por costumbre: el repositorio canónico de NetEnforcer es **GitHub**.

---

```
Hola. Soy Constanza Bravo, R1 (Infraestructura y laboratorio) del proyecto de título NetEnforcer.

Este computador es NUEVO para el proyecto. Quiero dejarlo alineado con el de Cristian (R2), sin inventar cuentas ni pegar secretos en el repo.

CONTEXTO
- Repo canónico (GitHub, privado): https://github.com/tapiaarancibia05-maker/NetEnforcer_Capstone
- Dueño del remoto: tapiaarancibia05-maker (NO usar la cuenta antigua critapiaa-beep).
- Mi rol: R1. Trato: Constanza (no “María”).
- AWS: cuenta del equipo 217722172106, región us-east-1. El lab cloud aún no está levantado; yo voy a crear VPC/EC2 según 05_Laboratorio/AWS_Handoff_R1_Constanza.md
- En el PC de Cristian el perfil AWS CLI se llama `cursor` (usuario IAM Cursor). En ESTE PC debo usar MIS propias credenciales IAM (usuario mío, o keys que me cree un admin). NUNCA reutilizar access keys de otro integrante ni guardarlas en Git.

OBJETIVO DE ESTA SESIÓN
1. Verificar/instalar: Git, GitHub CLI (`gh`), AWS CLI v2, Python 3.10+ (si no está).
2. Autenticar GitHub en `gh` con MI usuario (el que ya es colaborador write del repo, o pedir a Cristian que me invite).
3. Clonar el repo en una ruta local clara (ej. Documentos/NetEnforcer_Capstone) y dejar `origin` apuntando a tapiaarancibia05-maker/NetEnforcer_Capstone.
4. Configurar AWS CLI: perfil llamado `cursor` O un perfil `constanza` documentado, región `us-east-1`, output json. Pedirme las keys por el flujo `aws configure` (input local), NO las escribas en archivos del repositorio ni en BITACORA.
5. Verificar: `aws sts get-caller-identity` y `gh auth status` + `git remote -v`.
6. Abrir el proyecto en Cursor para que cargue `.cursorrules` y `.cursor/rules/` (equipo, GitHub canónico, AWS).
7. NO hagas push, NO crees EC2, NO commitees .env ni credentials, salvo que yo lo pida explícitamente.

REGLAS
- Si falta la invitación de GitHub al repo privado, detente y dime el usuario de GitHub con el que me autenticé para que Cristian me invite.
- Si AWS falla por AccessDenied o keys, detente; no pruebes contraseñas de consola en la CLI.
- Idioma: español. Explica cada paso breve y valida con un comando.
- Al terminar, dame un checklist de qué quedó OK y qué falta (Docker/WSL es opcional en mi PC; el lab de routers está en el PC de Cristian o irá a EC2).

Tarea: ejecuta el setup de este computador ahora.
```

---

## Antes de que Constanza pegue el prompt (Cristian)

1. Confirmar que su usuario de GitHub tiene **write** en el repo (Settings → Collaborators). Si no, invitarla.
2. En IAM: usuario propio para ella **o** access keys de un usuario de infra (no las del chat). Ella corre `aws configure --profile cursor` en su máquina.
3. Entregarle el handoff: `05_Laboratorio/AWS_Handoff_R1_Constanza.md` (ya está en el repo; lo verá al clonar).
