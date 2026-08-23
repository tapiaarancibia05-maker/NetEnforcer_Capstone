# Runbook — Setup de Tailscale para NetEnforcer

**Responsable:** Cristian Tapia (R2 + Integración)
**Uso:** conectar la VM del laboratorio (AWS) con el servidor NetEnforcer y con los equipos del equipo, sin abrir puertos ni configurar NAT.

---

## 1. ¿Por qué Tailscale?

Tailscale es una VPN mesh basada en WireGuard que crea una red privada virtual (Tailnet) entre todos los dispositivos autorizados. En NetEnforcer se usa para:

- **Interconectar la VM del lab (AWS) con el servidor NetEnforcer** sin exponer los equipos de red a internet.
- **Exponer la subred management del laboratorio** (ej. `172.20.20.0/24`) a NetEnforcer mediante subnet router.
- **Permitir a los 4 integrantes acceder al lab desde sus PCs** para debugging.

**Costo:** USD $0 (Tailscale Free: hasta 6 usuarios, dispositivos ilimitados).

---

## 2. Cuenta y organización (Tailnet)

### 2.1 Crear la cuenta
1. Ir a https://login.tailscale.com/start
2. **Sign up with GitHub** usando el correo `cri.tapiaa@duocuc.cl` (recomendado para mantener trazabilidad académica).
3. Al aceptar, Tailscale crea automáticamente una Tailnet.

### 2.2 Renombrar la Tailnet
1. Ir a **Settings → General**.
2. Cambiar Tailnet name a `netenforcer-team`.

### 2.3 Invitar al equipo
1. Ir a **Users → Invite users**.
2. Agregar:
   - `maria.bravo.mellado@gmail.com` (R1)
   - `[correo de Isidora]` (R3)
   - `gioborga@gmail.com` (R4)
3. Rol: **Member**.
4. Click **Send invites**.

---

## 3. Configuraciones críticas

### 3.1 MagicDNS
Activar en **Settings → DNS → MagicDNS**. Permite conectarse por nombre de host (ej. `ssh admin@lab-server`) en lugar de IPs.

### 3.2 Auth key reusable
Crear en **Settings → Keys → Auth keys**:
- Reusable: ✅
- Ephemeral: ❌
- Expiración: 90 días
- Tags: `tag:lab`

Este key se usará para conectar la VM del lab automáticamente sin login manual (parte del script de bootstrap).

### 3.3 ACLs (opcional, endurecer más adelante)
Por ahora usar el default (todos ven todos). Cuando Giovanni (R4) trabaje en la parte de ciberseguridad, se puede endurecer así:

```json
{
  "tagOwners": {
    "tag:lab": ["group:admins"],
    "tag:netenforcer": ["group:admins"]
  },
  "groups": {
    "group:admins": ["cri.tapiaa@duocuc.cl"],
    "group:team": [
      "maria.bravo.mellado@gmail.com",
      "isidora.jaramillo@...",
      "gioborga@gmail.com"
    ]
  },
  "acls": [
    { "action": "accept", "src": ["group:team"], "dst": ["tag:lab:*"] },
    { "action": "accept", "src": ["tag:netenforcer"], "dst": ["tag:lab:*"] }
  ]
}
```

---

## 4. Instalación en cada equipo

### 4.1 PC de cada integrante (Windows / Mac / Linux)
- Descargar: https://tailscale.com/download
- Instalar y hacer login con la cuenta invitada.
- Verificar en `https://login.tailscale.com/admin/machines` que aparece.

### 4.2 VM del laboratorio (AWS EC2 t3.large con Ubuntu 22.04) — a cargo de María (R1)

> Nota: si el servidor NetEnforcer está en la misma VPC AWS que la VM del lab, no es necesario que se comuniquen por Tailscale — pueden usar la red interna de AWS directamente. Tailscale se usa principalmente para que los 4 integrantes accedan desde sus PCs personales.

```bash
# Instalación
curl -fsSL https://tailscale.com/install.sh | sh

# Conectar como subnet router (expone la red management del lab)
sudo tailscale up \
    --advertise-routes=172.20.20.0/24 \
    --authkey=[AUTH_KEY_GENERADO_EN_PASO_3.2] \
    --hostname=netenforcer-lab
```

**Paso adicional:** en el admin panel de Tailscale, ir a la VM del lab → **Edit route settings** → aprobar la ruta `172.20.20.0/24`.

### 4.3 VM del servidor NetEnforcer — a cargo de Cristian (R2)

```bash
# Instalación
curl -fsSL https://tailscale.com/install.sh | sh

# Conectar y aceptar rutas del subnet router del lab
sudo tailscale up \
    --accept-routes \
    --authkey=[AUTH_KEY_GENERADO_EN_PASO_3.2] \
    --hostname=netenforcer-server
```

Con esto, NetEnforcer puede alcanzar `172.20.20.10`, `172.20.20.11`, etc. (equipos de red del lab) como si estuvieran en la misma LAN.

---

## 5. Verificación end-to-end

Desde la VM `netenforcer-server`:

```bash
# Ping a un equipo del lab
ping 172.20.20.10

# SSH a un router del lab (asumiendo Cisco IOL con user admin)
ssh admin@172.20.20.10
```

Si ambos comandos funcionan, la conectividad está lista para que Nornir/Netmiko haga polling.

---

## 6. Troubleshooting común

| Problema | Solución |
|---|---|
| No aparece la ruta 172.20.20.0/24 en NetEnforcer | Aprobar ruta en admin panel: Machines → lab → Edit routes |
| SSH lento en la primera conexión | Normal (handshake WireGuard); a partir de la 2a es < 100 ms |
| Tailscale se desconecta al reiniciar la VM | `sudo systemctl enable tailscaled` |
| Múltiples PCs con mismo hostname | Renombrar en el admin panel (Machines → Rename) |

---

## 7. Referencias oficiales

- Tailscale docs: https://tailscale.com/kb/
- Subnet routers: https://tailscale.com/kb/1019/subnets/
- Auth keys: https://tailscale.com/kb/1085/auth-keys/
- ACLs: https://tailscale.com/kb/1018/acls/

---

## 8. Checklist de setup

- [ ] Cuenta creada en Tailscale con `cri.tapiaa@duocuc.cl`.
- [ ] Tailnet renombrada a `netenforcer-team`.
- [ ] MagicDNS activado.
- [ ] Auth key reusable creado (90 días, tag `tag:lab`).
- [ ] Invitaciones enviadas a los 3 compañeros.
- [ ] Cristian: Tailscale instalado en PC y visible en admin panel.
- [ ] María: Tailscale instalado en VM del lab con `--advertise-routes`.
- [ ] Ruta `172.20.20.0/24` aprobada en admin panel.
- [ ] Cristian: Tailscale instalado en VM NetEnforcer con `--accept-routes`.
- [ ] Verificación: `ping` de NetEnforcer a un equipo del lab exitoso.
- [ ] Los 3 compañeros aceptaron la invitación y aparecen en Users.
