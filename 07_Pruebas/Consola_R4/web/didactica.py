"""Modo estudio: qué hace cada opción, por qué, qué norma lo pide y el comando equivalente.

Los textos siguen la regla del proyecto: cada sigla con su significado. El glosario alimenta los
textos emergentes (tooltips) de la página.
"""

from __future__ import annotations

from typing import Any

OPCIONES: dict[str, dict[str, Any]] = {
    "inicio": {
        "numero": "1",
        "titulo": "Inicio de sesión",
        "que": "Trae los cambios de GitHub, marca los commits que entraron a main sin PR o con "
        "atribución de IA, muestra los mensajes del equipo que traen esos commits y tu buzón, y "
        "resume las EC2, Meraki y el tablero. Al final anota el inicio en la nota de sesión.",
        "por_que": "Antes de trabajar hay que saber qué cambió el equipo y en qué estado está la "
        "infraestructura. Revisar los mensajes antes de poner tu rama al día es una regla del "
        "equipo.",
        "normas": "PMBOK 7.ª ed. (gestión de la configuración y de las comunicaciones); "
        "NCG 278 (trazabilidad de los cambios).",
        "comando": "git fetch origin · git log main..origin/main · "
        "git diff r4/giovanni...origin/main -- 09_Planificacion/Mensajes_Equipo",
    },
    "ec2": {
        "numero": "2",
        "titulo": "Estado de las EC2",
        "que": "Muestra si QA (sandbox) y PRD (lab) están encendidas, quién hizo el último "
        "encendido o apagado (CloudTrail) y permite encender o apagar QA con confirmación.",
        "por_que": "Para no apagar una instancia que otro rol está usando y para no gastar "
        "créditos de AWS (vencen el 2/12). PRD no se enciende ni se apaga desde la consola: se "
        "acuerda con el equipo.",
        "normas": "Ley 21.459 y NCG 278 (trazabilidad: quién hizo cada acción).",
        "comando": "aws ec2 describe-instances · aws cloudtrail lookup-events · "
        "aws ec2 start-instances / stop-instances",
    },
    "meraki": {
        "numero": "3",
        "titulo": "Estado de Meraki",
        "que": "Licencia, estado de los 6 equipos (MX, MS y MR), enlaces WAN, respaldo entre "
        "los MX (warm spare), redes Wi-Fi (SSID) y consumo de la API de la última hora. Permite "
        "encender o apagar el Wi-Fi de prueba con confirmación.",
        "por_que": "Los equipos están en el DC de AFP UNO y solo Isidora tiene acceso físico: "
        "hay que vigilarlos a distancia. El consumo de la API muestra si alguna aplicación satura "
        "el límite de la organización (unas 10 solicitudes por segundo, compartidas).",
        "normas": "NCG 278 (disponibilidad y continuidad); CIS 12 (gestión de la "
        "infraestructura de red).",
        "comando": "GET /organizations/{id}/devices/statuses · /appliance/uplink/statuses · "
        "/networks/{id}/appliance/warmSpare · /wireless/ssids",
    },
    "preauditoria": {
        "numero": "4",
        "titulo": "Pre-auditoría de infraestructura",
        "que": "Evalúa el catálogo de controles de la línea base (firewalls, routers, syslog, "
        "secretos, AWS y Meraki) contra el entorno real y arma la matriz de cumplimiento.",
        "por_que": "Mide las brechas antes de corregir o de fotografiar la SoT. La matriz es "
        "evidencia para el informe y separa lo normativo (obligatorio) de las buenas prácticas.",
        "normas": "Ley 21.663, NCG 278, Ley 21.719 y Ley 21.459 (nivel N); CIS v8, ISO 27001 y "
        "NIST CSF (nivel B).",
        "comando": "aws ssm send-command (lectura) · aws ec2/iam/cloudtrail describe · GET Meraki",
    },
    "linea_base": {
        "numero": "5",
        "titulo": "Línea base de políticas",
        "que": "Compara el equipo real con el estado deseado y aplica solo lo que falta. En "
        "Meraki, por etapas (A, B y C), con respaldo, vigilancia de 4 minutos y reversión "
        "automática si un equipo se cae. En el lab de QA, reaplicando la SoT con un script de "
        "reversión en la EC2. Siempre genera el paquete de cambio para PRD.",
        "por_que": "La línea base se puede perder (reinicios, cambios a mano). Declararla y "
        "aplicar solo las brechas evita repetir cambios y deja evidencia de cada uno.",
        "normas": "NCG 278 (gestión de cambios); CIS 4 (configuración segura); ISO 27002 8.9 "
        "(gestión de la configuración).",
        "comando": "GET y PUT/POST /networks/{id}/appliance/... · aws ssm send-command: "
        "iptables-restore · frr-reload.py",
    },
    "auditoria": {
        "numero": "7",
        "titulo": "Auditoría formal",
        "que": "Corre la auditoría completa de solo lectura (EC2, AWS, Meraki y GitHub), aplica "
        "los riesgos aceptados, la compara con la corrida anterior (corregido, sigue, nuevo) y "
        "deja un borrador de mensaje por responsable, fuera de Git.",
        "por_que": "Es la evidencia formal del informe; la comparación muestra qué se corrigió. "
        "Los mensajes se revisan antes de publicarlos: la consola no publica nada sola.",
        "normas": "NCG 278 (evaluación periódica); Ley 21.663 (gestión de riesgos); "
        "CIS v8.1, NIST CSF 2.0 e ISO/IEC 27002:2022.",
        "comando": "python 07_Pruebas/Auditoria_Seguridad/auditoria.py --entorno QA",
    },
    "git": {
        "numero": "8",
        "titulo": "Respaldo en Git",
        "que": "Muestra los cambios de tu rama, corre las mismas revisiones que la CI y, con tus "
        "confirmaciones, hace commit, push, PR y fusión. Antes de subir algo exige revisar los "
        "mensajes del equipo.",
        "por_que": "Que ningún avance se pierda y que todo entre a main por PR, sin atribución de "
        "IA y con la bitácora al día (reglas del equipo).",
        "normas": "PMBOK 7.ª ed. (control de cambios); NCG 278 (trazabilidad).",
        "comando": "git add · git commit · git push origin r4/giovanni · gh pr create · "
        "gh pr merge --merge",
    },
    "cierre": {
        "numero": "9",
        "titulo": "Cierre de sesión",
        "que": "Muestra lo pendiente en Git, ofrece apagar QA si quedó encendida y completa la "
        "nota de sesión con el resumen y el estado final de las EC2.",
        "por_que": "Que ningún avance se pierda y que no queden EC2 gastando créditos.",
        "normas": "PMBOK 7.ª ed. (registro de lecciones y del avance).",
        "comando": "git status · git rev-list · aws ec2 stop-instances",
    },
    "drift": {
        "numero": "6",
        "titulo": "Pruebas de drift",
        "que": "Inyecta cambios controlados del catálogo (BGP, OSPF, VRRP, firewalls, L2 y "
        "Meraki), espera a verlos en el NOC, los revierte y mide el tiempo de detección y de "
        "restauración. Los controles negativos verifican que no haya falsos positivos. El ciclo "
        "del motor permite correr el pipeline ahora o dejarlo cada 1 min por un plazo fijo (modo "
        "demo, con vuelta automática), también en PRD, para grabar el video sin esperar 5 min.",
        "por_que": "Es la evidencia de que NetEnforcer detecta cambios no autorizados (métricas "
        "del sprint y del informe). Todo cambio deja su reversión antes de inyectarse.",
        "normas": "MITRE ATT&CK (técnicas de cambio de configuración); MANRS (seguridad del "
        "enrutamiento); NCG 278 (detección de incidentes).",
        "comando": "aws ssm send-command (docker exec …; netenforcer pipeline; GET /api/devices) "
        "· PUT Dashboard API de Meraki",
    },
    "roles": {
        "numero": "10",
        "titulo": "Roles del NOC",
        "que": "Con tu cuenta de administrador crea cuentas de prueba temporales (gio.lector, "
        "gio.auditor y gio.operador), registra su MFA, prueba qué puede hacer cada rol y las "
        "elimina al terminar. Opcional A4: drift L2 y L7 con Rollback desde la API del NOC como "
        "operador (en Meraki, primero simula). La clave y el código MFA no se guardan.",
        "por_que": "No basta con que la API rechace sin sesión (control DSH-01): hay que probar "
        "que cada rol hace solo lo suyo y que las acciones quedan a nombre de quien las hizo.",
        "normas": "NCG 278 D.5 a) menor privilegio y D.5 b) más de un factor de autenticación; "
        "ISO 27001 A.5.15 y A.8.2; CIS 6.8 (control de acceso por roles).",
        "comando": "POST /api/auth/login · POST y DELETE /api/users · matriz de permisos · "
        "POST /api/devices/<id>/rollback",
    },
}

GLOSARIO: dict[str, str] = {
    "AFP": "Administradora de Fondos de Pensiones",
    "AP": "Access Point (punto de acceso Wi-Fi)",
    "API": "Application Programming Interface (interfaz de programación)",
    "AWS": "Amazon Web Services",
    "BGP": "Border Gateway Protocol (protocolo de enrutamiento entre proveedores)",
    "CI": "Continuous Integration (Integración Continua)",
    "CIS": "Center for Internet Security",
    "CSRF": "Cross-Site Request Forgery (falsificación de solicitudes entre sitios)",
    "DC": "Data Center (centro de datos)",
    "DHCP": "Dynamic Host Configuration Protocol (asignación automática de direcciones IP)",
    "EC2": "Elastic Compute Cloud (máquina virtual de AWS)",
    "FRR": "FRRouting (software de enrutamiento de los routers del lab)",
    "IA": "Inteligencia Artificial",
    "IAM": "Identity and Access Management (gestión de identidades de AWS)",
    "ISP": "Internet Service Provider (proveedor de Internet)",
    "L2": "capa 2 (switches y VLAN)",
    "MANRS": "Mutually Agreed Norms for Routing Security",
    "MFA": "Multi-Factor Authentication (autenticación multifactor)",
    "MR": "punto de acceso Wi-Fi de Meraki",
    "MS": "switch de Meraki",
    "MX": "firewall y router de Meraki",
    "NCG": "Norma de Carácter General (Superintendencia de Pensiones)",
    "NIST": "National Institute of Standards and Technology",
    "NOC": "Network Operations Center (centro de monitoreo de red)",
    "OSPF": "Open Shortest Path First (protocolo de enrutamiento interno)",
    "PMBOK": "Project Management Body of Knowledge",
    "PR": "Pull Request (solicitud de integración)",
    "PRD": "producción (el lab, netenforcer-lab)",
    "QA": "ambiente de pruebas (la sandbox, netenforcer-sandbox)",
    "SoT": "Source of Truth (configuración aprobada en Git)",
    "SSE": "Server-Sent Events (eventos enviados por el servidor)",
    "SSID": "Service Set Identifier (nombre de la red Wi-Fi)",
    "SSM": "AWS Systems Manager (acceso administrado a la EC2, sin SSH)",
    "VLAN": "Virtual LAN (red local virtual)",
    "VRRP": "Virtual Router Redundancy Protocol (respaldo entre routers)",
    "WAN": "Wide Area Network (enlace de salida a Internet)",
}
