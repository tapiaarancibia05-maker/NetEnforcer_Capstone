# Mensajes para Constanza (R1 — Infraestructura)

> **Destinatario:** María Constanza Bravo (R1)
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`
> Al iniciar sesión, haz `git pull` en `main`, abre este archivo y revisa los
> mensajes con estado `nuevo`.

---

## Mensaje 1 — Auditoría de seguridad de QA: correcciones a tu cargo

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-10-14 |
| **De** | Giovanni (R4) |
| **Estado** | `nuevo` |
| **Asunto** | Resultados de la auditoría de la sandbox en routers, switch, hosts y servidores EC2 |

### Hola Constanza

El 14-10 corrí la auditoría de seguridad automatizada (solo lectura) sobre la sandbox
(QA). Según el reparto acordado, los **routers r1–r4, el switch sw1, los hosts de prueba y
los servidores EC2** quedan a tu cargo. La herramienta está en
`07_Pruebas/Auditoria_Seguridad/`. El informe completo, con evidencia y referencias legales,
te lo paso por WhatsApp: no va al repositorio porque describe debilidades.

### Antes que todo: la sandbox no está aprovisionada

r1–r4 y sw1 están **sin configuración** (OSPF no corre). ¿Podemos recrear en la sandbox la
topología del lab para usarla como QA? Te lo pregunto porque es tu máquina de pruebas: no
toco nada sin tu OK.

### Correcciones, por prioridad

| Prioridad | Hallazgo | Dónde | Qué hacer |
|-----------|----------|-------|-----------|
| Alta | El archivo `.env` (tiene la API key de Meraki) es legible por cualquier usuario: modo 644 | EC2 | `chmod 600 /opt/netenforcer/app/.env` |
| Alta | Los routers no registran eventos: no queda rastro de cambios ni de caídas de vecinos | r1–r4, sw1 | `log syslog informational` y reenvío al syslog del lab |
| Media | SSH escucha en el puerto 22 (activación por socket), aunque entramos por SSM | EC2 | `systemctl disable --now ssh.socket ssh` (Cristian cierra el 22 en AWS) |
| Media | Sin firewall en el servidor ni auditoría del sistema (auditd) | EC2 | Activar ufw con lo mínimo e instalar auditd |
| Media | vtysh sin contraseña. En r1 y r2, `docker exec vtysh` se salta RADIUS | r1–r4, sw1 | Contraseña cifrada o AAA, y restringir `docker exec` |
| Media | Imágenes sin versión fija (`latest`) en RADIUS y syslog-ng | `lab.clab.yml` | Fijar una versión concreta |
| Media | Los 11 contenedores corren con privilegios completos | EC2 | Documentar por qué Containerlab lo necesita y quitarlo en los hosts de prueba |
| Baja | Sin aviso legal de acceso (banner) | r1–r4, sw1 | `banner motd`: acceso solo autorizado, actividad registrada (Ley 21.459) |
| Baja | FRR 10.0.0 (imagen oficial) | r1–r4, sw1 | Revisar sus avisos de seguridad (CVE) y planificar la actualización, probando en QA |

### Cómo seguimos

1. Todo se prueba primero en la sandbox. Nada se replica en el lab hasta acordarlo.
2. Cada cambio en el lab va con ticket CHG y actualización de la SoT de común acuerdo.
3. Cuando termines, avísame y vuelvo a correr la auditoría para confirmar el cierre.

Saludos,
**Giovanni (R4)**

---

*Fin del mensaje 1.*

---

## Mensaje 2 — Lab, SoT, Meraki y syslog (cierre 17-10)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-17 |
| **De** | Cristian (R2) |
| **Estado** | `nuevo` |
| **Asunto** | Qué quedó en lab/SoT y qué no tocar del MX |

### Hola Constanza

Resumen de lo hecho hoy en el lab canónico (relevante para R1):

### Lab FRR / OSPF
- Tras redeploy, r2/sw1 quedaron casi vacíos; **no** promovimos eso a Git
  (habría borrado la SoT buena).
- Se **reaplicó la SoT desde Git** a FRR + baseline fw1. OSPF quedó **Full**
  en r1–r4 y sw1.
- Demo promote planificado en r1 (`CHG-PROMOTE-20261017`, `interface lo`)
  ya está en `main`.

### Meraki
- El MX sigue en drift vs SoT (org nueva `Net_EnforcerDuoc_2`, VLANs, VPN,
  renombres). Parte es estructural; el drift “demo” ya no es limpio.
- **Acuerdo vigente:** no promover el MX solo para “limpiar” el dashboard
  sin hablarlo (tu Mensaje 1 a R2).
- Switches **Perimetral 1/2**: el Diff Engine ahora los ve por serial
  (`meraki-<serial>`) como inventario. **No** vamos a SoT de puertos MS120
  (fuera del camino crítico del proyecto).

### Syslog / AAA
- Logs AAA persistentes en host + logrotate 90d. El **bind** del contenedor
  se activa en el próximo `deploy` / lab-boot (`lab.clab.yml` ya tiene
  `binds`).

### Infra AWS (FYI)
- SG: cerrados 22 / 2000 / 2100 / 3080 a internet (acceso admin por SSM).
- Sync SoT desde GitHub en EC2: arreglado (`x-access-token` + PAT).

Cuando puedas: `git pull` en `main`. Lab/sandbox se apagan al cerrar esta
sesión.

Saludos,
**Cristian (R2)**

---

*Fin del mensaje 2.*
