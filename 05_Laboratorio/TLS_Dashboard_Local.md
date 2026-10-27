# TLS (HTTPS) del dashboard: local y EC2

Los dos dashboards se sirven solo por HTTPS con TLS 1.3. Usan un certificado
emitido por una CA local de [mkcert](https://github.com/FiloSottile/mkcert),
que es gratuita y de confianza en el equipo, así que el navegador no muestra
advertencias.

| Componente | Comando | URL |
|---|---|---|
| Dashboard React (Vite) | `npm run dev` en `03_Codigo_Fuente/dashboard-frontend` | `https://localhost:5173/` |
| Dashboard NOC | `python 11_Diseño_Dashboard/servir.py` | `https://localhost:5180/` |

## Configuración inicial (una vez por equipo)

```powershell
winget install --id FiloSottile.mkcert -e
mkcert -install        # Windows pide confirmar la CA: aceptar
# desde la raíz del repo:
mkcert -ecdsa -cert-file certs/localhost.pem -key-file certs/localhost-key.pem localhost 127.0.0.1 ::1
```

- Los archivos de `certs/` **no se suben a Git** (`.gitignore`: `certs/`, `*.pem`).
  Cada integrante genera los suyos.
- **Nunca compartas** `rootCA-key.pem` (la llave de la CA, que está en `mkcert -CAROOT`):
  quien la tenga puede emitir certificados que tu equipo acepta para cualquier sitio.
- Para usar otros archivos: variables `NE_TLS_CERT` / `NE_TLS_KEY`, o
  `servir.py --cert ... --key ...`.

## Parámetros aplicados

| Parámetro | Valor |
|---|---|
| Llave | ECDSA P-256 |
| SAN | `localhost`, `127.0.0.1`, `::1` |
| Versión TLS | solo 1.3 (1.2 o inferior se rechaza) |
| Escucha | `127.0.0.1` solamente (no expuesto a la LAN) |
| HTTP plano | no hay listener; una conexión `http://` falla |
| Cabeceras | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` |
| HSTS | no se usa en localhost (el navegador lo recordaría para otros proyectos); sí va en la EC2 |
| Tramo a la API | HTTP solo por loopback (`127.0.0.1:8000`); el TLS termina en Vite / `servir.py` |

Si no existen los certificados, ambos servidores se detienen y muestran los
comandos de arriba. No hay vuelta silenciosa a HTTP. `npm run build` no los necesita.

## HTTPS público en la EC2 (para cualquier persona)

mkcert solo sirve en tu equipo. Para que cualquier navegador muestre el candado,
la EC2 usa un certificado gratuito de **Let's Encrypt** con renovación automática.
Let's Encrypt necesita un nombre de dominio, así que se usa **sslip.io**
(gratis, sin cuenta): `54-166-12-174.sslip.io` resuelve a la IP elástica.

**URL para el equipo: `https://54-166-12-174.sslip.io/`**

1. Abrir **TCP 443** en el grupo de seguridad `security-netenforcer`
   (`sg-075ba623ce876bced`). El 80 sigue abierto: Let's Encrypt valida por ahí y
   nginx lo usa solo para redirigir a HTTPS.
   ```bash
   aws ec2 authorize-security-group-ingress --group-id sg-075ba623ce876bced \
     --protocol tcp --port 443 --cidr 0.0.0.0/0 --region us-east-1
   ```
2. En la EC2 (por SSM), con el dashboard ya publicado:
   ```bash
   sudo bash 05_Laboratorio/Scripts_Setup/habilitar-https-ec2.sh
   ```
   Instala certbot, obtiene el certificado (ECDSA P-256), deja nginx en HTTPS y
   activa `certbot.timer` para renovar. Para usar un dominio propio:
   `sudo DOMINIO=dashboard.ejemplo.cl bash ...`.
3. **Inicio de sesión** (acuerdo del 22-10, igual que QA): crear un usuario por persona en una
   sesión SSM interactiva. `htpasswd` pide la contraseña por teclado; nunca va en un script ni en Git.
   ```bash
   sudo NE_DASH_USER=isidora bash 05_Laboratorio/Scripts_Setup/habilitar-https-ec2.sh
   ```
   El archivo de usuarios es `/etc/nginx/.htpasswd-netenforcer`, como en QA. **Sin ese archivo, la
   API queda de solo lectura:** nginx rechaza los POST, así que Rollback y Actualizar SoT no se
   pueden usar sin identificarse.
4. Desde ahí, `publicar-dashboard-ec2.sh` conserva el HTTPS y el inicio de sesión al volver a publicar.

| Parámetro (nginx EC2) | Valor |
|---|---|
| Certificado | Let's Encrypt, ECDSA P-256, 90 días, renovación automática |
| Versión TLS | solo 1.3 |
| Puerto 80 | solo `/.well-known/acme-challenge/` y redirección 301 a `https://` |
| HSTS | `max-age=31536000` |
| Cabeceras | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `server_tokens off` |
| Inicio de sesión | `auth_basic` con `/etc/nginx/.htpasswd-netenforcer` (solo en la EC2) |
| Límite por IP | 10 solicitudes/s con ráfaga de 40 (`ne_por_ip`, igual que QA); acceso extra en `/etc/nginx/ne-acceso.conf` |
| API | `127.0.0.1:8000`, nunca expuesta; nginx le pasa `X-Forwarded-Proto: https` y el usuario de la sesión en `X-Remote-User` |
| Sin inicio de sesión o en HTTP | `limit_except GET`: la API solo acepta lecturas |

Si alguien entra por `https://54.166.12.174/` (la IP pelada), el navegador muestra
una advertencia, porque el certificado es para el nombre. Hay que compartir siempre
la URL con el nombre. `http://54.166.12.174/` redirige solo a la URL correcta.
