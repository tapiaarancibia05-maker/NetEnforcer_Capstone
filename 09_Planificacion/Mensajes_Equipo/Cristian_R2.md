# Mensajes para Cristian (R2 — Automatización)

> **Destinatario:** Cristian Tapia (R2)
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`
> **IDE:** Cursor. Pregunta «¿hay mensajes para mí?» o abre este archivo.

---

## Mensaje 1 — Meraki se extrae por API; no promuevas el drift de la demo

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-25 |
| **De** | Constanza (R1) |
| **Estado** | `leído` |
| **Asunto** | Qué no tocar del MX y qué sigue en tu rol |

### Hola Cristian

El MX ya se compara con la SoT y el dashboard lo muestra en drift. La
extracción es solo la Dashboard API (`netenforcer meraki`). El MX100 no
tiene CLI de configuración, y el túnel IPsec no sirve para bajar la config.

### Qué no incorporar a la SoT

Estos dos cambios son la demostración. Si los promueves, desaparece el drift:

- VLAN 1 renombrada respecto de `Default`.
- Regla de firewall `PRUEBANET_ENFORCER`.

### Qué sigue en R2

1. Tu tarea de `netenforcer sot promote` para los cambios planificados
   de los equipos del lab, no para el MX de la demo.
2. Fase 6: el botón Auto-Remediar del dashboard sigue sin endpoint.
3. El change log de Meraki a veces responde 429. El texto que usa el
   dashboard sale de VLAN, firewall L3 y modo VPN.

El túnel (peer, strongSwan, IP elástica) lo lleva R1. No hace falta
cambiar el extractor para que el MX «converse» con Containerlab.
El visor está en `http://54.166.12.174/` (puerto 80 del lab, sin Tailscale).

---

*Fin del mensaje 1.*

---

## Mensaje 2 — Para que el dashboard nuevo funcione con el motor (y el CI en verde)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-10-10 |
| **De** | Isidora (R3) |
| **Estado** | `nuevo` |
| **Asunto** | Dashboard NOC subido a `main`: qué necesito del motor y por qué falla el CI |

### Hola Cristian

Subí el dashboard nuevo (commit `46dca45`, carpeta `11_Diseño_Dashboard/`). Es un solo
HTML (`NetEnforcer_Dashboard.html`) que lee la API del motor y **no trae datos de
ejemplo**: todo lo que muestra sale de la API. Para que funcione bien con el lab
encendido necesito esto de tu lado.

### 1. Arreglar el CI (hoy está en rojo)

El mail de GitHub «Run failed: CI – main» **no viene del dashboard**; el CI solo revisa
`03_Codigo_Fuente` y no toqué nada ahí. Hay dos fallos:

- **Tests (`pytest`):** `tests/dashboard/test_attribution_api.py` importa `fastapi` y
  falla con `ModuleNotFoundError: No module named 'fastapi'`. El CI instala con
  `pip install -e ".[dev]"` y `03_Codigo_Fuente/pyproject.toml` no declara `fastapi`.
  **Qué hacer:** agregar `fastapi`, `uvicorn` y `httpx` (lo usa el `TestClient`) a las
  dependencias de `pyproject.toml` (`fastapi==0.111.0` y `uvicorn[standard]==0.30.1`
  ya están en `requirements.txt`).
- **Lint:** `black --check` marca 9 archivos (`main.py`, `diff_engine/normalize.py`,
  `diff_engine/compare.py`, `atribucion/correlate.py`, `extractor/srlinux.py`,
  `extractor/meraki.py`, `tests/dashboard/test_service.py`,
  `tests/diff_engine/test_compare.py`, `tests/test_meraki.py`) y `flake8` marca 12 líneas
  de más de 100 caracteres (`extractor/meraki.py` y `tests/test_meraki.py`).
  **Qué hacer:** `black --line-length 100 src tests` y partir a mano esas líneas largas.
  Son archivos de varias personas: conviene un commit aparte, solo de formato, y avisar
  al equipo antes. Después correr `pytest` para confirmar que todo sigue igual.

### 2. Dejar la API del motor levantada

- `uvicorn netenforcer.dashboard.api:app --port 8000` (en la EC2, detrás de nginx en `/api`).
- El dashboard usa: `GET /api/devices`, `GET /api/devices/{id}`, `GET /api/topology` y
  `GET /api/attribution`.
- Se abre con `python servir.py --api http://<IP-EC2>` desde `11_Diseño_Dashboard/`
  (detalles en su `README.md`).

### 3. Mantener los datos al día

El dashboard solo muestra lo que el motor entrega. Con el lab encendido hay que correr
`netenforcer extract --all` y `netenforcer diff --all` para que cada equipo pase de
«Sin datos» a «Conforme» o «Drift», y los contenedores deben estar arriba para que la
salud aparezca como `up`.

### 4. Pendiente opcional: riesgo del drift

Hoy la API no entrega un nivel de riesgo, así que el dashboard muestra **Crítico** en
todos los drift. Si el motor lo calcula, basta con agregar un campo `sev` en
`GET /api/devices/{id}` con valor `critico`, `alto` o `medio`: el dashboard ya lo lee y
pinta el punto rojo, naranjo o amarillo.

### 5. Campos que el dashboard espera (no cambiar los nombres)

- `/api/devices`: `id`, `ip`, `type`, `role`, `status` (`drift` / `sync` / `no-data`), `lastCheck`.
- `/api/devices/{id}`: lo anterior más `diff` (lista de `{type: added | removed | unchanged, text}`).
- `/api/attribution`: `host`, `hasDrift`, `user`, `confidence`, `loginLog`, `configLog`, `notes`.
- `/api/topology`: `nodes` (`id`, `kind`, `ip`, `health`, `driftStatus`, `lastCheck`),
  `links`, `summary`, `vpn`.

### 6. Impresoras, teléfonos, APs y PCs

El dashboard ya trae los símbolos de `printer`, `phone`, `ap` y `pc`, pero los nodos del
dibujo están definidos en el HTML. Si registras equipos de esos tipos, avísame (los
agrego a la topología) y que lleguen en `/api/topology` con ese `kind`.

### Qué probé y qué no

Probé el dashboard contra la API local (13 equipos, sin errores). **No** lo he probado
con la EC2 encendida ni con drift reales del lab; el parpadeo rojo y el panel resumen
de drift los vi solo con datos simulados, que ya retiré del código. Cualquier cosa que
se vea rara cuando lo enciendas, cuéntamela.

---

*Fin del mensaje 2.*
