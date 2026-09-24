"""
meraki_lab_test.py

Script de laboratorio para NetEnforcer (capstone Isidora Jaramillo).

Ejecuta, en orden, un conjunto de consultas de SOLO LECTURA contra la API de
Meraki Dashboard usando el SDK oficial "meraki", y deja evidencia de cada
consulta (request, response y un resumen en lenguaje simple) dentro de
subcarpetas numeradas de 07_Pruebas/Consultas_Meraki/.

No modifica NINGUNA configuracion en Meraki: todas las llamadas son GET.

La API key se lee EXCLUSIVAMENTE desde la variable de entorno
MERAKI_API_KEY. Este script nunca la imprime, nunca la escribe a disco y
nunca la hardcodea. Si no esta definida, el script termina sin hacer nada.

Uso:
    python meraki_lab_test.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import meraki
except ImportError:
    print(
        "ERROR: no esta instalado el SDK 'meraki'. Instalalo con:\n"
        "    pip install meraki"
    )
    sys.exit(1)

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent  # 07_Pruebas/Consultas_Meraki -> raiz del repo
ENV_FILE = REPO_ROOT / ".env"


def get_api_key() -> str:
    # Carga variables desde .env (si existe) SIN pisar una que ya este
    # definida en el entorno. El archivo .env esta en .gitignore y nunca
    # se sube al repositorio; este script nunca escribe ni imprime su valor.
    if load_dotenv is not None and ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE, override=False)

    api_key = os.environ.get("MERAKI_API_KEY")
    if not api_key:
        print(
            "ERROR: MERAKI_API_KEY no esta definida ni en el entorno ni en "
            f"{ENV_FILE}. Definela antes de ejecutar el script, por ejemplo:\n"
            "  - Copia .env.example a .env en la raiz del repo y completa "
            "MERAKI_API_KEY=... (ese archivo ya esta en .gitignore), o\n"
            "  PowerShell:  $env:MERAKI_API_KEY = '...'\n"
            "  Bash:        export MERAKI_API_KEY='...'\n"
            "El script no continua sin ella."
        )
        sys.exit(1)
    return api_key


def get_client() -> "meraki.DashboardAPI":
    api_key = get_api_key()
    # output_log=False y print_console=False: evitamos que el SDK escriba
    # logs a disco o a consola (esos logs podrian incluir la API key en los
    # headers de cada request).
    return meraki.DashboardAPI(
        api_key=api_key,
        output_log=False,
        print_console=False,
        suppress_logging=True,
        caller="NetEnforcerCapstone/1.0 IsidoraJaramillo",
    )


def save_query(
    folder_name: str,
    method: str,
    endpoint_template: str,
    params: dict[str, Any] | None,
    response: Any,
    resumen: str,
) -> Path:
    """Guarda request.txt, response.json y resumen.txt para una consulta."""
    out_dir = BASE_DIR / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)

    request_lines = [
        f"Metodo: {method}",
        f"Endpoint: {endpoint_template}",
        f"Fecha/hora (UTC): {datetime.now(timezone.utc).isoformat()}",
        "Autenticacion: header 'X-Cisco-Meraki-API-Key' (valor NO incluido en esta evidencia)",
    ]
    if params:
        request_lines.append("Parametros:")
        for key, value in params.items():
            request_lines.append(f"  {key} = {value}")
    else:
        request_lines.append("Parametros: (ninguno)")

    (out_dir / "request.txt").write_text(
        "\n".join(request_lines) + "\n", encoding="utf-8"
    )
    (out_dir / "response.json").write_text(
        json.dumps(response, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    (out_dir / "resumen.txt").write_text(resumen.strip() + "\n", encoding="utf-8")

    print(f"  -> Guardado en {out_dir.relative_to(BASE_DIR.parent.parent)}")
    return out_dir


def resumen_organizations(orgs: list[dict[str, Any]]) -> str:
    lineas = [f"Se encontraron {len(orgs)} organizacion(es) asociadas a esta API key."]
    for org in orgs:
        lineas.append(f"- {org.get('name')} (id={org.get('id')})")
    lineas.append(
        "\nUna 'organizacion' en Meraki es el nivel mas alto de administracion: "
        "agrupa una o mas 'networks' (redes/sitios) y es el nivel donde se "
        "gestionan licencias, administradores y (en este caso) las reglas de "
        "firewall a nivel organizacional."
    )
    return "\n".join(lineas)


def resumen_networks(networks: list[dict[str, Any]]) -> str:
    lineas = [f"La organizacion tiene {len(networks)} network(s) (red/sitio)."]
    for net in networks:
        product_types = ", ".join(net.get("productTypes", []))
        lineas.append(
            f"- {net.get('name')} (id={net.get('id')}), tipos de producto: {product_types}"
        )
    lineas.append(
        "\nUna 'network' en Meraki representa un sitio fisico o logico (ej. una "
        "sucursal). 'productTypes' indica que familias de equipos administra esa "
        "red (appliance=MX, switch=MS/MS130, wireless=APs, etc)."
    )
    return "\n".join(lineas)


def resumen_devices(devices: list[dict[str, Any]]) -> str:
    lineas = [f"La red tiene {len(devices)} dispositivo(s) inventariado(s)."]
    for dev in devices:
        lineas.append(
            f"- {dev.get('name') or '(sin nombre)'} | modelo={dev.get('model')} | "
            f"serial={dev.get('serial')} | mac={dev.get('mac')} | "
            f"lanIp={dev.get('lanIp')}"
        )
    lineas.append(
        "\nEsta lista es el inventario real que Meraki tiene de los equipos "
        "asociados a la red (equivalente, en el mundo API, a lo que en el "
        "capstone se obtiene por SSH/Netmiko para el Catalyst 9200L)."
    )
    return "\n".join(lineas)


def resumen_firewall_rules(rules_response: Any) -> str:
    rules = rules_response.get("rules", []) if isinstance(rules_response, dict) else rules_response
    lineas = [f"Esta red tiene {len(rules)} regla(s) de firewall L3 configuradas (incluye la regla default)."]
    for i, rule in enumerate(rules):
        policy = rule.get("policy")
        protocol = rule.get("protocol")
        src = rule.get("srcCidr")
        src_port = rule.get("srcPort")
        dst = rule.get("destCidr")
        dst_port = rule.get("destPort")
        comment = rule.get("comment") or "(sin comentario)"
        lineas.append(
            f"- Regla {i}: politica={policy}, protocolo={protocol}, "
            f"origen={src}:{src_port} -> destino={dst}:{dst_port} | {comment}"
        )
    lineas.append(
        "\nEstas reglas se evaluan en orden (de arriba hacia abajo); la primera "
        "que coincide con el trafico se aplica. La ultima regla suele ser la "
        "regla 'default' implicita que permite todo el trafico restante."
    )
    return "\n".join(lineas)


def resumen_uplinks(uplinks_response: Any) -> str:
    interfaces = (
        uplinks_response.get("interfaces", {})
        if isinstance(uplinks_response, dict)
        else {}
    )
    lineas = [f"El MX reporta {len(interfaces)} interfaz(ces) de uplink configuradas."]
    for iface_name, iface in interfaces.items():
        enabled = iface.get("enabled")
        vlan_tagging = iface.get("vlanTagging", {})
        svis = iface.get("svis", {})
        lineas.append(f"- {iface_name}: enabled={enabled}, vlanTagging={vlan_tagging}, svis={svis}")
    lineas.append(
        "\nLa configuracion de uplinks define como el MX conecta hacia el "
        "proveedor de internet / red externa (WAN1/WAN2), incluyendo si usa "
        "IP estatica o DHCP y su configuracion de VLAN."
    )
    return "\n".join(lineas)


def resumen_uplink_public_ip(
    statuses: list[dict[str, Any]], devices: list[dict[str, Any]]
) -> str:
    nombres = {d.get("serial"): d.get("name") for d in devices}
    lineas = [
        f"Se reporta el estado de uplinks para {len(statuses)} dispositivo(s) "
        "de la organizacion (equipos con appliance/uplinks, ej. pares HA de MX)."
    ]
    alertas_rol = []
    for dev in statuses:
        serial = dev.get("serial")
        nombre = nombres.get(serial, "(desconocido)")
        ha = dev.get("highAvailability", {})
        rol = ha.get("role")
        lineas.append(
            f"\nDispositivo: {nombre} (serial={serial}, modelo={dev.get('model')}, "
            f"rol HA reportado por la API={rol})"
        )
        nombre_lower = (nombre or "").lower()
        if (rol == "primary" and "secundario" in nombre_lower) or (
            rol == "spare" and "primario" in nombre_lower
        ):
            alertas_rol.append(f"'{nombre}' tiene rol HA real '{rol}'")
        for uplink in dev.get("uplinks", []):
            interfaz = uplink.get("interface")
            status = uplink.get("status")
            ip_publica = uplink.get("publicIp")
            ip_wan = uplink.get("ip")
            gateway = uplink.get("gateway")
            asignada_por = uplink.get("ipAssignedBy")
            lineas.append(
                f"  - {interfaz}: status={status}, IP publica={ip_publica}, "
                f"IP interfaz={ip_wan}, gateway={gateway}, asignada por={asignada_por}"
            )
    lineas.append(
        "\nA diferencia de '/devices/{serial}/appliance/uplinks/settings' (que "
        "muestra la CONFIGURACION que se pidio aplicar), este endpoint muestra "
        "el ESTADO real reportado por el equipo, incluyendo 'publicIp': la IP "
        "publica con la que cada MX realmente sale a internet por cada WAN. "
        "En un par HA, cada MX (primario y secundario) puede reportar su "
        "propia IP publica por interfaz."
    )
    if alertas_rol:
        lineas.append(
            "\nOJO (posible drift entre etiqueta y estado real): "
            + "; ".join(alertas_rol)
            + ". El NOMBRE que el administrador le puso al dispositivo en el "
            "dashboard no necesariamente coincide con su rol HA actual "
            "(primary/spare) segun la API. Para NetEnforcer esto es un buen "
            "ejemplo de por que el 'source of truth' debe basarse en el "
            "estado reportado por el equipo/API y no en el nombre o etiqueta "
            "asignada manualmente."
        )
    return "\n".join(lineas)


def resumen_switch_ports(serial: str, ports: list[dict[str, Any]]) -> str:
    lineas = [f"El switch {serial} tiene {len(ports)} puerto(s) reportados por la API."]
    for port in ports:
        lineas.append(
            f"- Puerto {port.get('portId')}: nombre={port.get('name')}, "
            f"enabled={port.get('enabled')}, type={port.get('type')}, "
            f"vlan={port.get('vlan')}, poe={port.get('poeEnabled')}"
        )
    lineas.append(
        "\nEsta es la configuracion logica de cada puerto (VLAN, PoE, tipo "
        "access/trunk) tal como la ve el dashboard, sin necesidad de SSH/CLI "
        "sobre el switch Meraki."
    )
    return "\n".join(lineas)


def resumen_wireless_ssids(ssids: list[dict[str, Any]]) -> str:
    habilitados = [s for s in ssids if s.get("enabled")]
    lineas = [
        f"La red define {len(ssids)} slot(s) de SSID; {len(habilitados)} "
        "estan habilitados actualmente."
    ]
    for ssid in ssids:
        if not ssid.get("enabled"):
            continue
        lineas.append(
            f"- SSID {ssid.get('number')}: '{ssid.get('name')}', "
            f"auth={ssid.get('authMode')}, visible={ssid.get('visible')}"
        )
    lineas.append(
        "\nMeraki siempre expone 15 slots de SSID por red inalambrica aunque "
        "no esten todos en uso; solo los que tienen enabled=true estan "
        "realmente transmitiendo."
    )
    return "\n".join(lineas)


def main() -> None:
    dashboard = get_client()

    print("1/8 GET /organizations")
    orgs = dashboard.organizations.getOrganizations()
    save_query(
        "01_organizations",
        "GET",
        "/organizations",
        None,
        orgs,
        resumen_organizations(orgs),
    )
    if not orgs:
        print("No hay organizaciones visibles para esta API key. Fin.")
        return
    org_id = orgs[0]["id"]

    print("2/8 GET /organizations/{organizationId}/networks")
    networks = dashboard.organizations.getOrganizationNetworks(org_id)
    save_query(
        "02_networks",
        "GET",
        "/organizations/{organizationId}/networks",
        {"organizationId": org_id},
        networks,
        resumen_networks(networks),
    )
    if not networks:
        print("La organizacion no tiene networks. Fin.")
        return
    network = networks[0]
    network_id = network["id"]
    product_types = network.get("productTypes", [])

    print("3/8 GET /networks/{networkId}/devices")
    devices = dashboard.networks.getNetworkDevices(network_id)
    save_query(
        "03_devices",
        "GET",
        "/networks/{networkId}/devices",
        {"networkId": network_id},
        devices,
        resumen_devices(devices),
    )

    if "appliance" in product_types:
        print("4/8 GET /networks/{networkId}/appliance/firewall/l3FirewallRules")
        try:
            fw_rules = dashboard.appliance.getNetworkApplianceFirewallL3FirewallRules(
                network_id
            )
            save_query(
                "04_firewall_rules",
                "GET",
                "/networks/{networkId}/appliance/firewall/l3FirewallRules",
                {"networkId": network_id},
                fw_rules,
                resumen_firewall_rules(fw_rules),
            )
        except meraki.APIError as exc:
            print(f"  (omitido: {exc})")
    else:
        print("4/8 omitido: la red no tiene productType 'appliance'.")

    mx_serial = next(
        (d["serial"] for d in devices if str(d.get("model", "")).startswith("MX")),
        None,
    )
    if mx_serial:
        print("5/8 GET /devices/{serial}/appliance/uplinks/settings")
        try:
            uplinks = dashboard.appliance.getDeviceApplianceUplinksSettings(mx_serial)
            save_query(
                "05_uplinks",
                "GET",
                "/devices/{serial}/appliance/uplinks/settings",
                {"serial": mx_serial},
                uplinks,
                resumen_uplinks(uplinks),
            )
        except meraki.APIError as exc:
            print(f"  (omitido: {exc})")
    else:
        print("5/8 omitido: no se encontro un MX en el inventario de devices.")

    print("6/8 GET /organizations/{organizationId}/appliance/uplink/statuses")
    try:
        uplink_statuses = dashboard.appliance.getOrganizationApplianceUplinkStatuses(
            org_id, total_pages="all", networkIds=[network_id]
        )
        save_query(
            "06_uplink_public_ip",
            "GET",
            "/organizations/{organizationId}/appliance/uplink/statuses",
            {"organizationId": org_id, "networkIds": [network_id]},
            uplink_statuses,
            resumen_uplink_public_ip(uplink_statuses, devices),
        )
    except meraki.APIError as exc:
        print(f"  (omitido: {exc})")

    switch_serials = [
        d["serial"] for d in devices if str(d.get("model", "")).startswith("MS")
    ]
    if switch_serials:
        print(f"7/8 GET /devices/{{serial}}/switch/ports ({len(switch_serials)} switch(es))")
        for serial in switch_serials:
            try:
                ports = dashboard.switch.getDeviceSwitchPorts(serial)
                save_query(
                    f"07_switch_ports_{serial}",
                    "GET",
                    "/devices/{serial}/switch/ports",
                    {"serial": serial},
                    ports,
                    resumen_switch_ports(serial, ports),
                )
            except meraki.APIError as exc:
                print(f"  (omitido switch {serial}: {exc})")
    else:
        print("7/8 omitido: no hay switches (modelo MS) en el inventario.")

    if "wireless" in product_types:
        print("8/8 GET /networks/{networkId}/wireless/ssids")
        try:
            ssids = dashboard.wireless.getNetworkWirelessSsids(network_id)
            save_query(
                "08_wireless_ssids",
                "GET",
                "/networks/{networkId}/wireless/ssids",
                {"networkId": network_id},
                ssids,
                resumen_wireless_ssids(ssids),
            )
        except meraki.APIError as exc:
            print(f"  (omitido: {exc})")
    else:
        print("8/8 omitido: la red no tiene productType 'wireless'.")

    print("\nListo. Revisa las subcarpetas dentro de 07_Pruebas/Consultas_Meraki/")
    print("Recuerda: falta generar/actualizar README.md con la bitacora final.")


if __name__ == "__main__":
    main()
