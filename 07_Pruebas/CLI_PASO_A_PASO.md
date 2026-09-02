# NetEnforcer — Prueba por CLI (paso a paso)

Guía para probar **extract + diff** contra el lab canónico AWS (`netenforcer-lab`)
desde tu PC con PowerShell.

**Hosts monitoreados:** `r1`, `r2`, `r3`, `r4`, `sw1`, `fw1`  
**SoT:** `04_Source_of_Truth/frr/*.conf` y `04_Source_of_Truth/fw1/fw1.rules`

---

## 0. Requisitos (una sola vez)

### 0.1 Software

| Herramienta | Verificar | Si falta |
|-------------|-----------|----------|
| Python 3.11+ | `python --version` | [python.org](https://www.python.org/) |
| AWS CLI perfil `cursor` | `aws sts get-caller-identity --profile cursor` | Credenciales IAM del proyecto |
| venv del proyecto | carpeta `03_Codigo_Fuente/venv` | Paso 0.2 |

### 0.2 Instalar el CLI `netenforcer`

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
netenforcer --help
```

Debe listar comandos `extract` y `diff`.

### 0.3 EC2 de lab

- **Instancia:** `netenforcer-lab` → `i-074bb42f940068d89`
- **Región:** `us-east-1`
- Puede estar apagada; el script la enciende solo.

> **Importante:** `netenforcer extract` **desde el PC no alcanza AWS** (Docker local no
> ve los contenedores de la EC2). El extract contra AWS va por **SSM** (scripts de
> `07_Pruebas/`). El **diff** sí corre en tu PC con el CLI.

---

## 1. Prueba rápida (un comando)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
Set-ExecutionPolicy -Scope Process Bypass -Force
.\probar-cli.ps1
```

Hace todo: encender EC2 → salud del lab → extract vía SSM → `netenforcer diff --all`.

**Éxito esperado:**

```
PRUEBA OK: lab AWS vivo y sin drift vs SoT.
...
INFO     r1: sin drift ...
INFO     fw1: sin drift ...
```

---

## 2. Paso a paso manual (entender cada fase)

### Paso 1 — Encender la EC2 y esperar SSM

```powershell
aws ec2 start-instances --profile cursor --region us-east-1 --instance-ids i-074bb42f940068d89
aws ec2 wait instance-running --profile cursor --region us-east-1 --instance-ids i-074bb42f940068d89
aws ssm describe-instance-information --profile cursor --region us-east-1 `
  --filters "Key=InstanceIds,Values=i-074bb42f940068d89" `
  --query "InstanceInformationList[0].PingStatus" --output text
```

Debe responder `Online` (puede tardar 1–2 min tras el start).

### Paso 2 — Extract + diff automático (recomendado)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
.\probar-r2-aws.ps1
```

Esto guarda extracts en:

```
03_Codigo_Fuente/extracted_configs/
  r1_20260902T013042Z_aws.txt
  r2_...
  ...
  fw1_...
```

### Paso 3 — Solo diff (si ya tienes extracts recientes)

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
.\probar-cli.ps1 -SoloDiff
```

Equivalente manual:

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\Activate.ps1
netenforcer diff --all
```

| Código salida | Significado |
|---------------|-------------|
| `0` | Sin drift en todos los hosts con SoT + extract |
| `1` | Hay drift o error |

### Paso 4 — Diff de un solo host

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
.\probar-cli.ps1 -HostName r1
.\probar-cli.ps1 -HostName fw1
```

O manual:

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\netenforcer.exe diff --host r1
.\venv\Scripts\netenforcer.exe diff --host fw1
```

### Paso 5 — Apagar la EC2 (ahorro créditos)

```powershell
aws ec2 stop-instances --profile cursor --region us-east-1 --instance-ids i-074bb42f940068d89
```

---

## 3. Comandos CLI de referencia

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\Activate.ps1

# Ayuda
netenforcer --help
netenforcer diff --help

# Diff todos (r1-r4, sw1, fw1) — requiere extracts en extracted_configs/
netenforcer diff --all

# Diff uno
netenforcer diff --host fw1

# Extract local (solo si Docker Desktop tiene el lab clab en TU PC)
netenforcer extract --host r1
netenforcer extract --all
```

---

## 4. Acceso autenticado a routers (RADIUS + syslog)

Para pruebas de **quién cambió qué**, usa siempre el script con usuario/contraseña.
**No** entres con `docker exec … vtysh` directo (no queda registro en syslog).

### Credenciales del lab

| Usuario | Password |
|---------|----------|
| `operador1` | `LabOp1!` |
| `operador2` | `LabOp2!` |

Equipos con login AAA: **`r1`** y **`r2`** (por ahora).

### Paso A — Conectar a la EC2 desde tu PC

```powershell
aws ssm start-session --profile cursor --region us-east-1 --target i-074bb42f940068d89
```

Si pide plugin: `winget install Amazon.SessionManagerPlugin`

En la EC2 (prompt Linux):

```bash
bash
```

### Paso B — Entrar a un router con usuario RADIUS

```bash
sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1
```

Te pedirá:

```
Usuario RADIUS: operador1
Password:        (escribe LabOp1! — no se ve al tipear)
```

Si RADIUS acepta verás:

```
Access-Accept — usuario=operador1 host=r1 (...)
Abriendo vtysh en r1. Salir con 'exit'.
```

Ya estás dentro de **vtysh** en r1.

### Paso C — Hacer un cambio de prueba (drift)

Dentro de vtysh:

```
configure terminal
interface eth2
 description CAMBIO-OPERADOR1-PRUEBA
exit
end
write memory
exit
```

Al salir de vtysh se registra en **syslog** (`device-config`).

### Paso D — Ver el registro (quién / cuándo)

En la misma sesión EC2:

```bash
sudo docker exec clab-netenforcer-dev-syslog grep -E 'device-auth|device-config' /var/log/messages | tail -15
```

### Paso E — Ver el drift en tu PC

Sal de SSM (`exit`) y en PowerShell:

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
.\probar-cli.ps1
```

Debe mostrar `r1: DRIFT` con la línea `description CAMBIO-OPERADOR1-PRUEBA`.

### Paso F — Revertir el cambio

Vuelve a SSM y entra de nuevo (con el mismo u otro operador):

```bash
sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1
```

En vtysh:

```
configure terminal
interface eth2
 no description
end
write memory
exit
```

### Atajos útiles

Solo validar usuario/password (sin abrir vtysh):

```bash
NE_USER=operador1 NE_PASS='LabOp1!' sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --check
```

Cambio no interactivo (script/demo):

```bash
NE_USER=operador1 NE_PASS='LabOp1!' sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --exec \
  'configure terminal' 'interface eth2' 'description DRIFT-AAA' 'end' 'write memory'
```

Entrar a **r2**:

```bash
sudo /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r2
```

### 4.1 Informe drift + atribución (quién/cuándo)

Después de un cambio autenticado (sección anterior), corre **un solo comando** en tu PC:

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
.\probar-atribucion.ps1
```

Hace en orden:

1. Extract SSM + diff (`probar-r2-aws.ps1`)
2. Descarga syslog del contenedor `clab-netenforcer-dev-syslog`
3. `netenforcer informe` — muestra líneas con drift **y** usuario/timestamp del syslog

Si ya tienes extracts y syslog local:

```powershell
.\probar-atribucion.ps1 -SoloInforme
```

Solo un host:

```powershell
.\probar-atribucion.ps1 -HostName r1
```

Salida JSON: `07_Pruebas/atribucion/ultimo-informe.json`

CLI directo (syslog ya descargado):

```powershell
cd ..\03_Codigo_Fuente
netenforcer informe --syslog-file ..\07_Pruebas\atribucion\_syslog-last.txt
```

---

## 5. Probar drift sin AAA (solo técnico, sin atribución)

### 5.1 Drift en router FRR (r1) — acceso directo

Solo para debug. **No uses esto en demo de atribución.**

```bash
sudo docker exec clab-netenforcer-dev-r1 vtysh -c "configure terminal" \
  -c "interface eth2" -c "description PRUEBA-DRIFT-CLI" -c "end"
```

En tu PC:

```powershell
.\probar-cli.ps1
```

Debe mostrar `r1: DRIFT` con la línea `description PRUEBA-DRIFT-CLI`.

Revertir:

```bash
sudo docker exec clab-netenforcer-dev-r1 vtysh -c "configure terminal" \
  -c "interface eth2" -c "no description" -c "end"
```

### 5.2 Drift en firewall (fw1)

En la EC2:

```bash
sudo docker exec clab-netenforcer-dev-fw1 iptables -A FORWARD -j ACCEPT
```

Re-extraer y diff:

```powershell
.\probar-r2-aws.ps1
```

Debe marcar `fw1: DRIFT`. Reaplicar baseline:

```bash
sudo docker exec clab-netenforcer-dev-fw1 sh /tmp/fw1-baseline-rules.sh
# o: bash /opt/netenforcer/lab/fix-merged-lab-ec2.sh  (redeploy completo)
```

---

## 6. Si el lab falla tras stop/start de la EC2

Síntomas: OSPF sin vecinos, solo `eth0` en routers, ping falla.

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\05_Laboratorio\Scripts_Setup
python gen-ssm-upload-merged-lab.py
aws ssm send-command --profile cursor --region us-east-1 `
  --instance-ids i-074bb42f940068d89 `
  --document-name "AWS-RunShellScript" `
  --parameters file://ssm-upload-merged-lab.json

python gen-ssm-fix-merged-lab.py
aws ssm send-command --profile cursor --region us-east-1 `
  --instance-ids i-074bb42f940068d89 `
  --document-name "AWS-RunShellScript" `
  --parameters file://ssm-fix-merged-lab.json
```

Espera ~1 min y vuelve a `.\probar-cli.ps1`.

---

## 7. Archivos clave

| Qué | Dónde |
|-----|--------|
| SoT FRR | `04_Source_of_Truth/frr/r1.conf` … `sw1.conf` |
| SoT fw1 | `04_Source_of_Truth/fw1/fw1.rules` |
| Registro SoT | `03_Codigo_Fuente/src/netenforcer/config/sot_registry.py` |
| Inventario | `03_Codigo_Fuente/config/inventory/hosts.yaml` |
| Extracts | `03_Codigo_Fuente/extracted_configs/` (gitignored) |
| Script todo-en-uno | `07_Pruebas/probar-cli.ps1` |
| Script AWS completo | `07_Pruebas/probar-r2-aws.ps1` |
| Atribución (diff + syslog) | `07_Pruebas/probar-atribucion.ps1` |
| Motor atribución | `03_Codigo_Fuente/src/netenforcer/atribucion/correlate.py` |

---

## 8. Checklist antes de demo o reunión

- [ ] `aws sts get-caller-identity --profile cursor` → usuario `Cursor`
- [ ] `.\probar-cli.ps1` → **PRUEBA OK**
- [ ] Seis hosts sin drift: r1, r2, r3, r4, sw1, **fw1**
- [ ] Apagar EC2 si no la usas: `stop-instances` (paso 5)
