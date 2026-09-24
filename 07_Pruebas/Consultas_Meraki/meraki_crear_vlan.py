"""
meraki_crear_vlan.py

Script de laboratorio para NetEnforcer (capstone Isidora Jaramillo).

A DIFERENCIA de meraki_lab_test.py (que es 100% solo lectura), este script
SI escribe/modifica configuracion real en el MX de la red trial:

  1. Habilita VLANs en la red (PUT /networks/{networkId}/appliance/vlans/settings)
     si todavia no estan habilitadas. Meraki migra automaticamente la LAN
     unica existente a VLAN 1.
  2. Crea una VLAN nueva (POST /networks/{networkId}/appliance/vlans) con:
       - id     = 10
       - name   = "Prueba_isi"
       - subnet = "192.168.10.0/24"
       - applianceIp = "192.168.10.1"
  3. Vuelve a leer las VLANs (GET) como verificacion de que quedo creada.

Deja evidencia (request/response/resumen) en una subcarpeta numerada dentro
de 07_Pruebas/Consultas_Meraki/, igual que las consultas de solo lectura.

La API key se lee EXCLUSIVAMENTE desde MERAKI_API_KEY (via .env local,
ignorado por git). Nunca se hardcodea ni se imprime.

Uso:
    python meraki_crear_vlan.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from meraki_lab_test import get_client  # noqa: E402

import meraki  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent

NETWORK_ID = "N_3893924827815219885"  # NetEnforcer_Duoc (ver 02_networks/)
VLAN_ID = 10
VLAN_NAME = "Prueba_isi"
VLAN_SUBNET = "192.168.10.0/24"
VLAN_APPLIANCE_IP = "192.168.10.1"


def save_evidence(
    folder_name: str,
    steps: list[dict[str, Any]],
    resumen: str,
) -> Path:
    out_dir = BASE_DIR / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)

    request_lines = [
        f"Fecha/hora (UTC): {datetime.now(timezone.utc).isoformat()}",
        "Autenticacion: header 'X-Cisco-Meraki-API-Key' (valor NO incluido en esta evidencia)",
        "",
        "Esta operacion escribe/modifica configuracion real (no es solo lectura).",
        "Pasos ejecutados, en orden:",
    ]
    for i, step in enumerate(steps, start=1):
        request_lines.append(f"\n{i}. {step['method']} {step['endpoint']}")
        if step.get("params"):
            request_lines.append("   Parametros/body:")
            for k, v in step["params"].items():
                request_lines.append(f"     {k} = {v}")

    (out_dir / "request.txt").write_text(
        "\n".join(request_lines) + "\n", encoding="utf-8"
    )

    responses = {step["endpoint"] + f" ({step['method']})": step["response"] for step in steps}
    (out_dir / "response.json").write_text(
        json.dumps(responses, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    (out_dir / "resumen.txt").write_text(resumen.strip() + "\n", encoding="utf-8")

    print(f"  -> Guardado en {out_dir.relative_to(BASE_DIR.parent.parent)}")
    return out_dir


def main() -> None:
    dashboard = get_client()
    steps: list[dict[str, Any]] = []

    print("1/3 GET /networks/{networkId}/appliance/vlans/settings (estado actual)")
    settings = dashboard.appliance.getNetworkApplianceVlansSettings(NETWORK_ID)
    steps.append(
        {
            "method": "GET",
            "endpoint": "/networks/{networkId}/appliance/vlans/settings",
            "params": {"networkId": NETWORK_ID},
            "response": settings,
        }
    )
    print(f"  vlansEnabled actual = {settings.get('vlansEnabled')}")

    if not settings.get("vlansEnabled"):
        print("2/3 PUT /networks/{networkId}/appliance/vlans/settings (vlansEnabled=true)")
        updated_settings = dashboard.appliance.updateNetworkApplianceVlansSettings(
            NETWORK_ID, vlansEnabled=True
        )
        steps.append(
            {
                "method": "PUT",
                "endpoint": "/networks/{networkId}/appliance/vlans/settings",
                "params": {"networkId": NETWORK_ID, "vlansEnabled": True},
                "response": updated_settings,
            }
        )
    else:
        print("2/3 omitido: VLANs ya estaban habilitadas.")
        updated_settings = settings

    print(f"3/3 POST /networks/{{networkId}}/appliance/vlans (crear VLAN {VLAN_ID} '{VLAN_NAME}')")
    try:
        nueva_vlan = dashboard.appliance.createNetworkApplianceVlan(
            NETWORK_ID,
            str(VLAN_ID),
            name=VLAN_NAME,
            subnet=VLAN_SUBNET,
            applianceIp=VLAN_APPLIANCE_IP,
        )
        steps.append(
            {
                "method": "POST",
                "endpoint": "/networks/{networkId}/appliance/vlans",
                "params": {
                    "networkId": NETWORK_ID,
                    "id": VLAN_ID,
                    "name": VLAN_NAME,
                    "subnet": VLAN_SUBNET,
                    "applianceIp": VLAN_APPLIANCE_IP,
                },
                "response": nueva_vlan,
            }
        )
    except meraki.APIError as exc:
        print(f"  ERROR creando la VLAN: {exc}")
        steps.append(
            {
                "method": "POST",
                "endpoint": "/networks/{networkId}/appliance/vlans",
                "params": {
                    "networkId": NETWORK_ID,
                    "id": VLAN_ID,
                    "name": VLAN_NAME,
                    "subnet": VLAN_SUBNET,
                    "applianceIp": VLAN_APPLIANCE_IP,
                },
                "response": {"error": str(exc)},
            }
        )
        nueva_vlan = None

    print("Verificacion: GET /networks/{networkId}/appliance/vlans")
    vlans_actuales = dashboard.appliance.getNetworkApplianceVlans(NETWORK_ID)
    steps.append(
        {
            "method": "GET",
            "endpoint": "/networks/{networkId}/appliance/vlans (verificacion)",
            "params": {"networkId": NETWORK_ID},
            "response": vlans_actuales,
        }
    )

    creada = any(str(v.get("id")) == str(VLAN_ID) for v in vlans_actuales)
    resumen_lineas = [
        f"Estado inicial: vlansEnabled = {settings.get('vlansEnabled')}.",
    ]
    if not settings.get("vlansEnabled"):
        resumen_lineas.append(
            f"Se habilito el modo VLANs en la red (vlansEnabled=true). "
            f"Meraki convirtio automaticamente la LAN unica anterior "
            f"(192.168.128.0/24) en VLAN 1."
        )
    if nueva_vlan:
        resumen_lineas.append(
            f"Se creo la VLAN {VLAN_ID} '{VLAN_NAME}' con subred {VLAN_SUBNET} "
            f"y gateway {VLAN_APPLIANCE_IP}."
        )
    else:
        resumen_lineas.append("La creacion de la VLAN fallo (ver response.json / error).")
    resumen_lineas.append(
        f"\nVerificacion (GET /appliance/vlans): la red tiene ahora "
        f"{len(vlans_actuales)} VLAN(s): "
        + ", ".join(f"{v.get('id')}={v.get('name')}" for v in vlans_actuales)
    )
    resumen_lineas.append(
        "\nLa VLAN "
        + ("SI" if creada else "NO")
        + f" aparece en la respuesta con id={VLAN_ID}. Para confirmacion visual, "
        "revisar el dashboard de Meraki: Network-wide / Security & SD-WAN > "
        "Addressing & VLANs."
    )

    save_evidence("09_crear_vlan_prueba_isi", steps, "\n".join(resumen_lineas))

    print("\nListo.")
    if creada:
        print(f"VLAN '{VLAN_NAME}' (id={VLAN_ID}) creada correctamente.")
        print(
            "Verificala en el dashboard: Network-wide > Security & SD-WAN > "
            "Addressing & VLANs."
        )
    else:
        print("La VLAN NO quedo creada. Revisa el error en response.json.")


if __name__ == "__main__":
    main()
