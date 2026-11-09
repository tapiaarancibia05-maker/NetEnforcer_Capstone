"""Reglas de la línea base sobre datos simulados."""

from ne_auditoria.modelo import Hallazgo
from ne_auditoria.reglas import evaluar, reglas_ec2, reglas_meraki


def _por_id(hallazgos):
    return {h.id: h for h in hallazgos}


def test_ec2_detecta_debilidades_del_host(datos_lab):
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-01"].estado == "falla" and h["EC2-01"].severidad == "Alta"
    assert h["EC2-04"].estado == "falla"  # HTTP sin TLS
    assert h["EC2-05-tcp50080"].estado == "falla"
    assert "docker-proxy" in h["EC2-05-tcp50080"].evidencia
    assert "EC2-05-tcp8000" not in h  # uvicorn en 127.0.0.1 no cuenta
    assert h["EC2-06"].estado == "falla"  # .env 644
    assert h["EC2-07"].estado == "cumple"
    assert h["EC2-12"].estado == "falla" and "latest" in h["EC2-12"].evidencia
    assert h["EC2-01"].responsable == "R1 (Constanza)"


def test_ec2_05_un_hallazgo_por_puerto(datos_lab):
    host = datos_lab["ec2"]["host"]
    host["puertos"] += [
        {"proto": "udp", "local": "0.0.0.0:500", "proceso": "charon"},
        {"proto": "udp", "local": "[::]:500", "proceso": "charon"},
        {"proto": "tcp", "local": "0.0.0.0:53", "proceso": "dnsmasq"},
    ]
    h = _por_id(evaluar(datos_lab))
    ids = sorted(i for i in h if i.startswith("EC2-05"))
    assert ids == ["EC2-05-tcp50080", "EC2-05-tcp53", "EC2-05-udp500"]
    # IKE atendido por charon es el túnel con el MX: cumple (el origen lo limita AWS-01).
    assert h["EC2-05-udp500"].estado == "cumple" and "IPsec" in h["EC2-05-udp500"].evidencia
    assert h["EC2-05-tcp53"].estado == "falla"


def test_ec2_05_udp500_de_otro_proceso_sigue_en_falla(datos_lab):
    datos_lab["ec2"]["host"]["puertos"] += [
        {"proto": "udp", "local": "0.0.0.0:500", "proceso": "charon"},
        {"proto": "udp", "local": "[::]:500", "proceso": "intruso"},
    ]
    h = _por_id(evaluar(datos_lab))["EC2-05-udp500"]
    assert h.estado == "falla" and "intruso" in h.evidencia


def _con_puerto_80_en_el_sg(datos_lab, http_80):
    datos_lab["ec2"]["host"]["netenforcer"]["http_80"] = http_80
    sg = datos_lab["aws"]["grupos_seguridad"]["datos"]["SecurityGroups"][0]
    datos_lab["aws"]["instancias"] = {
        "ok": True,
        "datos": {
            "Reservations": [
                {
                    "Instances": [
                        {
                            "InstanceId": "i-030df5c146b501406",
                            "SecurityGroups": [{"GroupId": sg["GroupId"]}],
                        }
                    ]
                }
            ]
        },
    }
    return [
        x for x in evaluar(datos_lab) if x.id.startswith("AWS-01-") and "tcp 80-80" in x.evidencia
    ]


def test_aws_01_puerto_80_que_solo_redirige_a_https_cumple(datos_lab):
    redirige = {"/": [301, "https://lab/"], "/api/devices": [301, "https://lab/api/devices"]}
    [h] = _con_puerto_80_en_el_sg(datos_lab, redirige)
    assert h.estado == "cumple" and "/api/devices → 301" in h.evidencia


def test_aws_01_puerto_80_que_sirve_contenido_sigue_en_falla(datos_lab):
    sirve = {"/": [301, "https://lab/"], "/api/devices": [200, None]}
    [h] = _con_puerto_80_en_el_sg(datos_lab, sirve)
    assert h.estado == "falla"
    [h] = _con_puerto_80_en_el_sg(datos_lab, {"/": None, "/api/devices": None})
    assert h.estado == "falla"  # nginx no respondió: no se puede afirmar que solo redirige


def test_ec2_05_cumple_sin_puertos_expuestos(datos_lab):
    datos_lab["ec2"]["host"]["puertos"] = []
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-05"].estado == "cumple"


def test_ec2_10_un_hallazgo_por_contenedor(datos_lab):
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-10-r1"].estado == "falla" and h["EC2-10-fw1"].estado == "falla"
    assert "EC2-10-radius" not in h  # el fixture no lo marca privilegiado
    assert "EC2-10" not in h


def test_ec2_13_servicio_de_seguridad_detenido(datos_lab):
    radius = datos_lab["ec2"]["contenedores"]["lista"][2]
    radius.update(estado="exited", del_lab=True)
    radius.pop("detalle")
    h = _por_id(evaluar(datos_lab))
    falla = h["EC2-13-radius"]
    assert falla.estado == "falla" and falla.severidad == "Alta"
    assert falla.responsable == "R2 (Cristian)"
    assert not any(i.startswith("RAD-") for i in h)  # detenido: no se revisa por dentro


def test_ec2_13_nodo_del_lab_detenido_y_ajeno_ignorado(datos_lab):
    lista = datos_lab["ec2"]["contenedores"]["lista"]
    lista[0].update(estado="exited", del_lab=True)  # r1
    lista.append(
        {
            "nombre": "gns3-server",
            "nodo": "gns3-server",
            "imagen": "jsimonetti/gns3-server:latest",
            "tipo": "otro",
            "estado": "exited",
            "del_lab": False,
            "privilegiado": True,
        }
    )
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-13-r1"].severidad == "Media"
    assert "EC2-13-gns3-server" not in h  # fuera del lab: no es un nodo de la topología
    assert "EC2-10-gns3-server" not in h and "EC2-10-r1" not in h  # solo los que corren
    assert "gns3" not in h["EC2-12"].evidencia


def test_ec2_15_interfaz_sin_ip_declarada(datos_lab):
    cont = datos_lab["ec2"]["contenedores"]
    cont["netns_addr"] = [["fw1", "eth3", "10.2.30.1/24"], ["radius", "eth1", "10.2.30.10/24"]]
    cont["lista"][1]["ipv4"] = {"eth1": ["10.2.10.1/24"]}  # fw1 sin eth3
    cont["lista"][2]["ipv4"] = {"eth1": ["10.2.30.10/24"]}  # radius bien
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-15-fw1-eth3"].estado == "falla" and "ninguna" in h["EC2-15-fw1-eth3"].evidencia
    assert "EC2-15-radius-eth1" not in h and "EC2-15" not in h


def test_ec2_15_cumple_y_sin_datos_no_evalua(datos_lab):
    cont = datos_lab["ec2"]["contenedores"]
    assert not any(i.startswith("EC2-15") for i in _por_id(evaluar(datos_lab)))  # recolector v4
    cont["netns_addr"] = [["fw1", "eth3", "10.2.30.1/24"]]
    cont["lista"][1]["ipv4"] = {"eth3": ["10.2.30.1/24"]}
    assert _por_id(evaluar(datos_lab))["EC2-15"].estado == "cumple"


def test_ec2_13_servicio_de_seguridad_ausente(datos_lab):
    lista = datos_lab["ec2"]["contenedores"]["lista"]
    datos_lab["ec2"]["contenedores"]["lista"] = [c for c in lista if c["tipo"] != "syslog"]
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-13-syslog"].estado == "falla" and h["EC2-13-syslog"].severidad == "Alta"
    assert "EC2-13-radius" not in h


def test_ec2_no_verificable_si_esta_apagada():
    h = reglas_ec2({"no_verificable": "apagada"}, "QA")
    assert len(h) == 1 and h[0].estado == "no_verificable"


def test_frr_ospf_sin_autenticacion_solo_en_interfaces_ospf(datos_lab):
    h = _por_id(evaluar(datos_lab))
    falla = h["FRR-01-r1"]
    assert falla.estado == "falla" and "eth1" in falla.evidencia
    assert "eth4" not in falla.evidencia  # eth4 no está en ninguna red OSPF
    assert h["FRR-02-r1"].estado == "falla"  # sin log syslog
    assert "docker exec" in h["FRR-03-r1"].evidencia  # nota de r1/r2
    assert h["FRR-05-r1"].estado == "falla"  # 10.0_git
    assert h["FRR-06-r1"].estado == "falla"  # 2604 expuesto


def test_frr_cumple_con_autenticacion_y_logs(datos_lab):
    c = datos_lab["ec2"]["contenedores"]["lista"][0]
    c["detalle"]["running"] = (
        "frr version 10.0.0\nhostname r1\nlog syslog informational\npassword x\n"
        "service password-encryption\nbanner motd line hola\n"
        "interface eth1\n ip address 10.1.12.1/24\n ip ospf authentication message-digest\n"
        "exit\nrouter ospf\n network 10.1.12.0/24 area 0\nexit\n"
    )
    c["puertos"] = []
    c["detalle"]["version"] = "FRRouting 10.0.0"
    h = _por_id(evaluar(datos_lab))
    assert h["FRR-01-r1"].estado == "cumple"
    assert h["FRR-02-r1"].estado == "cumple"
    assert "FRR-03-r1" not in h and "FRR-04-r1" not in h
    assert h["FRR-05-r1"].severidad == "Baja"  # solo recordatorio de CVE


def test_frr04_acepta_el_aviso_en_vtysh_conf(datos_lab):
    """FRR guarda el banner de vtysh en vtysh.conf: no aparece en show running-config (01-11)."""
    c = datos_lab["ec2"]["contenedores"]["lista"][0]
    c["detalle"]["running"] = "frr version 10.0.0\nhostname r1\ninterface eth1\nexit\n"
    c["detalle"]["vtysh_conf"] = "! SoT\nbanner motd line Acceso solo para personal autorizado\n"
    assert "FRR-04-r1" not in _por_id(evaluar(datos_lab))
    c["detalle"]["vtysh_conf"] = ""
    assert _por_id(evaluar(datos_lab))["FRR-04-r1"].estado == "falla"


def test_fw1(datos_lab):
    h = _por_id(evaluar(datos_lab))
    assert h["FW-01-fw1"].estado == "cumple"  # FORWARD DROP
    assert h["FW-02-fw1"].severidad == "Alta"  # INPUT ACCEPT sin bloqueo
    assert h["FW-03-fw1"].estado == "falla"  # sin LOG
    assert h["FW-04-fw1"].estado == "falla"  # IPv6 sin ip6tables
    assert h["FW-05-fw1"].estado == "falla"
    assert h["FW-01-fw1"].responsable == "R4 (Giovanni)"


def test_radius_y_syslog(datos_lab):
    h = _por_id(evaluar(datos_lab))
    assert h["RAD-01-radius"].estado == "falla"
    assert h["RAD-02-radius"].estado == "falla"
    assert h["SYS-02-syslog"].severidad == "Alta"
    assert h["SYS-03-syslog"].estado == "falla"
    assert h["SYS-04-syslog"].severidad == "Baja"
    assert h["RAD-01-radius"].responsable == "R2 (Cristian)"


def test_aws(datos_lab):
    hs = evaluar(datos_lab)
    h = _por_id(hs)
    sg = [x for x in hs if x.id.startswith("AWS-01-")]
    assert {x.severidad for x in sg} == {"Media", "Crítica"}  # 80 y 22
    # Quien crea el SG lo administra (01-11): el del lab es de R1; el de QA ("…-qa"), de R4.
    assert {x.responsable for x in sg if x.estado == "falla"} == {"R1 (Constanza)"}
    datos_lab["aws"]["grupos_seguridad"]["datos"]["SecurityGroups"][0]["GroupName"] = "sg-x-qa"
    sg_qa = [x for x in evaluar(datos_lab) if x.id.startswith("AWS-01-") and x.estado == "falla"]
    assert {x.responsable for x in sg_qa} == {"R4 (Giovanni)"}
    assert h["AWS-02-netenforcer-sandbox"].estado == "falla"
    assert h["AWS-03"].estado == "falla"
    assert h["AWS-05"].estado == "falla"
    assert h["AWS-06"].estado == "no_verificable"
    assert h["AWS-07"].estado == "falla"
    assert h["AWS-08"].estado == "cumple"
    assert h["AWS-09"].estado == "falla" and "Giovanni" in h["AWS-09"].evidencia
    assert h["AWS-11"].estado == "falla" and "Cursor" in h["AWS-11"].evidencia
    assert h["AWS-09"].severidad == h["AWS-11"].severidad == "Media"  # decisión R4 28-10
    assert "segundo usuario de Cristian" in h["AWS-11"].evidencia


def test_meraki(datos_lab):
    h = _por_id(reglas_meraki(datos_lab["meraki"]))
    assert h["MRK-01"].severidad == "Crítica"  # vencida
    assert h["MRK-02"].estado == "falla" and "Isidora" in h["MRK-02"].evidencia
    assert h["MRK-03"].severidad == "Alta"
    assert h["MRK-09"].severidad == "Alta"  # sin ninguna regla deny
    assert h["MRK-10"].estado == "no_verificable"
    assert h["MRK-13"].estado == "falla"
    assert h["MRK-16"].estado == "falla"
    assert h["MRK-17-VPN-PRUEBA"].estado == "falla"  # preset default
    assert h["MRK-20"].estado == "falla" and "MX PRIMARY" in h["MRK-20"].evidencia


def test_github_sin_permiso_de_admin(datos_lab):
    h = _por_id(evaluar(datos_lab))
    assert h["GH-01"].estado == "falla" and h["GH-01"].severidad == "Media"
    assert "Student Developer Pack" in h["GH-01"].recomendacion
    assert h["GH-02"].estado == "no_verificable"  # sin admin GitHub esconde el dato
    assert h["GH-03"].estado == "no_verificable"  # sin admin GitHub responde 404
    assert h["GH-05"].estado == "cumple"
    assert h["GH-07"].estado == "cumple"
    assert h["GH-01"].responsable == "R2 (Cristian)"


def test_todo_hallazgo_es_valido(datos_lab):
    for h in evaluar(datos_lab):
        assert isinstance(h, Hallazgo)
        if h.estado == "falla":
            assert h.recomendacion, h.id
        else:
            assert h.severidad == "Info"


def test_github_con_admin_reporta_dependabot_apagado(datos_lab):
    datos_lab["github"]["repo_info"]["datos"]["permissions"]["admin"] = True
    h = _por_id(evaluar(datos_lab))
    assert h["GH-03"].estado == "falla"


def test_meraki_nat_1a1_con_origen_anidado(datos_lab):
    h = _por_id(reglas_meraki(datos_lab["meraki"]))
    assert h["MRK-18-nat_1a1"].estado == "falla"


def test_formato_inesperado_no_detiene_la_auditoria(datos_lab):
    datos_lab["meraki"]["firewall_l3"] = {"ok": True, "datos": "no soy un objeto"}
    hs = evaluar(datos_lab)
    h = _por_id(hs)
    assert h["MERAKI-ERR"].estado == "no_verificable"
    assert "EC2-01" in h and "GH-01" in h  # los demás componentes siguen evaluándose


def test_detect_secrets_separa_palabras_clave_de_entropia(datos_lab):
    datos_lab["github"]["detect_secrets"]["hallazgos"] = [
        {"archivo": "a/clients.lab.conf", "tipo": "Secret Keyword", "linea": 3},
        {"archivo": "b/ssm-01.json", "tipo": "Base64 High Entropy String", "linea": 1},
    ]
    h = _por_id(evaluar(datos_lab))
    assert h["GH-05"].severidad == "Alta" and "clients.lab.conf" in h["GH-05"].evidencia
    assert "ssm-01.json" not in h["GH-05"].evidencia
    assert h["GH-08"].severidad == "Baja" and "ssm-01.json" in h["GH-08"].evidencia


# --- Casos vistos en la primera corrida real en QA (2026-10-14) ---


def test_fw_sin_tabla_filter_es_critico(datos_lab):
    fw = datos_lab["ec2"]["contenedores"]["lista"][1]["detalle"]
    fw["iptables_save"] = "*nat\n:PREROUTING ACCEPT [0:0]\nCOMMIT\n"
    fw["sysctl"]["net.ipv4.ip_forward"] = "1"
    h = _por_id(evaluar(datos_lab))
    assert h["FW-01-fw1"].severidad == "Crítica"
    assert "no hay ninguna regla" in h["FW-01-fw1"].evidencia
    assert "ip_forward = 1" in h["FW-01-fw1"].evidencia


def test_fw_sin_iptables_no_verificable(datos_lab):
    datos_lab["ec2"]["contenedores"]["lista"][1]["detalle"]["iptables_save"] = ""
    assert _por_id(evaluar(datos_lab))["FW-00-fw1"].estado == "no_verificable"


def test_ssh_por_socket_no_es_desactivado(datos_lab):
    host = datos_lab["ec2"]["host"]
    host["puertos"].append({"proto": "tcp", "local": "0.0.0.0:22", "proceso": "systemd"})
    host["puertos"].append({"proto": "udp", "local": "10.0.0.5%ens5:68", "proceso": "dhcp"})
    h = _por_id(evaluar(datos_lab))
    assert h["EC2-03"].estado == "falla" and "socket" in h["EC2-03"].evidencia
    assert "EC2-05-udp68" not in h  # cliente DHCP no es un servicio


def test_router_sin_configuracion(datos_lab):
    r1 = datos_lab["ec2"]["contenedores"]["lista"][0]
    r1["detalle"]["running"] = "Building configuration...\n!\nhostname r1\n!\nend"
    r1["detalle"]["vecinos_ospf"] = "ospfd is not running"
    h = _por_id(evaluar(datos_lab))
    assert h["FRR-08-r1"].estado == "falla"
    assert h["FRR-01-r1"].estado == "info"  # no dice "todas autenticadas" si no hay OSPF


def test_imagen_oficial_frr_no_es_desarrollo(datos_lab):
    h = _por_id(evaluar(datos_lab))  # imagen quay.io/frrouting/frr:10.0.0 con "10.0_git"
    assert h["FRR-05-r1"].severidad == "Baja"
    assert "desarrollo" not in h["FRR-05-r1"].titulo


# --- Casos vistos en la corrida real de Meraki (2026-10-14) ---


def test_meraki_sin_licencia_es_critico(datos_lab):
    m = datos_lab["meraki"]
    m["licencias"] = {
        "ok": True,
        "datos": {"status": "License Required", "expirationDate": "N/A"},
    }
    m["malware"] = {"ok": False, "error": "HTTP 400"}
    m["warm_spare"] = {
        "ok": True,
        "datos": {"enabled": True, "primarySerial": "AAAA", "spareSerial": "BBBB"},
    }
    m["ajustes_red"] = {
        "ok": True,
        "datos": {
            "localStatusPageEnabled": True,
            "localStatusPage": {"authentication": {"enabled": True, "passwordSet": False}},
        },
    }
    m["firmware"] = {
        "ok": True,
        "datos": {"products": {"appliance": {"currentVersion": {"shortName": "MX 26.1.7.1"}}}},
    }
    m["snmp_red"] = {"ok": True, "datos": {"access": "none"}}
    m["vpn_terceros"]["datos"]["peers"][0].update(
        {"ipsecPoliciesPreset": None, "ipsecPolicies": {"ikeCipherAlgo": ["aes256"]}}
    )
    h = _por_id(reglas_meraki(m))
    assert h["MRK-01"].severidad == "Crítica" and "License Required" in h["MRK-01"].evidencia
    assert h["MRK-11"].estado == "no_verificable"
    assert h["MRK-16"].estado == "cumple"
    assert h["MRK-21"].estado == "falla"  # página local sin contraseña propia
    assert h["MRK-22"].estado == "falla"  # red 26.1.7.1 vs equipos "x"
    assert h["MRK-14"].estado == "cumple"
    assert h["MRK-17-VPN-PRUEBA"].estado == "cumple"


def test_meraki_firmware_igual_no_se_marca(datos_lab):
    m = datos_lab["meraki"]
    m["firmware"] = {
        "ok": True,
        "datos": {"products": {"appliance": {"currentVersion": {"shortName": "MX 18.107"}}}},
    }
    for d in m["dispositivos"]["datos"]:
        d["firmware"] = "wired-18-107"
    assert "MRK-22" not in _por_id(reglas_meraki(m))


def test_frr_pasivas_y_loopback_no_exigen_autenticacion(datos_lab):
    c = datos_lab["ec2"]["contenedores"]["lista"][0]
    c["detalle"]["running"] = (
        "frr version 10.0.0\nhostname r1\nlog syslog informational\n"
        "interface eth1\n ip address 10.1.12.1/24\n ip ospf authentication message-digest\n"
        "exit\ninterface eth3\n ip address 10.20.1.1/24\n ip ospf passive\nexit\n"
        "interface lo\n ip address 10.255.0.1/32\nexit\n"
        "router ospf\n network 10.1.12.0/24 area 0\n network 10.20.1.0/24 area 0\n"
        " network 10.255.0.1/32 area 0\nexit\n"
    )
    assert _por_id(evaluar(datos_lab))["FRR-01-r1"].estado == "cumple"


def test_isp_simulados_no_se_auditan(datos_lab):
    c = datos_lab["ec2"]["contenedores"]["lista"][0]
    c["nodo"] = "isp1"
    assert not [h for h in evaluar(datos_lab) if h.equipo == "isp1"]


def _eventos_en_syslog(datos, eventos):
    for c in datos["ec2"]["contenedores"]["lista"]:
        if c["tipo"] == "syslog":
            c["detalle"]["eventos_meraki"] = eventos
    return datos


def test_mrk13_compensado_si_llegan_eventos_por_la_api(datos_lab):
    h = _por_id(evaluar(_eventos_en_syslog(datos_lab, {"lineas": 14, "horas_ultimo": 2.5})))
    assert h["MRK-13"].estado == "compensado" and h["MRK-13"].severidad == "Baja"
    assert "14 eventos" in h["MRK-13"].evidencia and "PRD" in h["MRK-13"].recomendacion


def test_mrk13_sin_eventos_o_viejos_sigue_en_falla(datos_lab):
    h = _por_id(evaluar(_eventos_en_syslog(datos_lab, {"lineas": 0, "horas_ultimo": None})))
    assert h["MRK-13"].estado == "falla" and "Sin eventos" in h["MRK-13"].evidencia
    h = _por_id(evaluar(_eventos_en_syslog(datos_lab, {"lineas": 5, "horas_ultimo": 30.0})))
    assert h["MRK-13"].estado == "falla" and "hace 30.0 h" in h["MRK-13"].evidencia


def test_mrk13_configurado_sin_llegada_no_cumple(datos_lab):
    datos_lab["meraki"]["syslog"]["datos"]["servers"] = [{"host": "10.0.0.1", "port": 514}]
    h = _por_id(evaluar(_eventos_en_syslog(datos_lab, {"lineas": 0, "horas_ultimo": None})))
    assert h["MRK-13"].estado == "falla" and h["MRK-13"].severidad == "Alta"
    assert "no llegan" in h["MRK-13"].titulo
    h = _por_id(evaluar(_eventos_en_syslog(datos_lab, {"lineas": 3, "horas_ultimo": 0.2})))
    assert h["MRK-13"].estado == "cumple"


def test_mrk13_sin_datos_de_la_ec2(datos_lab):
    del datos_lab["ec2"]
    h = _por_id(evaluar(datos_lab))
    assert h["MRK-13"].estado == "falla" and "no verificable" in h["MRK-13"].evidencia


def _syslog(datos):
    return next(c for c in datos["ec2"]["contenedores"]["lista"] if c["tipo"] == "syslog")


def test_sys02_acepta_la_rotacion_del_servidor(datos_lab):
    _syslog(datos_lab)["detalle"]["logrotate_host"] = {
        "archivo": "/etc/logrotate.d/netenforcer-syslog",
        "dias": 90,
        "periodo": "daily",
    }
    h = _por_id(evaluar(datos_lab))
    assert h["SYS-02-syslog"].estado == "cumple" and "90 días" in h["SYS-02-syslog"].evidencia


def test_sys02_retencion_corta_es_falla(datos_lab):
    _syslog(datos_lab)["detalle"]["logrotate_host"] = {
        "archivo": "x",
        "dias": 7,
        "periodo": "daily",
    }
    h = _por_id(evaluar(datos_lab))
    assert h["SYS-02-syslog"].estado == "falla" and h["SYS-02-syslog"].severidad == "Media"


def test_gh05_cumple_y_muestra_lo_que_descuenta_el_baseline(datos_lab):
    datos_lab["github"]["detect_secrets"] = {
        "ok": True,
        "hallazgos": [],
        "registrados": 4,
        "descontados": ["03_Codigo_Fuente/tests/test_meraki.py"],
    }
    h = _por_id(evaluar(datos_lab))
    assert h["GH-05"].estado == "cumple" and "test_meraki.py" in h["GH-05"].evidencia


# --- DSH-01: acciones del NOC con sesión (Actualizar SoT solo administrador con MFA)


def test_dsh01_api_sin_sesion_es_falla_alta_de_r3() -> None:
    from ne_auditoria import reglas

    [h] = reglas.reglas_dashboard({"sot/refresh": 400, "rollback": 400}, "netenforcer-sandbox")
    assert (h.id, h.estado, h.severidad, h.responsable) == (
        "DSH-01",
        "falla",
        "Alta",
        "R3 (Isidora)",
    )
    assert "sot/refresh → HTTP 400" in h.evidencia and "MFA" in h.recomendacion


def test_dsh01_api_con_sesion_cumple() -> None:
    from ne_auditoria import reglas

    [h] = reglas.reglas_dashboard({"sot/refresh": 401, "rollback": 403}, "netenforcer-sandbox")
    assert h.estado == "cumple" and "doble MFA" in h.evidencia


def test_dsh01_sin_datos_o_api_caida_no_verificable() -> None:
    from ne_auditoria import reglas

    assert reglas.reglas_dashboard(None, "x")[0].estado == "no_verificable"
    assert reglas.reglas_dashboard({"sot/refresh": None, "rollback": None}, "x")[0].estado == (
        "no_verificable"
    )


def test_dsh01_base_de_usuarios_caida_503_no_es_cumple() -> None:
    from ne_auditoria import reglas

    [h] = reglas.reglas_dashboard({"sot/refresh": 503, "rollback": 401}, "x")
    assert h.estado == "no_verificable" and "503" in h.evidencia


# --- AAA: el drift es un cambio de una persona autorizada; su acceso debe quedar atribuido


def _acceso(**cambios):
    base = {
        "ne_acceso": True,
        "ne_acceso_sh": True,
        "cli_web": True,
        "cli_web_por_login": True,
        "syslog_existe": True,
        "lineas_revisadas": 20000,
        "equipos": {"r1": {"logins": 2, "cambios": 3, "usuarios": ["giovanni"]}},
    }
    base.update(cambios)
    return base


def test_aaa_sin_datos_del_recolector_es_no_verificable(datos_lab):
    datos_lab["ec2"]["host"].pop("acceso_lab", None)
    h = _por_id(evaluar(datos_lab))
    assert all(h[i].estado == "no_verificable" for i in ("AAA-01", "AAA-02", "AAA-03"))


def test_aaa_cumple_con_login_cli_web_y_uso_con_usuario(datos_lab):
    datos_lab["ec2"]["host"]["acceso_lab"] = _acceso()
    h = _por_id(evaluar(datos_lab))
    assert h["AAA-01"].estado == h["AAA-02"].estado == h["AAA-03"].estado == "cumple"
    assert "r1: 2 login(s), 3 línea(s) cambiada(s) [giovanni]" in h["AAA-03"].evidencia
    assert h["AAA-01"].responsable == "R1 (Constanza)"


def test_aaa_falla_sin_login_o_con_docker_exec_directo(datos_lab):
    datos_lab["ec2"]["host"]["acceso_lab"] = _acceso(
        ne_acceso=False, ne_acceso_sh=False, cli_web_por_login=False, equipos={}
    )
    h = _por_id(evaluar(datos_lab))
    assert h["AAA-01"].estado == "falla" and h["AAA-01"].severidad == "Alta"
    assert h["AAA-02"].estado == "falla" and "docker exec" in h["AAA-02"].evidencia
    assert h["AAA-03"].estado == "falla" and "no tienen usuario" in h["AAA-03"].evidencia


def test_aaa_04_marca_cuentas_radius_genericas(datos_lab):
    rad = next(c for c in datos_lab["ec2"]["contenedores"]["lista"] if c["tipo"] == "radius")
    rad["detalle"]["usuarios"] = ["operador1", "operador2", "giovanni", "isidora"]
    h = _por_id(evaluar(datos_lab))
    falla = h["AAA-04-radius"]
    assert falla.estado == "falla" and "operador1, operador2" in falla.evidencia
    assert falla.responsable == "R2 (Cristian)"
    rad["detalle"]["usuarios"] = ["giovanni", "isidora", "constanza", "cristian"]
    assert _por_id(evaluar(datos_lab))["AAA-04-radius"].estado == "cumple"


# --- DSH-02 a DSH-05: cuentas del NOC (recolector v7) y AWS-13 (menor privilegio en IAM)


def _noc(*usuarios):
    return {"ok": True, "usuarios": list(usuarios)}


def test_dsh_cuentas_del_noc_un_hallazgo_por_cuenta() -> None:
    from ne_auditoria import reglas

    hs = reglas.reglas_noc_cuentas(
        _noc(
            {
                "usuario": "admin",
                "rol": "admin",
                "activa": True,
                "mfa": True,
                "segundo_mfa": True,
                "ultimo_ingreso": "2026-11-01",
            },
            {
                "usuario": "usuario1",
                "rol": "lector",
                "activa": True,
                "mfa": False,
                "segundo_mfa": False,
                "ultimo_ingreso": None,
            },
            {
                "usuario": "giovanni",
                "rol": "admin",
                "activa": True,
                "mfa": True,
                "segundo_mfa": False,
                "ultimo_ingreso": "2026-11-04",
            },
            {
                "usuario": "usuario9",
                "rol": "lector",
                "activa": False,
                "mfa": False,
                "segundo_mfa": False,
                "ultimo_ingreso": None,
            },
            {
                "usuario": "gio.lector",
                "rol": "lector",
                "activa": True,
                "mfa": False,
                "segundo_mfa": False,
                "ultimo_ingreso": None,
            },
        ),
        "netenforcer-lab",
    )
    h = _por_id(hs)
    assert {"DSH-02-admin", "DSH-02-usuario1"} <= set(h) and "DSH-02-usuario9" not in h
    assert h["DSH-02-admin"].responsable == "R3 (Isidora)"
    assert h["DSH-03-usuario1"].estado == "falla" and "DSH-03-giovanni" not in h
    assert h["DSH-04-giovanni"].estado == "falla" and "DSH-04-admin" not in h
    assert h["DSH-05-usuario1"].severidad == "Baja"
    assert not any(x.id.endswith("gio.lector") for x in hs)  # la prueba de roles no cuenta


def test_dsh_cuentas_del_noc_cumple_y_no_verificable() -> None:
    from ne_auditoria import reglas

    ok = {
        "usuario": "isidora",
        "rol": "admin",
        "activa": True,
        "mfa": True,
        "segundo_mfa": True,
        "ultimo_ingreso": "2026-11-04",
    }
    h = _por_id(reglas.reglas_noc_cuentas(_noc(ok), "x"))
    assert {h[i].estado for i in ("DSH-02", "DSH-03", "DSH-04", "DSH-05")} == {"cumple"}
    sin_columna = {**ok, "segundo_mfa": None}
    assert _por_id(reglas.reglas_noc_cuentas(_noc(sin_columna), "x"))["DSH-04"].estado == (
        "no_verificable"
    )
    nv = reglas.reglas_noc_cuentas(None, "x")
    assert len(nv) == 4 and {x.estado for x in nv} == {"no_verificable"}


def test_aws_13_administrator_access(datos_lab):
    detalle = datos_lab["aws"]["usuarios_detalle"]
    detalle[0]["politicas"] = ["AdministratorAccess (grupo lab)"]
    detalle[1]["politicas"] = ["AdministratorAccess", "IAMUserChangePassword"]
    h = _por_id(evaluar(datos_lab))["AWS-13"]
    assert h.estado == "falla" and h.evidencia == "AdministratorAccess: Cursor, Giovanni."
    assert h.responsable == "R2 (Cristian)"
    detalle[0]["politicas"] = detalle[1]["politicas"] = ["ReadOnlyAccess"]
    assert _por_id(evaluar(datos_lab))["AWS-13"].estado == "cumple"
    del detalle[0]["politicas"]
    assert _por_id(evaluar(datos_lab))["AWS-13"].estado == "no_verificable"


def test_dsh_06_certificado_del_noc():
    from ne_auditoria.reglas import regla_certificado_noc

    auto = regla_certificado_noc({"emisor": "CN = ne-noc", "vence": "x", "autofirmado": True}, "E")
    assert auto.id == "DSH-06" and auto.estado == "falla" and auto.severidad == "Media"
    assert "Let's Encrypt" in auto.recomendacion and auto.responsable == "R3 (Isidora)"
    real = regla_certificado_noc(
        {
            "emisor": "C = US, O = Let's Encrypt, CN = R11",
            "vence": "Feb 3 2027",
            "autofirmado": False,
        },
        "E",
    )
    assert real.estado == "cumple" and "Let's Encrypt" in real.evidencia
    assert regla_certificado_noc(None, "E").estado == "no_verificable"


def test_dsh_06_solo_si_hay_tls(datos_lab):
    h = _por_id(evaluar(datos_lab))
    assert "DSH-06" not in h  # sin TLS ya falla EC2-04
    datos_lab["ec2"]["host"]["netenforcer"].update(
        nginx_tls=True, nginx_cert={"emisor": "CN = x", "vence": "y", "autofirmado": True}
    )
    assert _por_id(evaluar(datos_lab))["DSH-06"].estado == "falla"


def test_dsh_04_por_rol_cumple_sin_marca_por_cuenta() -> None:
    """06/11: con el NOC de la PR #194, la marca sot_step_up de cada cuenta ya no hace falta."""
    from ne_auditoria import reglas

    admin = {
        "usuario": "giovanni",
        "rol": "admin",
        "activa": True,
        "mfa": True,
        "segundo_mfa": False,
        "ultimo_ingreso": "2026-11-06",
    }
    sin_rol = _por_id(reglas.reglas_noc_cuentas(_noc(admin), "x"))
    assert sin_rol["DSH-04-giovanni"].estado == "falla"
    h = _por_id(reglas.reglas_noc_cuentas(_noc(admin), "x", por_rol=True))
    assert h["DSH-04"].estado == "cumple" and "DSH-04-giovanni" not in h
    assert "PR #194" in h["DSH-04"].evidencia
