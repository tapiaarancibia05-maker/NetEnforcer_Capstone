"""Datos simulados de un lab con debilidades típicas (sin red, sin AWS, sin Meraki)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RUNNING_R1 = """Building configuration...

Current configuration:
!
frr version 10.0_git
frr defaults traditional
hostname r1
no ipv6 forwarding
!
interface eth1
 ip address 10.1.12.1/24
 ip ospf network point-to-point
exit
!
interface eth4
 ip address 10.2.20.2/24
exit
!
router ospf
 ospf router-id 1.1.1.1
 network 10.1.12.0/24 area 0
exit
!
end
"""

IPTABLES_FW1 = """*filter
:INPUT ACCEPT [0:0]
:FORWARD DROP [0:0]
:OUTPUT ACCEPT [0:0]
-A FORWARD -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
-A FORWARD -i eth2 -o eth1 -j DROP
COMMIT
"""


@pytest.fixture
def datos_lab():
    return {
        "entorno": "QA",
        "version": "1.0.0",
        "ec2": {
            "meta": {"instancia": {"nombre": "netenforcer-sandbox", "id": "i-030df5c146b501406"}},
            "docker_version": "27.1.1",
            "host": {
                "hostname": "ip-10-0-0-1",
                "so": "Ubuntu 22.04.4 LTS",
                "kernel": "6.5.0",
                "paquetes_pendientes": 40,
                "parches_seguridad": 12,
                "actualizaciones_automaticas": False,
                "ssh_activo": False,
                "ssh_config": {},
                "puertos": [
                    {"proto": "tcp", "local": "0.0.0.0:80", "proceso": "nginx"},
                    {"proto": "tcp", "local": "127.0.0.1:8000", "proceso": "uvicorn"},
                    {"proto": "tcp", "local": "0.0.0.0:50080", "proceso": "docker-proxy"},
                ],
                "ufw": "Status: inactive",
                "iptables_input_policy": "-P INPUT ACCEPT",
                "hora_sincronizada": True,
                "auditd_activo": False,
                "usuarios_sudo": ["ubuntu"],
                "ssm_agent": "3.3.0",
                "netenforcer": {
                    "env_existe": True,
                    "env_modo": "644",
                    "meraki_key_presente": True,
                    "cron_pipeline": True,
                    "nginx_instalado": True,
                    "nginx_escucha_80": True,
                    "nginx_tls": False,
                },
            },
            "contenedores": {
                "lista": [
                    {
                        "nombre": "clab-netenforcer-dev-r1",
                        "nodo": "r1",
                        "imagen": "quay.io/frrouting/frr:10.0.0",
                        "tipo": "frr",
                        "privilegiado": True,
                        "montajes": [],
                        "puertos": [{"proto": "tcp", "local": "0.0.0.0:2604", "proceso": "ospfd"}],
                        "detalle": {"version": "FRRouting 10.0_git", "running": RUNNING_R1},
                    },
                    {
                        "nombre": "clab-netenforcer-dev-fw1",
                        "nodo": "fw1",
                        "imagen": "alpine:3",
                        "tipo": "fw",
                        "privilegiado": True,
                        "montajes": [],
                        "puertos": [],
                        "detalle": {
                            "iptables_save": IPTABLES_FW1,
                            "ip6tables_save": None,
                            "sysctl": {
                                "net.ipv4.conf.all.rp_filter": "0",
                                "net.ipv4.conf.all.accept_redirects": "1",
                                "net.ipv6.conf.all.disable_ipv6": "0",
                            },
                        },
                    },
                    {
                        "nombre": "clab-netenforcer-dev-radius",
                        "nodo": "radius",
                        "imagen": "freeradius/freeradius-server:latest",
                        "tipo": "radius",
                        "montajes": [],
                        "puertos": [],
                        "detalle": {
                            "version": "FreeRADIUS 3.2.3",
                            "clients_conf": "/etc/raddb/clients.conf",
                            "secreto_por_defecto": True,
                            "clientes": 2,
                            "usuarios_texto_plano": 2,
                        },
                    },
                    {
                        "nombre": "clab-netenforcer-dev-syslog",
                        "nodo": "syslog",
                        "imagen": "balabit/syslog-ng:latest",
                        "tipo": "syslog",
                        "montajes": [],
                        "puertos": [],
                        "detalle": {
                            "recibe_udp": True,
                            "tls": False,
                            "logrotate": False,
                            "messages": "644 1024",
                        },
                    },
                    {
                        "nombre": "clab-netenforcer-dev-host1",
                        "nodo": "host1",
                        "imagen": "alpine:3",
                        "tipo": "host",
                        "montajes": [],
                        "puertos": [],
                        "detalle": {"usuarios_shell": ["root"]},
                    },
                ]
            },
        },
        "aws": {
            "auditor": "arn:aws:iam::217722172106:user/Giovanni",
            "instancias": {
                "ok": True,
                "datos": {
                    "Reservations": [
                        {
                            "Instances": [
                                {
                                    "InstanceId": "i-030df5c146b501406",
                                    "Tags": [{"Key": "Name", "Value": "netenforcer-sandbox"}],
                                    "MetadataOptions": {"HttpTokens": "optional"},
                                }
                            ]
                        }
                    ]
                },
            },
            "grupos_seguridad": {
                "ok": True,
                "datos": {
                    "SecurityGroups": [
                        {
                            "GroupId": "sg-1",
                            "GroupName": "lab",
                            "IpPermissions": [
                                {
                                    "IpProtocol": "tcp",
                                    "FromPort": 80,
                                    "ToPort": 80,
                                    "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
                                },
                                {
                                    "IpProtocol": "tcp",
                                    "FromPort": 22,
                                    "ToPort": 22,
                                    "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
                                },
                            ],
                        }
                    ]
                },
            },
            "volumenes": {
                "ok": True,
                "datos": {"Volumes": [{"VolumeId": "vol-1", "Encrypted": False}]},
            },
            "flow_logs": {"ok": True, "datos": {"FlowLogs": []}},
            "cloudtrail": {"ok": True, "datos": {"trailList": []}},
            "cloudtrail_estado": {},
            "guardduty": {"ok": False, "error": "AccessDeniedException"},
            "politica_contrasenas": {"ok": False, "error": "NoSuchEntity"},
            "resumen_cuenta": {"ok": True, "datos": {"SummaryMap": {"AccountMFAEnabled": 1}}},
            "usuarios": {"ok": True, "datos": {"Users": []}},
            "usuarios_detalle": [
                {"usuario": "Cursor", "consola": False, "mfa": 0, "keys": []},
                {"usuario": "Giovanni", "consola": True, "mfa": 0, "keys": []},
            ],
            "presupuestos": {"ok": True, "datos": {"Budgets": []}},
        },
        "meraki": {
            "org": {"id": "1", "nombre": "DuocUC"},
            "licencias": {
                "ok": True,
                "datos": {"status": "OK", "expirationDate": "Jan 1, 2000 UTC"},
            },
            "admins": {
                "ok": True,
                "datos": [
                    {"nombre": "Giovanni Borzone", "dos_factores": True},
                    {"nombre": "Isidora", "dos_factores": False},
                ],
            },
            "login_security": {"ok": True, "datos": {"enforceTwoFactorAuth": False}},
            "firewall_l3": {
                "ok": True,
                "datos": {"rules": [{"policy": "allow", "comment": "Default rule"}]},
            },
            "ids_ips": {"ok": False, "error": "HTTP 400"},
            "syslog": {"ok": True, "datos": {"servers": []}},
            "warm_spare": {"ok": True, "datos": {"enabled": False}},
            "nat_1a1": {
                "ok": True,
                "datos": {"rules": [{"name": "srv", "allowedInbound": [{"allowedIps": ["any"]}]}]},
            },
            "vpn_terceros": {
                "ok": True,
                "datos": {
                    "peers": [
                        {
                            "name": "VPN-PRUEBA",
                            "ikeVersion": "2",
                            "ipsecPoliciesPreset": "default",
                            "secret": "<oculto>",
                        }
                    ]
                },
            },
            "dispositivos": {
                "ok": True,
                "datos": [
                    {"name": "MX Primario", "model": "MX100", "networkId": "N_1", "firmware": "x"},
                    {"name": "MX PRIMARY", "model": "MX100", "networkId": None, "firmware": "x"},
                ],
            },
        },
        "github": {
            "repo": "org/repo",
            "proteccion": {"ok": False, "error": "HTTP 404"},
            "repo_info": {
                "ok": True,
                "datos": {"security_and_analysis": None, "permissions": {"admin": False}},
            },
            "rama_info": {"ok": True, "datos": {"name": "main", "protected": False}},
            "alertas_vulnerabilidades": {"ok": False, "error": "HTTP 404"},
            "colaboradores": {"ok": True, "datos": [{"login": "Gioborga", "permisos": "write"}]},
            "archivos": {".github/dependabot.yml": False},
            "gitignore_env": True,
            "detect_secrets": {"ok": True, "hallazgos": []},
        },
    }
