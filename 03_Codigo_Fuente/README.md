# NetEnforcer — código fuente

Motor Python del pipeline (extractor Nornir, diff, alertas, remediación, dashboard).

## Requisitos

- Python 3.10+ (recomendado 3.11 o 3.12; 3.14 puede fallar con Netmiko)
- Laboratorio Containerlab en `../05_Laboratorio/dev/` (opcional para extraer configs reales)

## Instalación

Desde esta carpeta:

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / WSL

pip install -e ".[dev]"
```

Copia `.env.example` (raíz del repo) a `.env` y ajusta credenciales.

## Comandos

Ver guía paso a paso: [`../07_Pruebas/CLI_PASO_A_PASO.md`](../07_Pruebas/CLI_PASO_A_PASO.md)

```bash
make lint
make test
make run
```

Equivalente:

```bash
black --check --line-length 100 src tests
flake8 --max-line-length 100 src tests
pytest
netenforcer extract --all    # solo lab local Docker
netenforcer extract --host r1
netenforcer diff --all         # r1-r4, sw1, fw1
netenforcer diff --host fw1
```

Prueba contra lab AWS (extract SSM + diff):

```powershell
cd ..\07_Pruebas
.\probar-cli.ps1
```

Los running-config se guardan en `extracted_configs/` (ignorado por Git).
