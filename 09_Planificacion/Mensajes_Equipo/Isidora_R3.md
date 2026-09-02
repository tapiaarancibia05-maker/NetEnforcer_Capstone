# Mensajes para Isidora (R3 — Full-Stack)

> **Destinatario:** Isidora Jaramillo (R3)  
> **Canal:** repo Git `NetEnforcer_Capstone` — carpeta `09_Planificacion/Mensajes_Equipo/`  
> **Si abres Cursor/Kiro y preguntas «¿hay mensajes para mí?», el asistente debe leer este archivo.**

---

## Mensaje 1 — Resumen del prototipo y estado del dashboard

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-01 |
| **De** | Cristian Tapia (R2) |
| **Estado** | `nuevo` |
| **Asunto** | Qué hay de nuevo en el prototipo de software (post-sync GitHub) |

### Hola Isidora

Cristian revisó el repo después de sincronizar tu commit del **1 sep 2026**
(`1f05542` — dashboard full-stack). Este mensaje resume **qué construiste, qué
está conectado de verdad y qué sigue pendiente**, para que tengas contexto sin
releer todo el diff.

---

### En una frase

Pasamos de **extractor + diff solo en CLI (Python)** a una **interfaz web** que
lee inventario, SoT y extracts, calcula drift con el motor LCS de R2 y lo
muestra en pantalla.

```
Inventario (hosts.yaml) + SoT (04_Source_of_Truth/) + extracts
        ↓
  service.py  →  diff_engine (normalize + LCS)
        ↓
  api.py (FastAPI, puerto 8000)
        ↓
  dashboard-frontend (React/Vite, puerto 5173)
```

---

### Lo que ya está en el repo (tu entrega + base R2)

#### Backend (`03_Codigo_Fuente/src/netenforcer/dashboard/`)

| Archivo | Función |
|---------|---------|
| `service.py` | Lee `hosts.yaml`, busca el extract más reciente, compara con SoT, arma estado por equipo |
| `api.py` | Expone REST: `GET /api/devices` y `GET /api/devices/{id}` |

**Estados que calcula el servicio:**

- `sync` — coincide con Git/SoT  
- `drift` — hay diferencias  
- `no-data` — no hay extract reciente  

Solo aparecen hosts con archivo `.conf` en `04_Source_of_Truth/` (sin SoT no se monitorean).

**Tests:** `03_Codigo_Fuente/tests/dashboard/test_service.py` (hosts sin SoT, drift, sync, etc.).

#### Frontend (`03_Codigo_Fuente/dashboard-frontend/`)

- Sidebar con inventario y badge de estado (verde / rojo / gris)  
- Stats: total equipos, en sincronía, con drift  
- Panel de detalle: tipo, rol, última auditoría  
- Visor de diff: líneas `+` verdes (agregadas) y `-` rojas (eliminadas)  
- Pantalla de error si la API no responde (con comando uvicorn)  

**Stack:** React 18, Vite, Tailwind v4, `lucide-react`.

#### Documentación

- `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md` — tu guía paso a paso  
- Entradas del **30-ago** en `BITACORA.md` y `PROMPT_MAESTRO.md`  
- `.kiro/steering/` — reglas del proyecto para Kiro (equivalente a `.cursor/rules`)

---

### Qué es real vs qué es maqueta

| Funcionalidad | Estado |
|---------------|--------|
| Listar equipos del inventario | ✅ Real |
| Calcular diff con LCS (R2) | ✅ Real |
| Mostrar drift en UI | ✅ Real (verificado en navegador 30-ago) |
| Botón **«Auto-Remediar (Rollback)»** | ⚠️ Solo visual — sin endpoint ni acción aún |
| Alertas Slack/Teams | ❌ No integrado en el dashboard |
| Atribución AAA (quién cambió qué) | ❌ Fuera de este módulo (sandbox R2, no en Git) |

---

### Cómo levantarlo en tu PC

**Terminal 1 — API:**

```powershell
cd 03_Codigo_Fuente
.\venv\Scripts\python.exe -m uvicorn netenforcer.dashboard.api:app --reload --port 8000
```

**Terminal 2 — Frontend:**

```powershell
cd 03_Codigo_Fuente\dashboard-frontend
npm install
npm run dev
```

Abrir `http://localhost:5173`.  
Necesitas `hosts.yaml` con datos y extracts en `extracted_configs/` (o correr contra la EC2 de lab cuando esté encendida).

---

### Contexto de equipo (1 sep 2026)

- Cristian hizo **sync GitHub → PC**: tu commit ya está en `main` local.  
- Las **dos EC2** del lab (`netenforcer-lab` y `netenforcer-sandbox`) se pueden encender para pruebas con datos reales.  
- **Lab canónico:** topología y demos en AWS; el PC es código + Git + diff/scripts.  
- **Próximo contrato R2 ↔ R3:** el botón de rollback necesitará un endpoint (cuando R2 implemente remediación); hasta entonces puede quedar deshabilitado o con tooltip «próximamente».

---

### Próximos pasos sugeridos para R3

1. Confirmar que tras `git pull` tu entorno sigue mostrando equipos (puede verse `no-data` si el lab está parado o sin extract).  
2. Definir con Cristian el **contrato JSON** del botón rollback (`POST /api/devices/{id}/remediate` o similar) cuando exista el módulo.  
3. Opcional Fase 5: pantalla de alertas o enlace a Slack cuando R2 exponga webhooks.  
4. Marcar este mensaje como `leído` cuando lo hayas visto (cambia la tabla de arriba o avisa a Cristian).

---

### Referencias rápidas

- Guía tuya: `09_Planificacion/Guia_Dashboard_FullStack_Isidora.md`  
- API: `03_Codigo_Fuente/src/netenforcer/dashboard/api.py`  
- Servicio: `03_Codigo_Fuente/src/netenforcer/dashboard/service.py`  
- UI: `03_Codigo_Fuente/dashboard-frontend/src/App.jsx`  
- Bitácora dashboard: entradas **2026-08-30** en `09_Planificacion/BITACORA.md`

---

*Fin del mensaje 1.*

---

## Mensaje 2 — API de atribucion + despliegue EC2 (contrato R2)

| Campo | Valor |
|-------|--------|
| **Fecha** | 2026-09-02 |
| **De** | Cristian Tapia (R2) |
| **Estado** | `nuevo` |
| **Asunto** | Nuevos endpoints REST (quien hizo el cambio) y app en la EC2 |

### Resumen

R2 agrego **atribucion** al contrato de la API. El pipeline en la EC2 genera
el JSON; tu frontend puede leerlo sin tocar syslog ni RADIUS.

### Endpoints nuevos

| Metodo | Ruta | Uso |
|--------|------|-----|
| `GET` | `/api/attribution` | Lista r1/r2 con usuario y logs |
| `GET` | `/api/devices/{id}/attribution` | Detalle de un host |
| Query | `?refresh=true` | Recalcula desde syslog del lab (solo EC2) |

**Contrato completo:** `03_Codigo_Fuente/src/netenforcer/dashboard/API.md`

Ejemplo de respuesta:

```json
{
  "host": "r1",
  "hasDrift": true,
  "user": "operador1",
  "confidence": "high",
  "loginLog": "...",
  "configLog": "..."
}
```

### Donde corre en produccion (lab AWS)

- Misma EC2 `netenforcer-lab` — cron cada 5 min: extract + diff + atribucion
- API FastAPI en `:8000` (systemd)
- Pendiente R1: nginx + servir tu `npm run build` (proxy `/api`)

Guia deploy: `07_Pruebas/README_EC2_APP.md`

### Sugerencia UI (cuando quieras)

En el panel de detalle de un equipo con `status: drift`, mostrar bloque
**Atribucion** si `GET /api/devices/{id}/attribution` devuelve `user`.

No es bloqueante para lo que ya tienes; es mejora de demo.

---

*Fin del mensaje 2.*
