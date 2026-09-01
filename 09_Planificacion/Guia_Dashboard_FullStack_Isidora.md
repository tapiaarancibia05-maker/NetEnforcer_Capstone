# Guía de inicio — Dashboard Full-Stack (Isidora)

> **Objetivo:** llevar la maqueta React (visor de drift) de prototipo estático a
> un dashboard conectado al `diff_engine` real de NetEnforcer.
>
> **Estado del stack:** esta guía asume **React (Vite) + FastAPI como API JSON**,
> por ser la ruta que conserva la maqueta tal cual. El stack documentado en
> `PROMPT_MAESTRO.md` §3 dice hoy "FastAPI + Jinja2, sin Node obligatorio" —
> **falta confirmar y actualizar ese documento** cuando se valide esta decisión.
> Si en algún momento se decide lo contrario, esta guía deja de aplicar desde
> el Paso 1.

---

## 0. Tecnologías que vas a necesitar

| Tecnología | Para qué | ¿Ya la tienes? |
|---|---|---|
| **Node.js + npm** | Correr y compilar el proyecto React | Probablemente no — instalar |
| **Vite** | Herramienta que arma el proyecto React y lo sirve en desarrollo | Se instala vía `npm create vite` |
| **React 18** | La librería de tu maqueta | Se instala con Vite |
| **Tailwind CSS** | Los estilos de la maqueta (`className="bg-slate-900"`, etc.) | Falta configurar |
| **lucide-react** | Los íconos (`Server`, `ShieldAlert`, etc.) | Falta instalar |
| **Python 3.10+ / venv del proyecto** | Ya lo usas para el `diff_engine` | Ya existe |
| **FastAPI + uvicorn** | Servir el JSON que el frontend consume | Ya están en `requirements.txt` |
| **CORS (`fastapi.middleware.cors`)** | Permitir que React (puerto Vite) llame a FastAPI (otro puerto) en desarrollo | Falta configurar |

No necesitas Redux, Next.js, TypeScript ni base de datos para esta primera etapa — el "estado" real vive en los archivos de `04_Source_of_Truth/` y `extracted_configs/`; la API solo los lee y calcula el diff al vuelo.

---

## 1. Verificar/instalar Node.js

```powershell
node -v
npm -v
```

Si no aparece versión, instala Node LTS (nodejs.org) y vuelve a verificar. Necesitas Node ≥ 18.

---

## 2. Crear el proyecto frontend dentro del repo

Se crea como carpeta hermana del código Python, respetando que **todo el código vive bajo `03_Codigo_Fuente/`**:

```powershell
cd 03_Codigo_Fuente
npm create vite@latest dashboard-frontend -- --template react
cd dashboard-frontend
npm install
```

Esto deja `03_Codigo_Fuente/dashboard-frontend/` con un proyecto React mínimo funcionando.

---

## 3. Instalar las dependencias de la maqueta — ✅ hecho (2026-08-30)

> **Corrección sobre la versión original de esta guía:** el registro de npm
> resolvió `tailwindcss@4.3.3`, que cambió su forma de instalación respecto a
> Tailwind v3 (ya no usa `tailwindcss init -p` ni `postcss.config.js` ni un
> `content: [...]` en `tailwind.config.js` — el plugin de Vite detecta los
> archivos automáticamente). Los pasos reales que se ejecutaron:

```powershell
cd dashboard-frontend
npm install tailwindcss @tailwindcss/vite
npm install lucide-react
```

En `vite.config.js`, se agregó el plugin de Tailwind:

```js
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
})
```

En `src/index.css` se reemplazó todo el CSS de demostración que trae Vite
(ancho fijo `#root`, tipografía y colores propios de la plantilla) por un
único import, porque esos estilos boilerplate chocan con el layout
`h-screen`/`flex` de la maqueta:

```css
@import "tailwindcss";
```

Se verificó con `npm run build` que compila sin errores y genera CSS de
Tailwind (`dist/assets/index-*.css`, ~8 KB).

---

## 4. Poner tu maqueta a correr con datos mock — ✅ hecho (2026-08-30)

- El componente completo de la maqueta ya reemplazó el `src/App.jsx` de demo de Vite.
- `src/main.jsx` ya importaba `App` e `index.css` por defecto — no hubo que tocarlo.
- Se limpió el `App.css`/assets de demo (ya no se importan; la maqueta es 100% Tailwind).
- `npm run build` verificado sin errores, con el CSS de Tailwind reflejando las clases reales de la maqueta (~18.5 KB).
- `npm run dev` verificado desde esta sesión: el servidor responde HTTP 200 y sirve `main.jsx` correctamente vía HMR.

> **Pendiente de tu lado:** esta sesión no tiene navegador para confirmar
> visualmente el render (colores, layout, íconos). Corre `npm run dev` dentro
> de `03_Codigo_Fuente/dashboard-frontend/` y abre `http://localhost:5173/`
> para verificarlo con tus propios ojos antes de dar el paso por cerrado del
> todo — si algo se ve raro (por ejemplo clases de Tailwind no aplicadas),
> avisa antes de seguir al Paso 5.

```powershell
cd 03_Codigo_Fuente/dashboard-frontend
npm run dev
```

Abre la URL que muestra la terminal (normalmente `http://localhost:5173`). **En este punto la maqueta debe verse y funcionar exactamente igual que ahora, pero como proyecto real**, no como snippet suelto. Este es tu primer checkpoint: si no carga o los estilos no aplican, revisa Tailwind antes de seguir.

---

## 5–7. Backend real (mock intermedio saltado) — ✅ hecho (2026-08-30)

> **Desvío consciente respecto al plan original:** la guía proponía un backend
> mock primero (Paso 5) y conectar el `diff_engine` real después (Paso 7),
> para no depurar dos problemas a la vez. En la ejecución se fue directo al
> backend real, porque el contrato se validó con **tests automatizados**
> (`tests/dashboard/test_service.py`) en vez de mirar JSON a mano — eso dio la
> misma seguridad sin el paso intermedio. Si en algún momento el contrato
> falla de forma difícil de depurar, volver al mock intermedio sigue siendo
> válido.

Antes de todo, hubo que crear el entorno Python del proyecto (no existía en
este equipo):

```powershell
cd 03_Codigo_Fuente
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\pip install -e .
```

Se creó `03_Codigo_Fuente/src/netenforcer/dashboard/service.py`: lee
`config/inventory/hosts.yaml` directamente (sin pasar por Nornir — el
dashboard solo lee archivos, no se conecta a nada), busca el `.conf` en
`04_Source_of_Truth/frr/` de cada host y su último extract, y arma el diff
con `line_opcodes()` (de `lcs.py`, no `compare_configs()`) para conservar las
líneas `equal` como contexto — esa era la nota técnica pendiente del Paso 7
original. Mapeo de operaciones a lo que espera React:
`equal→unchanged`, `insert→added`, `delete→removed`.

Un host sin `.conf` en la SoT queda fuera del dashboard (ej. `host1`/`host2`,
que son hosts de prueba, no equipos de red monitoreados). Un host con SoT
pero sin extract reciente devuelve estado **`no-data`** (tercer estado además
de `sync`/`drift` — ver Paso 8).

Se creó `03_Codigo_Fuente/src/netenforcer/dashboard/api.py` con FastAPI,
CORS habilitado para `http://localhost:5173`, y dos endpoints:

```powershell
cd 03_Codigo_Fuente
.\venv\Scripts\python.exe -m uvicorn netenforcer.dashboard.api:app --reload --port 8000
```

- `GET /api/devices` → lista liviana (sin diff) para el sidebar y las stats.
- `GET /api/devices/{id}` → detalle completo con el diff, 404 si no existe.

Probado con `curl` contra el servidor real: JSON con la forma esperada,
cabecera `access-control-allow-origin` presente, 404 en un id inexistente.

---

## 6/8. Frontend conectado, con estados de carga y error — ✅ hecho (2026-08-30)

`App.jsx` ya no usa `mockDevices`. Dos hooks (`useDevices`, `useDeviceDetail`)
hacen `fetch` a `http://localhost:8000` — uno para la lista (al montar), otro
para el detalle (cada vez que cambia el equipo seleccionado). Estados
cubiertos:

- **Cargando lista / cargando detalle:** spinner (`Loader2` de lucide-react).
- **API no responde:** pantalla completa con el comando exacto para levantar
  `uvicorn`, en vez de una página en blanco.
- **Detalle no carga:** mensaje puntual sin tumbar el resto de la UI.
- **`no-data`** (host con SoT pero sin extract): mensaje explícito con el
  comando `netenforcer extract --host <id>` sugerido, en vez de mostrarlo
  como si estuviera sincronizado.

El panel de "Análisis del Impacto" perdió el texto específico hardcodeado
por dispositivo (el que hablaba de `FW-PERIMETRAL` y `vlan 999`) porque esa
narrativa era propia de los datos de ejemplo, no algo que el `diff_engine`
real pueda generar; se reemplazó por un conteo genérico de líneas fuera de
la SoT.

---

## 9. Cerrar el ciclo — ✅ hecho (2026-08-30)

- `pytest tests/dashboard -q` (5 tests) y el suite completo (13 tests)
  verificados en verde.
- `pydantic-settings` (usada por `config/settings.py` pero ausente de
  `requirements.txt`) se agregó al archivo — era un hueco preexistente, no
  algo nuevo de esta tarea.
- `09_Planificacion/BITACORA.md` actualizada con el detalle completo.
- `09_Planificacion/PROMPT_MAESTRO.md` §3/§4/§9 actualizado con el stack real
  del dashboard (React+Vite+FastAPI) — **pendiente ratificarlo con el equipo**
  (Cristian, Constanza, Giovanni), no es una decisión unilateral definitiva.

> **Verificación visual — ✅ confirmada por Isidora (2026-08-30).** El primer
> intento falló por un problema de PowerShell (ver entrada de bitácora
> "Fix comando uvicorn en PowerShell"); con el comando corregido, ambos
> servidores levantan y el dashboard carga en el navegador mostrando el
> inventario de equipos.
>
> ```powershell
> # Terminal 1
> cd 03_Codigo_Fuente
> .\venv\Scripts\python.exe -m uvicorn netenforcer.dashboard.api:app --reload --port 8000
>
> # Terminal 2
> cd 03_Codigo_Fuente/dashboard-frontend
> npm run dev
> ```
>
> Con el lab parado se ven los 5 equipos en gris (`no-data`) — es lo
> esperado. Para ver `sync`/`drift` de verdad hace falta levantar el lab
> (local o AWS) y correr `netenforcer extract --all`.

**Con esto, la base full-stack del dashboard (Fase 5) queda operativa de
punta a punta:** inventario → SoT → extract → diff → API → UI. Lo que sigue
ya no es "arrancar el dashboard" sino iterar sobre él — ver la sección
siguiente.

---

## Qué sigue después de esta guía

Ideas para continuar, sin comprometerte a ninguna todavía:

- **Ver drift real:** levantar el lab (local o EC2 AWS) y correr
  `netenforcer extract --all` para que el dashboard muestre `sync`/`drift`
  de verdad en vez de `no-data`.
- **Pulir UX:** confirmación antes de un futuro botón de rollback, manejo de
  muchos equipos en drift a la vez, quizás un indicador de "actualizado hace
  X minutos".
- **Cerrar la decisión de stack pendiente:** ratificar con el equipo el
  cambio a React+Vite+FastAPI documentado en `PROMPT_MAESTRO.md`.
- **Fase 6 (Remediación):** el botón "Auto-Remediar" sigue sin lógica —
  cuando se aborde, probablemente viva en `netenforcer/remediacion/` y se
  exponga como otro endpoint de esta misma API.

---

## Glosario

**Frontend** — la parte de la aplicación que corre en el navegador del usuario; lo que se ve y con lo que se interactúa (tu componente React).

**Backend** — la parte que corre en un servidor, procesa lógica y datos, y responde a peticiones. Aquí es FastAPI leyendo el resultado del `diff_engine`.

**Full-stack** — trabajar tanto en frontend como en backend, y en cómo se conectan entre sí.

**API (Application Programming Interface)** — el "contrato" de comunicación entre frontend y backend: qué URLs existen, qué reciben, qué devuelven. Aquí es una API REST que habla JSON.

**REST / endpoint** — un estilo de API donde cada URL ("endpoint") representa un recurso. `GET /api/devices` es un endpoint que devuelve la lista de equipos.

**JSON** — formato de texto para intercambiar datos estructurados (objetos, listas) entre backend y frontend. Es lo que viaja por la API.

**FastAPI** — framework de Python para construir APIs web rápidamente, con validación automática de datos. Ya está en `requirements.txt` del proyecto.

**uvicorn** — el servidor que efectivamente ejecuta la aplicación FastAPI y la deja escuchando en un puerto (ej. 8000).

**venv (entorno virtual)** — una copia aislada del intérprete de Python con sus propias librerías instaladas, separada de las del sistema. Cada proyecto Python trae la suya (`03_Codigo_Fuente/venv/`) para no mezclar versiones de dependencias entre proyectos.

**pytest** — el framework de tests que ya usa el proyecto (`03_Codigo_Fuente/tests/`). `tmp_path` es una utilidad suya que crea una carpeta temporal por test, útil para simular archivos de inventario/SoT sin tocar el repo real.

**React** — librería de JavaScript para construir interfaces de usuario a partir de "componentes" reutilizables (como tu `App.jsx`).

**Componente** — una pieza de UI en React, escrita como función que devuelve JSX (HTML mezclado con JavaScript). Tu maqueta completa hoy es un solo componente (`App`).

**JSX** — la sintaxis que permite escribir algo parecido a HTML dentro de código JavaScript/React (ej. `<div className="...">`).

**Hook (`useState`, `useEffect`)** — funciones especiales de React. `useState` guarda datos que cambian con el tiempo (ej. qué equipo está seleccionado); `useEffect` ejecuta código en momentos específicos (ej. "al cargar el componente, pide los datos al backend").

**Vite** — herramienta moderna que arma un proyecto React, lo compila y lo sirve en desarrollo con recarga instantánea. Reemplaza a herramientas más antiguas como Create React App.

**npm (Node Package Manager)** — gestor de paquetes de JavaScript; instala librerías (como `lucide-react`) y ejecuta scripts del proyecto (`npm run dev`).

**Node.js** — entorno que permite ejecutar JavaScript fuera del navegador; necesario para correr las herramientas de build (Vite, npm) aunque el resultado final corra en el navegador.

**Tailwind CSS** — framework de CSS por "clases utilitarias" (`bg-slate-900`, `rounded-lg`) en vez de escribir hojas de estilo separadas. Es el que le da todo el look a tu maqueta.

**CORS (Cross-Origin Resource Sharing)** — mecanismo de seguridad del navegador que bloquea por defecto que una página en un puerto/dominio llame a una API en otro. Hay que habilitarlo explícitamente en FastAPI para que React (puerto 5173) pueda llamar a la API (puerto 8000) en desarrollo.

**Fetch / `fetch()`** — función de JavaScript para hacer peticiones HTTP desde el navegador (ej. pedirle datos a la API).

**Estado de carga (loading state)** — la UI mientras se espera una respuesta de red; evita que la pantalla se vea "rota" o vacía mientras llegan los datos.

**Mock data** — datos falsos/de ejemplo usados para desarrollar la interfaz antes de tener datos reales conectados (lo que ya tienes en `mockDevices`).

**Drift** — término del propio proyecto: desviación entre la configuración real de un equipo (`running-config`) y la aprobada en el Source of Truth.

**LCS (Longest Common Subsequence)** — el algoritmo que usa `diff_engine/lcs.py` para encontrar qué líneas se mantienen iguales entre dos configuraciones y, por diferencia, cuáles se agregaron o eliminaron.

**Source of Truth (SoT)** — la configuración aprobada y versionada en Git (`04_Source_of_Truth/`), contra la que se compara cada equipo.
