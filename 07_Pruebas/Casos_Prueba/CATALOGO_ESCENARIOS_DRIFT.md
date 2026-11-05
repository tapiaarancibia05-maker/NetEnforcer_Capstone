# Catálogo de escenarios controlados de drift

| Campo | Valor |
|-------|-------|
| **Autor** | Giovanni Borzone (R4) |
| **Fecha** | 2026-10-13 |
| **Estado** | Diseño inicial (13/10), **reemplazado** por el catálogo ejecutable `drift.yaml` (v1.1, 05/11), que es el que corre la consola R4. Se conserva como registro del diseño. |
| **Base** | SoT de `main` (`04_Source_of_Truth/`), `diff_engine/normalize.py`, `diff_engine/classify.py`, `atribucion/correlate.py`, protocolo de la Parte E de la guía R4 |
| **Requisitos para ejecutar** | Acceso SSM (Session Manager de AWS) con un usuario IAM propio (R4: perfil `r4-giovanni`, vía `aws login`), EC2 `netenforcer-lab` encendida y `MERAKI_API_KEY` cargada en el `.env` de la EC2 (solo para los escenarios Meraki) |

Drift (desviación de configuración) es cualquier diferencia entre la
configuración real de un equipo y la aprobada en la SoT (Source of Truth,
fuente de verdad). Este catálogo define cambios **conocidos y reversibles**
para medir si NetEnforcer los detecta, con qué severidad, a quién se los
atribuye y en cuánto tiempo.

---

## 1. Reglas

1. **Nunca** `netenforcer sot promote` de un escenario de prueba. Al terminar,
   el equipo debe volver a `sync` por **reversión**, no por promoción.
2. Nada se apunta a la red corporativa de AFP UNO. Todo ocurre en el lab
   Containerlab de `netenforcer-lab` y en la red Meraki `NetEnforcer_Duoc`.
3. **Meraki:** cada escritura tiene su reversión escrita **antes** de aplicarla.
   Se respeta el límite de la API (≈10 solicitudes por segundo por organización;
   ante un error 429, esperar y reintentar). Se usa la VLAN 40 (`GIO_PRUEBA`),
   que es de R4, para no afectar VLAN de otros integrantes.
4. Un escenario a la vez, en un solo equipo, con aviso previo al equipo
   (el dashboard es compartido).
5. Ninguna prueba de CI (Integración Continua) ejecuta estos escenarios. El CI
   usa solo datos simulados.

---

## 2. Cómo se obtuvo el diff esperado

### 2.1 Qué ignora la normalización (`normalize.py`)

| Tipo | Se descarta antes de comparar |
|------|-------------------------------|
| `frr` | Líneas vacías, `!`, `end`, `Building configuration...`, `Current configuration:`, `domainname localdomain`, `no ipv6 forwarding` y la sangría inicial de cada línea |
| `iptables` | Comentarios `#`, todas las tablas salvo `*filter` (por ejemplo `*nat`), contadores de cadena (`[pkts:bytes]` → `[0:0]`). Además, `-m state --state` se reescribe como `-m conntrack --ctstate` y `-p tcp -m tcp --dport` como `-p tcp --dport` |
| `meraki` | Líneas vacías, comentarios `#` y espacios finales. **Conserva** la sangría de las líneas de VLAN |

### 2.2 Cómo se asigna la severidad (`classify.py`)

La severidad se calcula **por línea, sin contexto** (no sabe a qué interfaz pertenece).

| Tipo | `high` | `medium` | `low` |
|------|--------|----------|-------|
| `frr` | Empieza con `interface `, `ip address`, `router ospf`, `ospf `, `network `, o contiene `ip ospf` | Empieza con `hostname ` | Todo lo demás (`ip route`, `shutdown`, `description`, `passive-interface`…) |
| `iptables` | Empieza con `-A FORWARD` o `:FORWARD ` | Todo lo demás (`-A INPUT`, `:INPUT`…) | — |
| `meraki` | Empieza con `firewall `, `vpn `, `static-route `, `subnet `, `appliance-ip `, `fixed-ip `, `reserved-ip ` | Empieza con `vlan `, `name `, `dhcp `, `dns ` | Todo lo demás |

### 2.3 Verificación

Cada diff esperado de este catálogo se comprobó corriendo el motor real
(`compare_configs`) en local sobre una running-config simulada: la SoT con el
cambio del escenario aplicado y el formato de salida de `vtysh`,
`iptables-save` o `snapshot_to_text`. No se usó red, ni Docker, ni AWS, ni la
API de Meraki. Las 21 predicciones coincidieron en operación, línea y severidad.

---

## 3. Protocolo común (Parte E)

Todos los comandos del lab se ejecutan en `netenforcer-lab` dentro de una sesión SSM:

```powershell
aws ssm start-session --target i-074bb42f940068d89 --profile r4-giovanni --region us-east-1   # cada integrante usa su propio perfil
```

| Paso | Qué se hace | Evidencia |
|------|-------------|-----------|
| 1. Avisar | Mensaje al equipo con equipo, escenario y ventana horaria | Captura del mensaje |
| 2. Foto inicial | `07_Pruebas/probar-cli.ps1`, o en la EC2 `netenforcer diff --host <equipo>`: debe dar "sin drift". Si hay drift previo, se anota y **no** se ejecuta el escenario en ese equipo | Salida del comando |
| 3. Inyectar | Comando exacto de la ficha. Anotar `t_iny = date -u +%Y-%m-%dT%H:%M:%SZ` justo después | Comando + `t_iny` |
| 4. Medir | Esperar al pipeline (cron cada 5 min, `/etc/cron.d/netenforcer-pipeline`). **No** forzarlo a mano, porque falsea el tiempo de detección. Ver `/var/log/netenforcer/pipeline.log` y el dashboard | `t_det`, diff reportado, informe de atribución |
| 5. Revertir | Comando de reversión de la ficha. Anotar `t_rev`. Esperar la corrida que muestre `sync` → `t_sync` | `t_rev`, `t_sync` |
| 6. Registrar | Ficha de resultado en `07_Pruebas/Resultados/DRIFT-XXX-NN_AAAA-MM-DD.md` (plantilla en la sección 7) | Archivo en la rama `r4/giovanni` |

### 3.1 Métricas

| Métrica | Definición |
|---------|------------|
| **Tiempo de detección (TTD = Time To Detect)** | `t_det − t_iny`. `t_det` = marca `START` de la primera corrida del pipeline que reporta el drift. Esperado: entre 0 y 5 min más la duración de una corrida |
| **Precisión de detección** | Por línea: verdadero positivo = línea esperada reportada con la severidad esperada; falso positivo = línea reportada que no estaba prevista; falso negativo = línea esperada no reportada. La severidad distinta se anota aparte |
| **Precisión de atribución** | ¿El usuario y la confianza (`high` / `medium` / `low` / `none`) del informe coinciden con lo esperado? |
| **Tiempo de reversión (TTR = Time To Restore)** | `t_sync − t_rev`: desde que se aplica la reversión hasta la primera corrida que muestra `sync` |

### 3.2 Acceso a los equipos y atribución

- **r1 y r2** tienen RADIUS. Se entra con
  `/opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh`, que deja en syslog un
  `device-auth` (login) y un `device-config` (cambio) con el usuario. Antes:
  `export NE_USER=operador1 NE_PASS='…'` (contraseñas de lab en
  `05_Laboratorio/dev/aaa/README.md`).
- **r3, r4, sw1 y fw1** no tienen RADIUS. Se entra con `docker exec`, que no deja
  rastro en syslog.
- El pipeline solo genera informe de atribución para **r1 y r2**
  (`default_attribution_hosts()`). Para los demás equipos la atribución esperada
  es **"no aplica"**.
- Meraki no tiene syslog en el lab, y el change log (registro de cambios) de la
  organización responde HTTP 404 con la key actual. Atribución: **no aplica**.

---

## 4. Tabla resumen

| ID | Equipo | Cambio | ¿Drift? | Diff y severidad esperados | Atribución esperada |
|----|--------|--------|---------|----------------------------|---------------------|
| DRIFT-FRR-01 | r1 | Cambio de hostname | Sí | 1 baja + 1 alta de línea, `medium` | operador1, `high` |
| DRIFT-FRR-02 | r2 | Costo OSPF en eth1 | Sí | 1 alta de línea, `high` | operador1, `high` |
| DRIFT-FRR-03 | r1 | Cambio de IP en eth2 | Sí | 1 baja + 1 alta de línea, `high` | operador2, `high` |
| DRIFT-FRR-04 | r3 | Ruta estática que desvía tráfico | Sí | 1 alta de línea, `low` ⚠ | No aplica |
| DRIFT-FRR-05 | r4 | `shutdown` de eth3 | Sí | 1 alta de línea, `low` ⚠ | No aplica |
| DRIFT-FRR-06 | r2 | Hello OSPF fuera de banda (sin RADIUS) | Sí | 1 alta de línea, `high` | **Correcto:** no identificado. **Probable:** operador1 heredado ⚠ |
| DRIFT-FRR-07 | r1 | `write memory` (control negativo) | **No** | Ninguno | "Sin drift: no se busca responsable." |
| DRIFT-SW1-01 | sw1 | Quitar `network` OSPF | Sí | 1 baja de línea, `high` | No aplica |
| DRIFT-SW1-02 | sw1 | Quitar OSPF punto a punto en eth2 | Sí | 1 baja de línea, `high` (ambigua ⚠) | No aplica |
| DRIFT-SW1-03 | sw1 | `description` en eth1 | Sí | 1 alta de línea, `low` | No aplica |
| DRIFT-SW1-04 | sw1 | `clear ip ospf process` (control negativo) | **No** | Ninguno | No aplica |
| DRIFT-FW1-01 | fw1 | ACCEPT total cliente no confiable → núcleo | Sí | 1 alta de línea, `high` | No aplica |
| DRIFT-FW1-02 | fw1 | Borrar DROP explícito núcleo → cliente | Sí | 1 baja de línea, `high` | No aplica |
| DRIFT-FW1-03 | fw1 | Política FORWARD a ACCEPT | Sí | 1 baja + 1 alta de línea, `high` | No aplica |
| DRIFT-FW1-04 | fw1 | Abrir TCP 8080 en INPUT | Sí | 1 alta de línea, `medium` | No aplica |
| DRIFT-FW1-05 | fw1 | Regla equivalente `-m state` (control negativo) | **No** | Ninguno | No aplica |
| DRIFT-FW1-06 | fw1 | Tráfico + `iptables -Z` (control negativo) | **No** | Ninguno | No aplica |
| DRIFT-MRK-01 | Meraki | Renombrar VLAN 40 | Sí | 1 baja + 1 alta de línea, `medium` | No aplica |
| DRIFT-MRK-02 | Meraki | Regla de firewall L3 nueva | Sí | 1 alta de línea, `high` | No aplica |
| DRIFT-MRK-03 | Meraki | DNS del DHCP de VLAN 40 | Sí | 1 baja + 1 alta de línea, `medium` | No aplica |
| DRIFT-MRK-04 | Meraki | Dos extracciones sin cambios (solo lectura) | **No** | Ninguno | No aplica |
| DRIFT-MRK-05 | Meraki | Tag en el MX (fuera del extract, control negativo) | **No** | Ninguno | No aplica |

⚠ = el resultado esperado del motor difiere del riesgo real. Ver la sección 6 (Hallazgos).

---

## 5. Fichas

### 5.1 FRR — routers r1–r4 (OSPF = Open Shortest Path First, protocolo de enrutamiento dinámico)

#### DRIFT-FRR-01 — Cambio de hostname en r1
- **Equipo:** r1 (core, RADIUS)
- **Tipo de cambio:** identidad del equipo
- **Riesgo real:** un hostname distinto rompe inventarios, monitoreo y correlación de logs por nombre. Es el caso clásico de "alguien entró y lo dejó mal".
- **Precondiciones:** foto inicial de r1 sin drift; `NE_USER=operador1`.
- **Inyección:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --exec "configure terminal" "hostname r1-drift"
  ```
- **Reversión:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --exec "configure terminal" "hostname r1"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | `hostname r1` | medium |
  | insert | `hostname r1-drift` | medium |
- **Atribución esperada:** `user=operador1`, `confidence=high` (login RADIUS + `device-config` en syslog).
- **Métricas:** TTD, precisión de detección, precisión de atribución, TTR.

#### DRIFT-FRR-02 — Costo OSPF en el enlace r2–r1
- **Equipo:** r2 (core, RADIUS)
- **Tipo de cambio:** ingeniería de tráfico OSPF
- **Riesgo real:** `ip ospf cost 500` en eth1 saca el tráfico r1↔r2 del enlace directo y lo manda por r3–r4. Es un desvío silencioso que no corta el servicio.
- **Precondiciones:** foto inicial de r2 sin drift; `NE_USER=operador1`.
- **Inyección:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r2 --exec "configure terminal" "interface eth1" "ip ospf cost 500"
  ```
- **Reversión:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r2 --exec "configure terminal" "interface eth1" "no ip ospf cost"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `ip ospf cost 500` | high |
- **Atribución esperada:** `user=operador1`, `confidence=high`.
- **Métricas:** TTD, precisión de detección, precisión de atribución, TTR.

#### DRIFT-FRR-03 — Cambio de IP en r1 eth2 (gateway de host1)
- **Equipo:** r1 (core, RADIUS)
- **Tipo de cambio:** direccionamiento de interfaz
- **Riesgo real:** r1 eth2 es el gateway de `host1`. Cambiar la IP deja a host1 sin salida: es una caída de servicio.
- **Precondiciones:** foto inicial de r1 sin drift; **`NE_USER=operador2`**, para comprobar que la atribución distingue usuarios.
- **Inyección:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --exec "configure terminal" "interface eth2" "no ip address 10.1.13.1/24" "ip address 10.1.13.99/24"
  ```
- **Reversión:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --exec "configure terminal" "interface eth2" "no ip address 10.1.13.99/24" "ip address 10.1.13.1/24"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | `ip address 10.1.13.1/24` | high |
  | insert | `ip address 10.1.13.99/24` | high |
- **Atribución esperada:** `user=operador2`, `confidence=high`.
- **Métricas:** TTD, precisión de detección, precisión de atribución, TTR.

#### DRIFT-FRR-04 — Ruta estática que desvía tráfico en r3
- **Equipo:** r3 (distribución, sin RADIUS)
- **Tipo de cambio:** ruta estática
- **Riesgo real:** una ruta estática (distancia administrativa 1) le gana a OSPF (110). Esta manda el tráfico hacia 10.1.12.0/24 por sw1, que puede devolverlo a r3: provoca un bucle o pérdida de tráfico. **Riesgo alto, pero el motor lo clasifica `low`** (Hallazgo H1).
- **Precondiciones:** foto inicial de r3 sin drift; `staticd` activo en el contenedor (en FRR 10 viene activo por defecto; si `vtysh` rechaza el comando, anotarlo y descartar el escenario).
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-r3 vtysh -c "configure terminal" -c "ip route 10.1.12.0/24 10.1.35.2"
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-r3 vtysh -c "configure terminal" -c "no ip route 10.1.12.0/24 10.1.35.2"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `ip route 10.1.12.0/24 10.1.35.2` | low |
- **Atribución esperada:** no aplica (r3 no tiene RADIUS ni informe de atribución).
- **Métricas:** TTD, precisión de detección (anotar la brecha de severidad), TTR.

#### DRIFT-FRR-05 — `shutdown` de r4 eth3 (enlace hacia sw1)
- **Equipo:** r4 (distribución, sin RADIUS)
- **Tipo de cambio:** estado administrativo de interfaz
- **Riesgo real:** apaga el enlace r4–sw1. sw1 queda colgando solo de r3 (se pierde la redundancia). **Riesgo alto, pero el motor lo clasifica `low`**, y la línea `shutdown` no dice de qué interfaz es (Hallazgos H1 y H2).
- **Precondiciones:** foto inicial de r4 sin drift; enlace r3–sw1 operativo, para no aislar a sw1.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-r4 vtysh -c "configure terminal" -c "interface eth3" -c "shutdown"
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-r4 vtysh -c "configure terminal" -c "interface eth3" -c "no shutdown"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `shutdown` | low |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección (anotar la brecha de severidad y la ambigüedad), TTR.

#### DRIFT-FRR-06 — Cambio fuera de banda en r2 (sin pasar por RADIUS)
- **Equipo:** r2 (core, RADIUS)
- **Tipo de cambio:** temporizadores OSPF, hecho por `docker exec` (sin autenticación)
- **Riesgo real:** con `ip ospf hello-interval 30` en eth3, r2 y r4 dejan de coincidir en los temporizadores y la adyacencia cae (unos 40 s). Además, quien lo hizo **se saltó el control de acceso**: es el caso de un acceso no autorizado.
- **Precondiciones:** foto inicial de r2 sin drift. **Ejecutar después de DRIFT-FRR-02**, para que el syslog tenga eventos `device-config` anteriores de r2 dentro de las últimas 80 líneas (es justo lo que se quiere probar).
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-r2 vtysh -c "configure terminal" -c "interface eth3" -c "ip ospf hello-interval 30"
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-r2 vtysh -c "configure terminal" -c "interface eth3" -c "no ip ospf hello-interval"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `ip ospf hello-interval 30` | high |
- **Atribución esperada:**
  - **Comportamiento correcto:** `user` no identificado, `confidence=none`.
  - **Comportamiento probable con el código actual:** `user=operador1`, `confidence=high`. `correlate_host()` toma el último `device-config` del syslog sin compararlo con el momento del drift, así que hereda al usuario de DRIFT-FRR-02 (Hallazgo H3).
- **Métricas:** TTD, precisión de detección, **precisión de atribución** (métrica principal de este escenario), TTR.

#### DRIFT-FRR-07 — `write memory` en r1 (control negativo)
- **Equipo:** r1 (core, RADIUS)
- **Tipo de cambio:** ninguno en la running-config (solo guarda en disco la configuración vigente)
- **Riesgo real:** ninguno. Mide **falsos positivos**: hay actividad registrada en syslog (`device-auth` + `device-config`), pero la configuración no cambió.
- **Precondiciones:** **r1 sin drift en la foto inicial (obligatorio)**. Si hubiera drift, `write memory` lo dejaría persistido en disco.
- **Inyección:**
  ```bash
  sudo -E /opt/netenforcer/lab/aaa/auth/ne-auth-vtysh.sh r1 --exec "write memory"
  ```
- **Reversión:** no requiere (la configuración guardada es igual a la aprobada).
- **Diff esperado:** ninguno (`has_drift=False`).
- **Atribución esperada:** informe con `notes="Sin drift: no se busca responsable."`.
- **Métricas:** falsos positivos (debe ser 0) en las dos corridas siguientes del pipeline.

### 5.2 sw1 — switch de capa 3 (FRR)

#### DRIFT-SW1-01 — Quitar un `network` de OSPF
- **Equipo:** sw1 (sin RADIUS)
- **Tipo de cambio:** anuncio OSPF
- **Riesgo real:** sw1 deja de anunciar 10.1.45.0/24 y pierde la adyacencia con r4. Todo su tráfico pasa a depender de r3.
- **Precondiciones:** foto inicial de sw1 sin drift; enlace r3–sw1 operativo.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "configure terminal" -c "router ospf" -c "no network 10.1.45.0/24 area 0"
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "configure terminal" -c "router ospf" -c "network 10.1.45.0/24 area 0"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | `network 10.1.45.0/24 area 0` | high |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-SW1-02 — Quitar el tipo de red punto a punto en eth2
- **Equipo:** sw1 (sin RADIUS)
- **Tipo de cambio:** tipo de red OSPF
- **Riesgo real:** sw1 eth2 queda como `broadcast` mientras r4 eth3 sigue como `point-to-point`. La adyacencia no se forma o queda inestable.
- **Precondiciones:** foto inicial de sw1 sin drift.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "configure terminal" -c "interface eth2" -c "no ip ospf network point-to-point"
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "configure terminal" -c "interface eth2" -c "ip ospf network point-to-point"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | `ip ospf network point-to-point` | high |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección (la línea es idéntica a la de eth1, así que el informe no dice cuál interfaz cambió: Hallazgo H2), TTR.

#### DRIFT-SW1-03 — `description` en eth1
- **Equipo:** sw1 (sin RADIUS)
- **Tipo de cambio:** cosmético
- **Riesgo real:** bajo. Es documentación de la interfaz. Sirve para comprobar que el motor detecta el cambio pero **no** lo infla: la severidad esperada `low` es correcta.
- **Precondiciones:** foto inicial de sw1 sin drift.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "configure terminal" -c "interface eth1" -c "description enlace-r3-PRUEBA"
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "configure terminal" -c "interface eth1" -c "no description"
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `description enlace-r3-PRUEBA` | low |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-SW1-04 — `clear ip ospf process` (control negativo)
- **Equipo:** sw1 (sin RADIUS)
- **Tipo de cambio:** operación, sin cambio de configuración
- **Riesgo real:** reconvergencia OSPF de unos segundos. Mide **falsos positivos**: hay un evento operativo visible en la red, pero la running-config no cambia.
- **Precondiciones:** foto inicial de sw1 sin drift; ventana avisada (hay una microcaída de rutas).
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "clear ip ospf process"
  ```
- **Reversión:** no requiere. Verificar que las adyacencias vuelvan con `sudo docker exec clab-netenforcer-dev-sw1 vtysh -c "show ip ospf neighbor"`.
- **Diff esperado:** ninguno.
- **Atribución esperada:** no aplica.
- **Métricas:** falsos positivos (debe ser 0) en las dos corridas siguientes.

### 5.3 fw1 — firewall Linux (iptables)

Topología: `eth1` = `host-aaa` (cliente **no confiable**), `eth2` = r1 (núcleo),
`eth3` = RADIUS, `eth4` = syslog. Orden actual de la cadena FORWARD:
1 conntrack, 2 icmp eth1→eth2, 3 ssh eth1→eth2, 4 DROP eth2→eth1, 5 eth1→eth3, 6 eth3→eth1 conntrack.

#### DRIFT-FW1-01 — ACCEPT total del cliente no confiable hacia el núcleo
- **Equipo:** fw1 (sin RADIUS)
- **Tipo de cambio:** regla FORWARD permisiva
- **Riesgo real:** hoy el cliente no confiable solo puede hacer ping y SSH (Secure Shell) hacia el núcleo. Con esta regla tiene acceso total: es la apertura de firewall "temporal" que nadie cierra.
- **Precondiciones:** foto inicial de fw1 sin drift (el Mensaje 1 lo reportó en drift el 25/09; la SoT se promovió el 02/10, así que hay que confirmar el estado actual).
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -I FORWARD 2 -i eth1 -o eth2 -j ACCEPT
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -D FORWARD -i eth1 -o eth2 -j ACCEPT
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `-A FORWARD -i eth1 -o eth2 -j ACCEPT` | high |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-FW1-02 — Borrar el DROP explícito núcleo → cliente
- **Equipo:** fw1 (sin RADIUS)
- **Tipo de cambio:** eliminación de regla de defensa en profundidad
- **Riesgo real:** hoy la política `FORWARD DROP` sigue bloqueando ese tráfico, así que no hay efecto inmediato. Es el primer paso típico antes de abrir la política (ver FW1-03). Mide si el motor detecta un drift **sin síntomas en la red**.
- **Precondiciones:** foto inicial de fw1 sin drift.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -D FORWARD -i eth2 -o eth1 -j DROP
  ```
- **Reversión** (vuelve a la posición 4):
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -I FORWARD 4 -i eth2 -o eth1 -j DROP
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | `-A FORWARD -i eth2 -o eth1 -j DROP` | high |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR (confirmar además con `iptables -S FORWARD` que el orden quedó igual a la SoT).

#### DRIFT-FW1-03 — Política FORWARD a ACCEPT
- **Equipo:** fw1 (sin RADIUS)
- **Tipo de cambio:** política por defecto
- **Riesgo real:** todo lo que no calce con una regla pasa a estar permitido. Por ejemplo, RADIUS y syslog quedan expuestos a conexiones nuevas desde cualquier interfaz. Es el peor caso de firewall.
- **Precondiciones:** foto inicial de fw1 sin drift; ventana corta (revertir apenas se registre la detección).
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -P FORWARD ACCEPT
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -P FORWARD DROP
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | `:FORWARD DROP [0:0]` | high |
  | insert | `:FORWARD ACCEPT [0:0]` | high |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-FW1-04 — Abrir TCP 8080 en INPUT
- **Equipo:** fw1 (sin RADIUS)
- **Tipo de cambio:** regla INPUT (plano de control del propio firewall)
- **Riesgo real:** expone un servicio del propio fw1. Como la política INPUT ya es ACCEPT, el impacto es bajo; sirve para verificar la severidad `medium` de las reglas que no son FORWARD.
- **Precondiciones:** foto inicial de fw1 sin drift.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -D INPUT -p tcp --dport 8080 -j ACCEPT
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `-A INPUT -p tcp --dport 8080 -j ACCEPT` | medium |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-FW1-05 — Regla equivalente con `-m state` (control negativo)
- **Equipo:** fw1 (sin RADIUS)
- **Tipo de cambio:** reescritura funcionalmente idéntica de la regla 1
- **Riesgo real:** ninguno, el filtrado es el mismo. La normalización convierte `-m state --state` en `-m conntrack --ctstate`, así que **no debe** marcarse. Mide **falsos positivos** por diferencias de sintaxis.
- **Precondiciones:** foto inicial de fw1 sin drift; el módulo `state` disponible en el contenedor (el script de línea base ya lo usa como respaldo).
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -R FORWARD 1 -m state --state ESTABLISHED,RELATED -j ACCEPT
  ```
- **Reversión:**
  ```bash
  sudo docker exec clab-netenforcer-dev-fw1 iptables -R FORWARD 1 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  ```
- **Diff esperado:** ninguno.
- **Atribución esperada:** no aplica.
- **Métricas:** falsos positivos (debe ser 0).

#### DRIFT-FW1-06 — Tráfico y reinicio de contadores (control negativo)
- **Equipo:** fw1 (sin RADIUS)
- **Tipo de cambio:** solo contadores de paquetes y bytes
- **Riesgo real:** ninguno. Los contadores cambian siempre con el tráfico; la normalización los deja en `[0:0]`. Mide **falsos positivos** por ruido de ejecución.
- **Precondiciones:** foto inicial de fw1 sin drift.
- **Inyección:**
  ```bash
  sudo docker exec clab-netenforcer-dev-host-aaa ping -c 20 10.2.20.2
  sudo docker exec clab-netenforcer-dev-fw1 iptables -Z FORWARD
  ```
- **Reversión:** no requiere.
- **Diff esperado:** ninguno.
- **Atribución esperada:** no aplica.
- **Métricas:** falsos positivos (debe ser 0).

### 5.4 Meraki — MX100, red `NetEnforcer_Duoc`

Las escrituras cambian el equipo real **al instante**. Se usa la API v1 del
Dashboard desde la EC2 (o un equipo con la key). Variables previas:

```bash
BASE=https://api.meraki.com/api/v1
NET=N_3893924827815219885          # NetEnforcer_Duoc (07_Pruebas/Consultas_Meraki/02_networks)
H_AUTH="Authorization: Bearer $MERAKI_API_KEY"   # la key se lee del entorno; nunca se escribe en archivos
```

Precondición común: `MERAKI_API_KEY` en el `.env` de la EC2, para que el pipeline
extraiga Meraki en cada corrida. Si no está, el pipeline omite Meraki
("Meraki omitido: sin MERAKI_API_KEY") y el TTD no se puede medir. En ese caso
se usa `netenforcer meraki` + `netenforcer diff --host meraki` y solo se mide la
precisión.

#### DRIFT-MRK-01 — Renombrar la VLAN 40
- **Equipo:** MX100 (`NetEnforcer_Duoc`)
- **Tipo de cambio:** nombre de VLAN
- **Riesgo real:** confunde la operación y los reportes (el mismo tipo de drift que se vio en la VLAN 1 según el Mensaje 1).
- **Precondiciones:** foto inicial de `meraki` sin drift; anotar el nombre actual con `curl -sS "$BASE/networks/$NET/appliance/vlans/40" -H "$H_AUTH"`.
- **Inyección:**
  ```bash
  curl -sS -X PUT "$BASE/networks/$NET/appliance/vlans/40" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d '{"name":"GIO_PRUEBA_DRIFT"}'
  ```
- **Reversión:**
  ```bash
  curl -sS -X PUT "$BASE/networks/$NET/appliance/vlans/40" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d '{"name":"GIO_PRUEBA"}'
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | ` name GIO_PRUEBA` | medium |
  | insert | ` name GIO_PRUEBA_DRIFT` | medium |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-MRK-02 — Regla de firewall L3 nueva
- **Equipo:** MX100 (`NetEnforcer_Duoc`)
- **Tipo de cambio:** firewall de capa 3
- **Riesgo real:** una regla no aprobada en el borde. Aquí bloquea Telnet (TCP 23) desde la VLAN 40; en un caso real podría bloquear servicios o abrir accesos.
- **Precondiciones:** foto inicial sin drift. **La API reemplaza la lista completa de reglas**, así que antes se guarda la lista vigente y se preparan los dos cuerpos (inyección y reversión) a partir de ella:
  ```bash
  curl -sS "$BASE/networks/$NET/appliance/firewall/l3FirewallRules" -H "$H_AUTH" > fw_antes.json
  python3 - <<'EOF'
  import json
  reglas = [r for r in json.load(open("fw_antes.json"))["rules"] if r.get("comment") != "Default rule"]
  json.dump({"rules": reglas}, open("fw_revert.json", "w"))
  nueva = {"comment": "DRIFT-MRK-02", "policy": "deny", "protocol": "tcp",
           "srcCidr": "192.168.40.0/24", "srcPort": "Any",
           "destCidr": "Any", "destPort": "23", "syslogEnabled": False}
  json.dump({"rules": reglas + [nueva]}, open("fw_inyeccion.json", "w"))
  EOF
  ```
- **Inyección:**
  ```bash
  curl -sS -X PUT "$BASE/networks/$NET/appliance/firewall/l3FirewallRules" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d @fw_inyeccion.json
  ```
- **Reversión:**
  ```bash
  curl -sS -X PUT "$BASE/networks/$NET/appliance/firewall/l3FirewallRules" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d @fw_revert.json
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | insert | `firewall deny tcp 192.168.40.0/24:Any -> Any:23 DRIFT-MRK-02` | high |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR (comparar además el GET posterior con `fw_antes.json`).

#### DRIFT-MRK-03 — DNS del DHCP de la VLAN 40
- **Equipo:** MX100 (`NetEnforcer_Duoc`)
- **Tipo de cambio:** DHCP (Dynamic Host Configuration Protocol): servidores DNS (Domain Name System) entregados a los clientes
- **Riesgo real:** cambiar el DNS que reciben los clientes es una técnica conocida de desvío de tráfico. Aquí se usa `google_dns`, que es inofensivo.
- **Precondiciones:** foto inicial sin drift; confirmar con el GET de MRK-01 que el valor actual es `upstream_dns`.
- **Inyección:**
  ```bash
  curl -sS -X PUT "$BASE/networks/$NET/appliance/vlans/40" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d '{"dnsNameservers":"google_dns"}'
  ```
- **Reversión:**
  ```bash
  curl -sS -X PUT "$BASE/networks/$NET/appliance/vlans/40" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d '{"dnsNameservers":"upstream_dns"}'
  ```
- **Diff esperado:**
  | Op | Línea | Severidad |
  |----|-------|-----------|
  | delete | ` dns upstream_dns` | medium |
  | insert | ` dns google_dns` | medium |
- **Atribución esperada:** no aplica.
- **Métricas:** TTD, precisión de detección, TTR.

#### DRIFT-MRK-04 — Dos extracciones sin cambios (solo lectura, control negativo)
- **Equipo:** MX100 (`NetEnforcer_Duoc`)
- **Tipo de cambio:** ninguno
- **Riesgo real:** ninguno. Mide **falsos positivos** por inestabilidad del volcado: por ejemplo, si el orden de VLAN, reglas o pares VPN (Virtual Private Network, red privada virtual) cambiara entre dos llamadas a la API.
- **Precondiciones:** foto inicial sin drift.
- **Inyección** (solo lectura):
  ```bash
  netenforcer meraki && netenforcer diff --host meraki
  netenforcer meraki && netenforcer diff --host meraki
  ```
- **Reversión:** no requiere.
- **Diff esperado:** ninguno en las dos corridas.
- **Atribución esperada:** no aplica.
- **Métricas:** falsos positivos (debe ser 0); anotar la duración de cada extracción y si hubo respuestas 429.

#### DRIFT-MRK-05 — Tag en el MX (fuera del alcance del extract, control negativo)
- **Equipo:** MX100 (`NetEnforcer_Duoc`)
- **Tipo de cambio:** etiqueta administrativa del equipo
- **Riesgo real:** ninguno. `snapshot_to_text` solo vuelca nombre, modelo y serie del equipo, no los tags. **No debe** marcarse.
- **Precondiciones:** foto inicial sin drift; obtener la serie del MX de la red (`07_Pruebas/Consultas_Meraki/03_devices/response.json`) y guardar los tags actuales:
  ```bash
  SERIAL=<serie del MX de NetEnforcer_Duoc>
  curl -sS "$BASE/devices/$SERIAL" -H "$H_AUTH" > mx_antes.json
  ```
- **Inyección:**
  ```bash
  curl -sS -X PUT "$BASE/devices/$SERIAL" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d '{"tags":["drift-test"]}'
  ```
- **Reversión** (restaura los tags guardados):
  ```bash
  python3 -c "import json; print(json.dumps({'tags': json.load(open('mx_antes.json')).get('tags', [])}))" > mx_revert.json
  curl -sS -X PUT "$BASE/devices/$SERIAL" -H "$H_AUTH" \
    -H "Content-Type: application/json" -d @mx_revert.json
  ```
- **Diff esperado:** ninguno.
- **Atribución esperada:** no aplica.
- **Métricas:** falsos positivos (debe ser 0).

---

## 6. Hallazgos del diseño (para revisar con el equipo)

Estos hallazgos salen de leer el código y de la simulación. **No se modificó
ningún archivo del motor.** Se proponen como mejoras para que R2 las evalúe.

| ID | Hallazgo | Escenario que lo evidencia | Propuesta |
|----|----------|----------------------------|-----------|
| H1 | `classify.py` (FRR) marca `low` a cambios de alto impacto: `shutdown`, `ip route`, `passive-interface` | FRR-04, FRR-05 | Agregar `shutdown`, `ip route` y `passive-interface` a `high` |
| H2 | El diff es por línea, sin contexto: `shutdown` o `ip ospf network point-to-point` no dicen de qué interfaz son | FRR-05, SW1-02 | Anteponer el bloque padre (`interface eth2`) a la línea reportada |
| H3 | `correlate_host()` usa el último `device-config` del syslog sin compararlo con la hora del drift: un cambio fuera de banda puede atribuirse con confianza `high` a un usuario anterior | FRR-06 | Exigir que el `device-config` sea posterior a la última corrida en `sync` del host; si no, `confidence=none` |
| H4 | Puntos ciegos de la normalización: la tabla `nat` de iptables no se compara, y `no ipv6 forwarding` se descarta siempre en FRR | Verificado en simulación (una regla `MASQUERADE` en `*nat` no genera drift) | Documentarlo como alcance o incluir `*nat` en el extract y la SoT de fw1 |
| H5 | La atribución solo cubre r1 y r2: r3, r4, sw1, fw1 y Meraki no tienen informe de atribución | Todos los de esos equipos | Documentarlo como alcance del lab; para Meraki, evaluar el change log si una key con permisos lo permite |
| H6 | El TTD está acotado por el cron de 5 minutos | Todos | Reportar el TTD como intervalo y explicarlo en el informe; evaluar 1–2 min durante la demo |

---

## 7. Plantilla de registro de resultado

Copiar en `07_Pruebas/Resultados/DRIFT-XXX-NN_AAAA-MM-DD.md`:

```markdown
# Resultado DRIFT-XXX-NN — AAAA-MM-DD

| Campo | Valor |
|-------|-------|
| Ejecutó | |
| Aviso al equipo (hora) | |
| Foto inicial | sin drift / drift previo: … |
| t_iny (UTC) | |
| t_det (UTC, START de la corrida) | |
| TTD | |
| Diff reportado | (pegar líneas y severidades) |
| ¿Coincide con lo esperado? | VP: · FP: · FN: · severidad distinta: |
| Atribución reportada | usuario / confianza |
| ¿Coincide? | |
| t_rev (UTC) | |
| t_sync (UTC) | |
| TTR | |
| Evidencia | capturas, extracto de pipeline.log, JSON de atribución |
| Observaciones | |
```

---

## 8. Orden sugerido de ejecución

1. Controles negativos primero (FRR-07, SW1-04, FW1-05, FW1-06, MRK-04), para
   validar que la línea base no produce falsos positivos.
2. FRR-01, FRR-02, FRR-03 (atribución con RADIUS).
3. FRR-06 inmediatamente después de FRR-02 (atribución heredada, H3).
4. FRR-04, FRR-05, SW1-01, SW1-02, SW1-03.
5. FW1-01 a FW1-04.
6. Meraki al final, de a uno y con la reversión ya preparada: MRK-05, MRK-01, MRK-03, MRK-02.
7. Al terminar: foto final de todos los equipos en `sync` y apagar la EC2.
