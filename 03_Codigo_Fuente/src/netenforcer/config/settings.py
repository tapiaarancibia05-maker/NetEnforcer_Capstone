"""Ajustes de NetEnforcer leídos desde `.env` (Pydantic Settings).

Las credenciales no se hardcodean: viven en variables de entorno.
"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_CODE_ROOT = Path(__file__).resolve().parents[3]
_REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Parámetros de runtime del extractor.

    Attributes:
        lab_username: Usuario SSH del laboratorio.
        lab_password: Contraseña SSH.
        lab_enable_password: Enable secret (si aplica).
        extracted_configs_dir: Directorio de salida de running-config.
        nornir_inventory_dir: Carpeta con hosts/groups/defaults YAML.
        sot_dir: Carpeta SoT FRR (`04_Source_of_Truth/frr`).
        sot_root: Raíz del SoT (`04_Source_of_Truth/`).
    """

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _CODE_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    lab_username: str = "admin"
    lab_password: str = "admin"
    lab_enable_password: str = ""
    extracted_configs_dir: Path = _CODE_ROOT / "extracted_configs"
    nornir_inventory_dir: Path = _CODE_ROOT / "config" / "inventory"
    sot_root: Path = _REPO_ROOT / "04_Source_of_Truth"
    sot_dir: Path = _REPO_ROOT / "04_Source_of_Truth" / "frr"
    state_dir: Path = _CODE_ROOT / "var" / "netenforcer"
    syslog_container: str = "clab-netenforcer-dev-syslog"
    dashboard_cors_origins: str = "http://localhost:5173"
    meraki_api_key: str = ""
    meraki_base_url: str = "https://api.meraki.com/api/v1"
    # Si se define (MERAKI_ORG_ID), el extractor solo lee esa organización (evita mezclar orgs).
    meraki_org_id: str = ""
    # Red Meraki del lab (MERAKI_NETWORK_ID); usada p. ej. en rollback de mx-port.
    meraki_network_id: str = ""
    # "api" sin túnel (QA, plan C): el dashboard muestra el estado de la lectura por API.
    meraki_modo: str = ""
    # Ritmo y tope del cliente Meraki: la org admite 10 req/s compartidas por todas las apps.
    meraki_max_rps: float = 5.0
    meraki_max_requests: int = 500
    # "qa" = sandbox (topo HA, SoT rama qa/sot); vacío/"prd" = Laboratorio Productivo (PRD).
    netenforcer_ambiente: str = ""
    # DSN Postgres del historial auxiliar de promotes (db-sot detrás de fw1).
    # Vacío = no registrar. Ejemplo lab: postgresql://netenforcer:...@172.20.20.42:5432/sot_history
    sot_history_dsn: str = ""
    # Acceso al dashboard. Vacío = sin login; "local" = clave en db-sot; "radius" = módulo AAA.
    auth_provider: str = ""
    # Base de usuarios; vacío = misma de sot_history_dsn.
    auth_dsn: str = ""
    # Clave Fernet para cifrar los secretos MFA. Solo en .env, nunca en Git.
    auth_secret_key: str = ""
    # False solo para probar por HTTP en localhost.
    auth_cookie_secure: bool = True
    # Archivo de root con el token de lectura de procesos locales (consola R4). Nunca en Git.
    auth_service_token_file: str = ""
    # Commit de Actualizar SoT en Git (PRD: prd/sot). Vacío = no se hace commit (solo disco).
    sot_push_branch: str = ""
    sot_push_repo: str = "git@github.com:tapiaarancibia05-maker/NetEnforcer_Capstone.git"
    # Deploy key de escritura (archivo de root en la EC2, nunca en Git).
    sot_push_key: str = ""
    # Alertas del OE4. Vacío = apagadas; "telegram" (lab) o "teams" (Workflows de Microsoft 365).
    alert_channel: str = ""
    # Severidad mínima que se avisa: "low", "medium" o "high".
    alert_min_severity: str = "medium"
    # Segundos que el aviso espera al usuario del cambio antes de salir «en búsqueda».
    alert_wait_seconds: int = 60
    # Bot y grupo de Telegram. Solo en .env de la EC2, nunca en Git.
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    # URL del flujo de Teams (Workflows). Solo en .env.
    teams_workflow_url: str = ""
    # URL pública del NOC que va en el aviso (nombre de dominio, nunca la IP pública).
    noc_public_url: str = ""
    # Ventanas de mantenimiento; vacío = <sot_root>/mantenimientos.yaml.
    maintenance_file: str = ""

    @property
    def maintenance_path(self) -> Path:
        """Archivo de ventanas de mantenimiento (pieza B del OE4)."""
        if self.maintenance_file.strip():
            return Path(self.maintenance_file.strip())
        return self.sot_root / "mantenimientos.yaml"

    @property
    def attribution_json_path(self) -> Path:
        """Ruta del ultimo informe de atribucion (pipeline / API)."""
        return self.state_dir / "attribution" / "latest.json"

    def cors_origin_list(self) -> list[str]:
        """Origenes CORS separados por coma."""
        return [o.strip() for o in self.dashboard_cors_origins.split(",") if o.strip()]


def get_settings() -> Settings:
    """Carga settings desde el entorno.

    Returns:
        Instancia de `Settings`.
    """
    return Settings()
