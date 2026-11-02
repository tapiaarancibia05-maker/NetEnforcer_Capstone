"""EC2-14: componentes de PRD no declarados en inventario_prd.yaml."""

from ne_auditoria import inventario

DECLARADO = {
    "contenedores": ["clab-netenforcer-dev-*"],
    "servicios": {"proyecto": ["netenforcer-api.service"], "base": ["systemd-*.service"]},
    "timers": {"proyecto": ["netenforcer-peer-ip.timer"], "base": []},
    "cron": ["netenforcer-pipeline"],
    "crontabs_usuarios": [],
    "paquetes_prohibidos": ["tailscale", "telnet"],
}


def _por_id(hallazgos):
    return {h.id: h for h in hallazgos}


def _prd(datos_lab, **inv):
    datos_lab["entorno"] = "PRD"
    base = {
        "servicios_activos": ["netenforcer-api.service", "systemd-journald.service"],
        "servicios_habilitados": ["netenforcer-api.service"],
        "timers": ["netenforcer-peer-ip.timer"],
        "cron_d": ["netenforcer-pipeline"],
        "crontabs_usuarios": [],
        "paquetes": ["bash", "nginx"],
    }
    datos_lab["ec2"]["host"]["inventario"] = {**base, **inv}
    return datos_lab


def test_todo_declarado_cumple(datos_lab):
    h = inventario.evaluar(_prd(datos_lab), DECLARADO)
    assert [x.id for x in h] == ["EC2-14"] and h[0].estado == "cumple"


def test_qa_no_se_compara(datos_lab):
    datos_lab["ec2"]["host"]["inventario"] = {"servicios_activos": ["tailscaled.service"]}
    assert inventario.evaluar(datos_lab, DECLARADO) == []


def test_servicio_corriendo_no_declarado_es_media(datos_lab):
    datos = _prd(
        datos_lab,
        servicios_activos=["netenforcer-api.service", "tailscaled.service"],
        servicios_habilitados=["netenforcer-api.service", "ModemManager.service"],
    )
    h = _por_id(inventario.evaluar(datos, DECLARADO))
    assert h["EC2-14-servicio-tailscaled"].severidad == "Media"
    assert "corriendo" in h["EC2-14-servicio-tailscaled"].evidencia
    assert h["EC2-14-servicio-ModemManager"].severidad == "Baja"
    assert h["EC2-14-servicio-tailscaled"].responsable == "R1 (Constanza)"


def test_contenedor_ajeno_detenido_es_baja(datos_lab):
    datos = _prd(datos_lab)
    datos["ec2"]["contenedores"]["lista"].append(
        {"nombre": "gns3-server", "nodo": "gns3-server", "imagen": "x", "estado": "exited"}
    )
    h = _por_id(inventario.evaluar(datos, DECLARADO))
    assert h["EC2-14-contenedor-gns3-server"].severidad == "Baja"
    assert "conserva imagen" in h["EC2-14-contenedor-gns3-server"].evidencia


def test_tareas_programadas_y_paquetes(datos_lab):
    datos = _prd(
        datos_lab,
        timers=["netenforcer-peer-ip.timer", "otro.timer"],
        cron_d=["netenforcer-pipeline", "prueba-vieja"],
        crontabs_usuarios=["ubuntu"],
        paquetes=["bash", "tailscale", "telnet"],
    )
    ids = set(_por_id(inventario.evaluar(datos, DECLARADO)))
    assert ids == {
        "EC2-14-timer-otro",
        "EC2-14-cron-prueba-vieja",
        "EC2-14-crontab-ubuntu",
        "EC2-14-paquete-tailscale",
        "EC2-14-paquete-telnet",
    }


def test_sin_inventario_no_verificable(datos_lab):
    datos_lab["entorno"] = "PRD"
    h = inventario.evaluar(datos_lab, DECLARADO)
    assert h[0].id == "EC2-14" and h[0].estado == "no_verificable"


def test_archivo_del_repositorio_declara_la_topologia():
    declarado = inventario.cargar()
    contenedores = declarado["contenedores"]
    assert len(contenedores) == 20 and "clab-netenforcer-dev-radius" in contenedores
    assert "tailscale" in declarado["paquetes_prohibidos"]
    assert "netenforcer-api.service" in declarado["servicios"]["proyecto"]
