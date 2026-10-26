# Integración continua y estrategia de pruebas — NetEnforcer

> Responsable: Giovanni Borzone (R4). Versión 1.0 · 26-10-2026.

La integración continua (CI = Continuous Integration) corre en GitHub Actions
(`.github/workflows/ci.yml`, copia en `06_CI_CD/github_actions/ci.yml`) en cada PR (Pull
Request, solicitud de integración) y en cada push a `main` (rama principal).

## 1. Qué verifica la CI

| Paso | Herramienta | Qué hace | Falla si… |
|------|-------------|----------|-----------|
| Formato | black 24.4.2 | Revisa que el código tenga el formato acordado (100 columnas) | Algún archivo no cumple el formato |
| Estilo | flake8 7.1.0 | Detecta errores de estilo y de programación | Hay un error de estilo |
| Pruebas | pytest (Python 3.10 y 3.11) | Ejecuta las pruebas automáticas del motor | Alguna prueba falla |
| Cobertura | pytest-cov | Mide qué porcentaje del código recorren las pruebas | **La cobertura total baja del 80 %** |

El umbral está en `03_Codigo_Fuente/pyproject.toml` (`--cov-fail-under=80`), así que se aplica
igual en la CI y al correr `pytest` en local.

## 2. Metas de cobertura

| Parte del código | Meta | Estado al 26-10-2026 |
|------------------|------|----------------------|
| Total del motor | ≥ 80 % (obligatorio en la CI) | 82 % |
| Núcleo del motor: `diff_engine/` (`compare`, `lcs`, `classify`, `normalize`) | 100 % | 100 % |
| Fuente de verdad y pipeline (`config/sot_registry`, `pipeline/run`) | 100 % | 100 % |

El núcleo decide si hay desviación y con qué severidad: un error ahí cambia lo que ve el
operador. Por eso se exige el 100 % en esa parte y no en todo el código.

## 3. Qué no se prueba en la CI y dónde se valida

La CI usa solo datos simulados: **nunca** se conecta a los equipos reales, a la API de Meraki ni
al túnel IPsec. Por eso tienen cobertura menor las partes que hablan con los equipos:

| Módulo | Por qué no se cubre en la CI | Dónde se valida |
|--------|------------------------------|-----------------|
| `extractor/runner.py`, `extractor/docker_exec.py` | Abren conexiones con Nornir y `docker exec` hacia los contenedores del laboratorio | Pruebas de drift en QA (Quality Assurance, EC2 `netenforcer-sandbox`) con los equipos reales |
| `extractor/meraki.py` (ramas de error) | Respuestas reales de la Dashboard API (límite de solicitudes, fallas de red) | Lectura de Meraki en QA y registro del pipeline |
| `dashboard/topology_service.py` | Lee el laboratorio en ejecución (Containerlab, OSPF) | Revisión del dashboard en QA |

Las pruebas de drift siguen el procedimiento de la guía R4 (avisar, foto inicial, inyectar,
medir, revertir y registrar) y el catálogo `07_Pruebas/Casos_Prueba/CATALOGO_ESCENARIOS_DRIFT.md`.

## 4. Cómo correr lo mismo que la CI en local

```bash
cd 03_Codigo_Fuente
black --check --line-length 100 src tests
flake8 --max-line-length 100 src tests
pytest            # incluye la cobertura y el umbral del 80 %
```

**Siglas:** API = Application Programming Interface (interfaz de programación) · EC2 = Elastic
Compute Cloud (servidor de AWS) · IPsec = Internet Protocol Security · OSPF = Open Shortest Path
First.
