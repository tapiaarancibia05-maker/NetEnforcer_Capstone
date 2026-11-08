"""Recolector, transporte SSM, cliente Meraki y bloqueo de PRD (sin red)."""

import base64
import calendar
import gzip
import io
import json
import textwrap
import urllib.error

import pytest

import auditoria
from ne_auditoria import aws, meraki, recolector_ec2


def test_ocultar_secretos_de_frr():
    texto = "password zebra\nenable password x1\n ip ospf message-digest-key 1 md5 CLAVE\n"
    oculto = recolector_ec2.ocultar(texto)
    for secreto in ("zebra", "x1", "CLAVE"):
        assert secreto not in oculto
    assert oculto.count("<oculto>") == 3
    assert "message-digest-key 1 md5 <oculto>" in oculto


def test_parse_puertos_ss_y_netstat():
    ss = 'tcp LISTEN 0 511 0.0.0.0:80 0.0.0.0:* users:(("nginx",pid=1,fd=6))'
    ns = "tcp        0      0 0.0.0.0:2601      0.0.0.0:*     LISTEN      12/zebra"
    p = recolector_ec2.parse_puertos(ss + "\n" + ns + "\nProto Recv-Q Send-Q Local")
    assert p == [
        {"proto": "tcp", "local": "0.0.0.0:80", "proceso": "nginx"},
        {"proto": "tcp", "local": "0.0.0.0:2601", "proceso": "zebra"},
    ]


@pytest.mark.parametrize(
    "nodo,imagen,tipo",
    [
        ("r1", "quay.io/frrouting/frr:10.0.0", "frr"),
        ("fw1", "alpine:3", "fw"),
        ("radius", "freeradius/freeradius-server:latest", "radius"),
        ("syslog", "balabit/syslog-ng:latest", "syslog"),
        ("host-aaa", "alpine:3", "host"),
        ("x", "nginx", "otro"),
    ],
)
def test_tipo_contenedor(nodo, imagen, tipo):
    assert recolector_ec2.tipo_contenedor(nodo, imagen) == tipo


def test_transporte_ssm_ida_y_vuelta():
    original = {"meta": {"a": 1}, "texto": "ñandú " * 5000}
    b64 = base64.b64encode(gzip.compress(json.dumps(original).encode())).decode()
    trozos = textwrap.wrap(b64, 20000)
    assert len(trozos) > 1 or len(b64) <= 20000
    assert aws.reconstruir(trozos) == original
    cmd = aws.armar_comando_recolector("print('hola')")
    assert cmd.startswith("set -e;") and "python3 /tmp/ne-audit/recolector.py" in cmd


def test_aws_ejecutar_devuelve_codigo_de_error(monkeypatch):
    class P:
        returncode = 254
        stdout = ""
        stderr = "An error occurred (AccessDenied) when calling the ListUsers operation: no"

    monkeypatch.setattr(aws.subprocess, "run", lambda *a, **k: P())
    ok, err = aws.Aws("perfil", "us-east-1").ejecutar("iam", "list-users")
    assert not ok and err == "AccessDenied"


def test_meraki_sanear_oculta_psk_y_comunidad():
    # Valores falsos: la prueba verifica justamente que se oculten.
    datos = {
        "peers": [{"name": "p", "secret": "PSK-REAL"}],  # pragma: allowlist secret
        "communityString": "public",
    }
    s = meraki.sanear(datos)
    assert "PSK-REAL" not in json.dumps(s) and "public" not in json.dumps(s)
    assert s["peers"][0]["name"] == "p"


def test_meraki_rechaza_key_vacia():
    with pytest.raises(ValueError):
        meraki.MerakiLectura("")


def test_meraki_reintenta_429(monkeypatch):
    llamadas = []

    def falso_urlopen(req, timeout):
        llamadas.append(req.get_method())
        if len(llamadas) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "x", {"Retry-After": "0"}, None)
        return io.BytesIO(b'[{"id": "1"}]')

    monkeypatch.setattr(meraki.urllib.request, "urlopen", falso_urlopen)
    monkeypatch.setattr(meraki, "PAUSA_S", 0)
    ok, d = meraki.MerakiLectura("k" * 40).get("/organizations")
    assert ok and d == [{"id": "1"}]
    assert llamadas == ["GET", "GET"]  # solo GET, nunca escritura


def test_prd_bloqueado_sin_permiso(capsys):
    assert auditoria.main(["--entorno", "PRD"]) == 2
    assert "PRD bloqueado" in capsys.readouterr().out


def test_un_componente_que_falla_no_detiene_la_auditoria(monkeypatch, tmp_path):
    def falla(*a, **k):
        raise RuntimeError("caída simulada")

    monkeypatch.setattr(auditoria.col_github, "recolectar", falla)
    monkeypatch.setenv("MERAKI_API_KEY", "corta")  # inválida: MerakiLectura lanza ValueError
    args = auditoria.argumentos(["--componentes", "meraki,github", "--salida", str(tmp_path)])
    datos = auditoria.recolectar(args)
    assert "Error al recolectar: ValueError" in datos["meraki"]["no_verificable"]
    assert "RuntimeError: caída simulada" in datos["github"]["no_verificable"]
    assert "corta" not in json.dumps(datos)  # la key nunca aparece en los datos


def test_meraki_error_de_red_no_lanza(monkeypatch):
    def cortado(req, timeout):
        raise ConnectionResetError("conexión cortada")

    monkeypatch.setattr(meraki.urllib.request, "urlopen", cortado)
    ok, err = meraki.MerakiLectura("k" * 40).get("/organizations")
    assert not ok and err == "ConnectionResetError"


def test_horas_desde_ultimo_evento_en_syslog():
    ahora = calendar.timegm((2026, 10, 28, 20, 0, 0, 0, 0, 0))
    lineas = [
        "Oct 28 09:03:52 meraki-MX100 meraki-appliance: dhcp_lease",
        "Oct 28 17:32:43 meraki-MX100 meraki-appliance: dhcp_lease",
        "línea sin fecha",
    ]
    assert recolector_ec2.horas_desde_ultimo(lineas, ahora) == 2.5
    assert recolector_ec2.horas_desde_ultimo([], ahora) is None
    enero = calendar.timegm((2027, 1, 1, 1, 0, 0, 0, 0, 0))
    assert recolector_ec2.horas_desde_ultimo(["Dec 31 23:00:00 h p: x"], enero) == 2.0


def test_eventos_meraki_syslog_cuenta_las_lineas(monkeypatch):
    salida = (
        "Oct 28 17:32:43 meraki-MX100 meraki-appliance: a\n"
        "Oct 28 17:40:00 meraki-P1 meraki-switch: b"
    )
    monkeypatch.setattr(recolector_ec2, "dexec", lambda c, cmd, timeout=25: (0, salida))
    monkeypatch.setattr(
        recolector_ec2.time, "time", lambda: calendar.timegm((2026, 10, 28, 18, 0, 0, 0, 0, 0))
    )
    ev = recolector_ec2.eventos_meraki_syslog("clab-netenforcer-dev-syslog")
    assert ev == {"lineas": 2, "horas_ultimo": 0.3}


def test_logrotate_del_host_para_la_carpeta_montada(tmp_path):
    (tmp_path / "netenforcer-syslog").write_text(
        "/opt/netenforcer/lab/syslog/logs/messages {\n    daily\n    rotate 90\n}\n"
    )
    (tmp_path / "otro").write_text("/var/log/otro {\n    weekly\n    rotate 4\n}\n")
    r = recolector_ec2.logrotate_host("/opt/netenforcer/lab/syslog/logs", str(tmp_path))
    assert r["dias"] == 90 and r["periodo"] == "daily" and r["archivo"].endswith("syslog")
    assert recolector_ec2.logrotate_host("/sin/rotacion", str(tmp_path)) is None
    assert recolector_ec2.retencion_logrotate("weekly\nrotate 4\n") == (28, "weekly")


def test_detect_secrets_descuenta_el_baseline(tmp_path, monkeypatch):
    from ne_auditoria import github

    # Hashes inventados (no son secretos): marcados para que detect-secrets no los cuente.
    base = {"results": {r"tests\falso.py": [{"hashed_secret": "h1"}]}}  # pragma: allowlist secret
    (tmp_path / ".secrets.baseline").write_text(json.dumps(base), encoding="utf-8")
    tipo = "Secret Keyword"
    falso = {"type": tipo, "line_number": 3, "hashed_secret": "h1"}  # pragma: allowlist secret
    real = {"type": tipo, "line_number": 9, "hashed_secret": "h2"}  # pragma: allowlist secret
    escaneo = {"results": {r"tests\falso.py": [falso], "lab.yml": [real]}}
    llamadas = []

    class P:
        stdout = json.dumps(escaneo)
        stderr = ""

    def correr(cmd, **kw):
        llamadas.append(cmd)
        return P()

    monkeypatch.setattr(github.subprocess, "run", correr)
    r = github.detect_secrets(tmp_path, "detect-secrets")
    assert r["registrados"] == 1 and r["descontados"] == ["tests/falso.py"]
    assert [h["archivo"] for h in r["hallazgos"]] == ["lab.yml"]  # el real no se descuenta
    assert ".secrets" in llamadas[0][-1]  # el propio baseline no se escanea


def test_sonda_accion_noc_devuelve_el_codigo_http(monkeypatch) -> None:
    import urllib.error

    def rechaza(pedido, timeout=10):
        assert pedido.get_method() == "POST" and "__auditoria_r4__" in pedido.full_url
        raise urllib.error.HTTPError(pedido.full_url, 401, "no", {}, None)

    monkeypatch.setattr(recolector_ec2.urllib.request, "urlopen", rechaza)
    assert recolector_ec2.sonda_accion_noc("sot/refresh") == 401

    def caida(pedido, timeout=10):
        raise OSError("connection refused")

    monkeypatch.setattr(recolector_ec2.urllib.request, "urlopen", caida)
    assert recolector_ec2.sonda_accion_noc("rollback") is None


def test_contar_accesos_solo_cuenta_lineas_de_ne_acceso():
    texto = (
        "Nov  4 21:21:48 r1 device-auth: login success user=operador1 host=r1 at=x "
        "session=1 canal=cli-web source=ne-acceso\n"
        "Nov  4 21:22:01 r1 device-config: config change by=operador1 host=r1 at=x op=added "
        'line="ip prefix-list X" source=ne-acceso\n'
        "Nov  4 21:23:00 r1 device-auth: login success user=viejo host=r1 at=x\n"  # sin ne-acceso
        "Nov  4 21:24:00 fwa device-auth: login success user=giovanni host=fwa at=x "
        "canal=consola-r4 source=ne-acceso\n"
    )
    assert recolector_ec2.contar_accesos(texto) == {
        "r1": {"logins": 1, "cambios": 1, "usuarios": ["operador1"]},
        "fwa": {"logins": 1, "cambios": 0, "usuarios": ["giovanni"]},
    }


def test_noc_usuarios_lee_auth_users_sin_secretos(monkeypatch) -> None:
    llamadas = []

    def run(cmd, timeout=25):
        llamadas.append(cmd)
        return 0, '[{"usuario": "admin", "rol": "admin", "activa": true, "mfa": true}]'

    monkeypatch.setattr(recolector_ec2, "run", run)
    r = recolector_ec2.noc_usuarios()
    assert r["ok"] and r["usuarios"][0]["usuario"] == "admin"
    consulta = llamadas[0][-1]
    assert consulta.startswith("SELECT") and "sot_step_up" in consulta
    assert "password_hash" not in consulta and "mfa_secret" not in consulta


def test_noc_usuarios_base_sin_segundo_mfa_y_error(monkeypatch) -> None:
    respuestas = iter(
        [(1, 'ERROR:  column "sot_step_up" does not exist'), (0, '[{"usuario": "giovanni"}]')]
    )
    monkeypatch.setattr(recolector_ec2, "run", lambda cmd, timeout=25: next(respuestas))
    r = recolector_ec2.noc_usuarios()
    assert r["ok"] and r["usuarios"][0]["segundo_mfa"] is None
    monkeypatch.setattr(
        recolector_ec2, "run", lambda cmd, timeout=25: (1, "Error: No such container")
    )
    assert recolector_ec2.noc_usuarios() == {"ok": False, "error": "Error: No such container"}


class _AwsFalso:
    """Responde a los comandos IAM de recolectar_cuenta; lo demás, error."""

    def ejecutar(self, servicio, accion, *args):
        if (servicio, accion) == ("iam", "list-users"):
            return True, {"Users": [{"UserName": "Ana"}, {"UserName": "Beto"}]}
        if accion == "list-attached-user-policies":
            nombre = args[-1]
            pol = [{"PolicyName": "AdministratorAccess"}] if nombre == "Ana" else []
            return True, {"AttachedPolicies": pol}
        if accion == "list-groups-for-user":
            return True, {"Groups": [{"GroupName": "lab"}] if args[-1] == "Beto" else []}
        if accion == "list-attached-group-policies":
            return True, {"AttachedPolicies": [{"PolicyName": "AdministratorAccess"}]}
        if accion in ("list-mfa-devices", "list-access-keys"):
            return True, {}
        return False, "AccessDenied"


def test_recolectar_cuenta_trae_politicas_directas_y_por_grupo() -> None:
    r = aws.recolectar_cuenta(_AwsFalso())
    pol = {u["usuario"]: u["politicas"] for u in r["usuarios_detalle"]}
    assert pol == {"Ana": ["AdministratorAccess"], "Beto": ["AdministratorAccess (grupo lab)"]}


def test_sonda_http_80_no_sigue_la_redireccion(monkeypatch) -> None:
    class Abridor:
        def open(self, url, timeout=10):
            if url.endswith("/api/devices"):
                raise OSError("connection refused")
            raise urllib.error.HTTPError(url, 301, "Moved", {"Location": "https://lab/"}, None)

    monkeypatch.setattr(recolector_ec2.urllib.request, "build_opener", lambda *_: Abridor())
    assert recolector_ec2.sonda_http_80() == {"/": [301, "https://lab/"], "/api/devices": None}


def test_step_up_por_rol_lee_el_codigo_del_noc(tmp_path) -> None:
    """v9: PR #194 (needs_step_up por rol) cumple; la versión con sot_step_up por cuenta, no."""
    nuevo = tmp_path / "routes.py"
    nuevo.write_text(
        "def needs_step_up(user: dict | None) -> bool:\n"
        '    """Segundo MFA por rol."""\n'
        "    if not user:\n"
        "        return False\n"
        '    return user.get("role") == "admin" or bool(user.get("sot_step_up"))\n',
        encoding="utf-8",
    )
    viejo = tmp_path / "viejo.py"
    viejo.write_text('    if not user.get("sot_step_up"):\n        return None\n', encoding="utf-8")
    assert recolector_ec2.step_up_por_rol(str(nuevo)) is True
    assert recolector_ec2.step_up_por_rol(str(viejo)) is False
    assert recolector_ec2.step_up_por_rol(str(tmp_path / "no-existe.py")) is None
