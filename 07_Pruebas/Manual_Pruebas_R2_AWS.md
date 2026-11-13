# Cómo probar el lab AWS (R2) — versión simple

Tienes **dos caminos**. El fácil es el A. El B es a mano, paso por paso.

---

## Camino A — Un solo comando (recomendado)

1. Abre **PowerShell**.
2. Copia **todo** este bloque y pégalo:

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\07_Pruebas
Set-ExecutionPolicy -Scope Process Bypass -Force
.\probar-r2-aws.ps1
```

3. Espera. Puede tardar 1–3 minutos.
4. Al final debe decir: **PRUEBA OK** y `sin drift` en r1, r2, r3, r4 y sw1.

Si dice **PRUEBA FALLIDA**, copia el texto rojo y pégalo en el chat.

Eso enciende la VM si hace falta, mira Docker/OSPF/ping, saca las configs y corre el diff en tu PC. **No uses** `netenforcer extract --all` contra AWS: eso solo sirve para el lab de Docker Desktop.

---

## Camino B — A mano (para entender qué hace)

Vas a tener **dos pantallas**:

| Dónde | Cómo se ve |
|-------|------------|
| **PC** | PowerShell, prompt tipo `PS C:\Users\tapia\...>` |
| **VM** | Se abre después del paso 2. Prompt tipo `sh-5.2$` o `ubuntu@ip-10-10-1-148:` |

Todo lo que diga **en el PC** se pega en PowerShell.  
Todo lo que diga **en la VM** se pega **después** de conectar.

---

### B1. En el PC — encender y conectar

Pega esto en PowerShell:

```powershell
aws ec2 start-instances --profile cursor --region us-east-1 --instance-ids i-074bb42f940068d89
aws ec2 wait instance-running --profile cursor --region us-east-1 --instance-ids i-074bb42f940068d89
aws ssm start-session --profile cursor --region us-east-1 --target i-074bb42f940068d89
```

**Qué esperar:** la ventana deja de ser PowerShell y aparece un prompt Linux.  
Si ves `sh-`, escribe `bash` y Enter.

Si `start-session` dice **SessionManagerPlugin is not found**, instala el plugin (una vez) en PowerShell:

```powershell
winget install --id Amazon.SessionManagerPlugin -e --accept-package-agreements --accept-source-agreements
```

Cierra PowerShell, ábrelo de nuevo, y vuelve a `aws ssm start-session ...`.
Sin ese plugin la sesión interactiva no existe; `aws ssm send-command` (el script de prueba) sí funciona.

---

### B2. En la VM — ¿hay 7 contenedores?

```bash
docker ps --format '{{.Names}} {{.Status}}'
```

**Bien:** 12 líneas `Up` (5 FRR + sw1 + 2 hosts + 4 AAA: fw1, radius, syslog, host-aaa).  
También puede aparecer `gns3-server` (opcional, no es parte del Laboratorio Productivo (PRD)).  
**Mal:** menos de 5 nodos FRR `Up` → redeploy/fix (ver `README_DIFF_LAB_AWS.md`).  
**Prohibido:** `docker restart` en nodos FRR.

Si el nombre no es `clab-netenforcer-dev-r1` sino otro (cópialo de `docker ps`) y úsalo en los comandos de abajo.

---

### B3. En la VM — red (OSPF y ping)

Pega **de a uno** y mira el resultado:

```bash
docker exec clab-netenforcer-dev-r1 ip -br addr
```

**Bien:** ves `10.1.12.1`, `10.1.13.1` y `10.1.14.1`.

```bash
docker exec clab-netenforcer-dev-r1 vtysh -c 'show ip ospf neighbor'
```

**Bien:** dos vecinos en estado `Full`, IDs `2.2.2.2` y `3.3.3.3`.  
(Los avisos de `vtysh.conf` no importan.)

```bash
docker exec clab-netenforcer-dev-host1 ping -c 2 -W 2 10.1.13.1
```

**Bien:** `2 packets received` y `0% packet loss`.

---

### B4. En la VM — sacar la config de r1 (ejemplo)

```bash
docker exec clab-netenforcer-dev-r1 vtysh -c 'show running-config'
```

**Bien:** texto que empieza con `Building configuration` / `hostname r1` y más abajo `router ospf`.

Repite cambiando `r1` por `r2`, `r3`, `r4`, `sw1`.

Para el diff en el PC: selecciona **todo** ese texto, cópialo, y en el PC crea un archivo de texto en:

`C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente\extracted_configs\`

Nombre **exacto** (cambia r1 por cada equipo):

- `r1_manual.txt`
- `r2_manual.txt`
- `r3_manual.txt`
- `r4_manual.txt`
- `sw1_manual.txt`

Guarda como UTF-8. No pongas el texto de r2 dentro del archivo de r1.

---

### B5. En el PC — comparar con la SoT

**Cierra** la sesión de la VM (`exit`) o abre **otra** ventana de PowerShell (deja la VM abierta si quieres).

```powershell
cd C:\Users\tapia\Documentos\NetEnforcer_Capstone\03_Codigo_Fuente
.\venv\Scripts\activate
netenforcer diff --all
```

**Bien:** cinco líneas `sin drift` y no aparece error en rojo.  
**Drift:** salen líneas “de más en el equipo” o “falta en el equipo”. Eso significa que la red no coincide con Git.

---

### B6. En el PC — apagar la VM (cuando termines)

```powershell
aws ec2 stop-instances --profile cursor --region us-east-1 --instance-ids i-074bb42f940068d89
```

Espera a que diga `stopping` / `stopped`. **No** uses terminate.

---

## Lo que NO debes hacer

| No hagas esto | Por qué |
|---------------|---------|
| `netenforcer extract --all` para probar AWS | Eso habla con Docker de tu Windows, no con la EC2 |
| `docker restart clab-...-r1` | Se cortan los cables entre routers |
| Dejar la VM encendida de noche | Se gastan los créditos AWS |

---

## Si te trabas

1. ¿Estás en PowerShell (PC) o ya dentro de la VM? Los comandos `aws ...` son **solo PC**. Los `docker exec` son **solo VM**.
2. ¿`aws` dice que no existe el perfil `cursor`? Avísame.
3. ¿`.\venv\Scripts\activate` dice que no existe? Avísame (hay que crear el entorno).
4. Camino A (`probar-r2-aws.ps1`) evita copiar configs a mano.
