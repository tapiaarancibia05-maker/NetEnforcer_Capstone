# Prompt inicial para Cursor — Setup Sprint 1 (R2 + Integración)

**Uso:** copia el bloque completo entre las líneas de separación y pégalo en el chat de Cursor cuando abras el proyecto por primera vez. Cursor ya tiene el `.cursorrules` con tu contexto, así que puede ir directo al plan.

---

```
Hola. Soy Cristian Tapia, R2 (Automatización + Integración) del proyecto NetEnforcer. 
Voy a arrancar el desarrollo del núcleo del sistema con un laboratorio de desarrollo
local en mi PC (Windows), sin depender aún de la infraestructura cloud que está
definiendo el resto del equipo.

OBJETIVO DE ESTA SESIÓN
Dejar el entorno de desarrollo completo, un lab local de 3 dispositivos virtualizados
levantado con Containerlab, y el primer script Python que se conecta a esos
dispositivos con Nornir + Netmiko y extrae su running-config. Todo committeado al
repositorio GitHub `netenforcer`.

Trabajaremos en la carpeta `C:\Users\tapia\Documentos\NetEnforcer_Capstone`.

REGLAS DE TRABAJO
- Antes de instalar algo, verifica si ya está instalado y me lo confirmas.
- Muéstrame los comandos que vas a ejecutar antes de correrlos.
- Después de cada paso importante, ejecuta una validación (comando corto que confirme
  que salió bien) y me dices el resultado.
- Si un paso falla, no sigas al siguiente. Explícame el error y propone una solución.
- Todo el código Python debe cumplir el `.cursorrules` (PEP 8, Black, type hints,
  docstrings en español estilo Google, logging estructurado).

PLAN DE TRABAJO (en este orden)

FASE 1: Verificación del entorno
1. Verifica que Python 3.10+ esté instalado (`python --version`).
2. Verifica que Git esté instalado (`git --version`) y configurado
   (`git config --global user.name` y `user.email`).
3. Verifica que Docker Desktop esté instalado y corriendo (`docker --version` y
   `docker ps`).
4. Verifica que WSL2 esté disponible (`wsl --status`), ya que Containerlab requiere
   Linux (recomendamos correrlo dentro de WSL2 con distro Ubuntu).
5. Reporta el estado de cada uno. Si falta algo, dame el comando o link para instalarlo
   y espera mi confirmación antes de seguir.

FASE 2: Setup de WSL2 + Containerlab
6. Si WSL2 con Ubuntu no está instalado, guíame para instalarlo
   (`wsl --install -d Ubuntu-22.04`).
7. Dentro de WSL2 Ubuntu, instala Containerlab con el script oficial:
   `bash -c "$(curl -sL https://get.containerlab.dev)"`.
8. Verifica con `containerlab version`.

FASE 3: Estructura Python del proyecto
Trabaja dentro de `03_Codigo_Fuente/` que ya existe en el repo. Genera:

9. `pyproject.toml` con configuración para:
   - Nombre: `netenforcer`
   - Python: >=3.10
   - Black (line-length 100)
   - Flake8 (max-line-length 100)
   - Pytest con cobertura
   - Dependencias base: nornir, nornir-netmiko, nornir-napalm, nornir-utils, netmiko,
     napalm, pyyaml, rich, python-dotenv, pytest, pytest-cov, black, flake8, mypy
10. Estructura de módulos con `__init__.py` en:
    - `src/netenforcer/__init__.py` (version `__version__ = "0.1.0"`)
    - `src/netenforcer/extractor/__init__.py`
    - `src/netenforcer/diff_engine/__init__.py`
    - `src/netenforcer/alertas/__init__.py`
    - `src/netenforcer/remediacion/__init__.py`
    - `src/netenforcer/dashboard/__init__.py`
    - `tests/__init__.py`
    - `tests/conftest.py` (fixtures compartidas de pytest)
11. `src/netenforcer/utils/logging_config.py` — configuración centralizada de logging
    con `rich.logging.RichHandler`.
12. `src/netenforcer/config/settings.py` — carga configuración desde `.env` y YAML,
    con Pydantic Settings.
13. `README.md` dentro de `03_Codigo_Fuente/` con instrucciones de instalación,
    activación del virtualenv y comandos comunes (`make lint`, `make test`, `make run`).

FASE 4: Laboratorio local con Containerlab
Trabaja dentro de `05_Laboratorio/`. Crea:

14. `05_Laboratorio/dev/lab.clab.yml` con una topología mínima de desarrollo:
    - 2 × Nokia SR Linux (`ghcr.io/nokia/srlinux:24.7`) como switches L3
    - 2 × FRRouting (`quay.io/frrouting/frr:10.0.0`) como routers
    - 1 × Alpine Linux como host de pruebas
    - Enlaces mínimos para que la topología sea funcional
    - Subred management: 172.20.20.0/24
15. `05_Laboratorio/dev/README.md` con instrucciones para:
    - `sudo containerlab deploy -t lab.clab.yml`
    - `sudo containerlab destroy -t lab.clab.yml`
    - Cómo conectarse por SSH a cada nodo
    - Credenciales por defecto de cada NOS
16. Levanta el lab y valida con:
    - `sudo containerlab inspect -t lab.clab.yml` (debe mostrar los 5 nodos "running")
    - `ssh admin@clab-netenforcer-dev-srl1` (o la IP correspondiente) — debe conectar
    - Reporta el resultado.

FASE 5: Primer script Nornir (extractor v0)
Dentro de `03_Codigo_Fuente/`:

17. `config/inventory/hosts.yaml` — inventario Nornir con los 5 dispositivos del lab
    (usando `containerlab` como hostname y las IPs management).
18. `config/inventory/groups.yaml` — grupos por vendor (srlinux, frr, alpine).
19. `config/inventory/defaults.yaml` — credenciales por defecto (leídas desde `.env`,
    NUNCA hardcodeadas).
20. `.env.example` en la raíz del repo con las variables necesarias (sin valores reales).
21. `src/netenforcer/extractor/base.py` — clase base `ConfigExtractor` con método
    abstracto `extract(nornir_task) -> str` que retorna el running-config como texto.
22. `src/netenforcer/extractor/srlinux.py` — implementación concreta para Nokia SR Linux
    usando Netmiko.
23. `src/netenforcer/extractor/frr.py` — implementación concreta para FRRouting.
24. `src/netenforcer/main.py` — CLI con Click que expone comando
    `netenforcer extract --host <name>` (o `--all`) que ejecuta el extractor y guarda
    los configs extraídos en `extracted_configs/<hostname>_<timestamp>.txt`.
25. Un test unitario básico en `tests/test_extractor.py` que valida la interfaz de la
    clase base con un mock (usa `unittest.mock` o `pytest-mock`).

FASE 6: CI/CD mínimo
Dentro de `06_CI_CD/github_actions/`:

26. `.github/workflows/ci.yml` con:
    - Trigger en push y pull_request
    - Job "lint" que corre Black y Flake8
    - Job "test" que corre pytest con cobertura
    - Python 3.10 y 3.11 en matrix
27. `.github/PULL_REQUEST_TEMPLATE.md` con secciones estándar:
    Descripción, Cambios, Tests, Checklist de PR.

FASE 7: Primer commit y push
28. Verifica que `.gitignore` incluye: `venv/`, `__pycache__/`, `.env`, `extracted_configs/`,
    `*.log`.
29. Ejecuta:
    - `git add .`
    - `git commit -m "feat: setup inicial del proyecto (R2)"`
      Usa Conventional Commits.
    - `git push origin main` (o la rama que hayamos definido)
30. Confirma que el push fue exitoso y que el CI de GitHub Actions se disparó.

CIERRE DE LA SESIÓN
Al terminar, dame un resumen ejecutivo con:
- Qué se instaló/creó.
- Qué comandos puedo ejecutar para levantar todo mañana desde cero.
- Cualquier warning, deuda técnica pendiente o bloqueador para el próximo paso.

Empecemos por la FASE 1. Verifica mi entorno y reporta el estado antes de instalar
nada.
```

---

## Cómo usar este prompt

1. Abre Cursor en la carpeta del proyecto (`C:\Users\tapia\Documentos\NetEnforcer_Capstone`).
2. Verifica que el `.cursorrules` esté siendo detectado (ícono en la barra inferior).
3. Abre el chat de Cursor (`Ctrl + L`).
4. Copia el bloque completo entre las líneas horizontales y pégalo.
5. Cursor irá ejecutando fase por fase, pidiendo tu confirmación en pasos críticos.

## Alternativas si algún paso falla

- **Docker Desktop no arranca:** verifica que la virtualización esté habilitada en la BIOS
  (Intel VT-x o AMD-V) y que Hyper-V esté activo en Windows Features.
- **WSL2 no se puede instalar:** requiere Windows 10 versión 2004+ o Windows 11. Verifica
  con `winver`.
- **`ghcr.io/nokia/srlinux` da 403:** hacer `docker login ghcr.io` primero
  (usar Personal Access Token de GitHub con permiso `read:packages`).
- **Puertos SSH del lab no accesibles desde Windows:** los containers de containerlab
  quedan en la red interna de WSL2. Desde Windows accede vía `wsl -d Ubuntu-22.04`
  y luego desde ahí haces el SSH.

## Tiempo estimado

- Instalaciones (Fase 1-2): 30-60 min según qué tengas ya instalado.
- Estructura Python (Fase 3): 15-20 min.
- Lab Containerlab (Fase 4): 20-30 min (primera vez baja imágenes ~1 GB).
- Extractor Nornir (Fase 5): 30-40 min.
- CI/CD y push (Fase 6-7): 15-20 min.

**Total:** una tarde de trabajo. Al final tienes el proyecto arrancando, con código real, lab funcional y CI verde en GitHub.
