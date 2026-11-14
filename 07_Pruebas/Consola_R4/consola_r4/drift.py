"""Opción 6: pruebas controladas de drift con reversión, visibles en el NOC de QA.

Catálogo: `07_Pruebas/Casos_Prueba/drift.yaml`. Cada escenario sigue la Parte E de la guía:
respaldo → inyección → pipeline → espera del estado en la API del NOC (`/api/devices`) → pausa
opcional para verlo en pantalla → reversión → pipeline → verificación de `sync`. Mide el tiempo de
detección (desde la inyección hasta que el NOC lo muestra) y el de restauración.

- Lab (frr, iptables, l2): todo corre en la EC2 de QA por SSM. Antes de inyectar se deja
  `/root/drift/<id>-<fecha>/revertir.sh`, para revertir aunque la consola se cierre.
- Meraki: la inyección y la reversión van por la Dashboard API desde el PC (sitio real, sin QA);
  la espera del NOC, por SSM. Antes de cada PUT, el estado previo queda en disco
  (`drift_resultados/meraki_antes/`), para revertir aunque la consola se corte.
- Modo NOC (para el video): el drift queda abierto y se resuelve con el botón Rollback del NOC;
  la consola espera a ver `sync`. Si no llega, el escenario queda en `pendientes/` con su
  reversión, sin revertir solo (la alerta por drift abierto la decide R3).
  Con «No esperar al NOC» (``esperar=False``), tras la detección el drift pasa directo a
  `pendientes/` y la consola sigue con el siguiente: los drift se acumulan en el NOC.
- QA y PRD: en PRD la acción pide escribir «PRD».
- Acceso a los equipos del lab: por defecto con login RADIUS (`ne-acceso`, PR #171), con el
  usuario personal de quien prueba. Así el drift de prueba es el caso que declara el proyecto: un
  cambio de una persona autorizada, con su cuenta, fuera del control de cambios, y el NOC lo
  atribuye a esa persona. La clave no viaja en el comando SSM: la EC2 la lee de un parámetro
  SecureString. El «acceso de plataforma» (`docker exec` directo) queda solo como respaldo
  explícito y el resultado lo marca como no atribuible.
"""

from __future__ import annotations

import json
import re
import shlex
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from consola_r4.meraki_lb import CAMPOS_L3, Cliente
from consola_r4.nucleo import RAIZ

CATALOGO = RAIZ / "07_Pruebas" / "Casos_Prueba" / "drift.yaml"
RESULTADOS = RAIZ / "Local_NoGit" / "R4" / "drift_resultados"
PENDIENTES = RESULTADOS / "pendientes"
MERAKI_ANTES = RESULTADOS / "meraki_antes"
X = "clab-netenforcer-dev"
ULTIMA_CORRIDA = "/var/lib/netenforcer/pipeline/last_run.json"
API_NOC = "http://127.0.0.1:8000/api/devices"
# Configuración de la API en la EC2 (EnvironmentFile de netenforcer-api y la del código).
ENV_API = ("/opt/netenforcer/app/.env", "/opt/netenforcer/app/03_Codigo_Fuente/.env")
TIPOS = ("frr", "iptables", "l2", "meraki")
# Lo que restaura hoy el botón Rollback del NOC (remediacion/rollback.py): FRR, iptables, L2 del
# lab (PR #99) y en Meraki puertos de switch, firewall L3 y L7 y nombres de VLAN (PR #90; A3 y A4
# validados en QA el 01/11). Un AP apagado (offline) no se restaura con Rollback.
TIPOS_NOC = ("frr", "iptables", "l2")
MUTACIONES_NOC = (
    "puerto_habilitar",
    "puerto_apagar",
    "l3_permitir_todo",
    "l7_quitar_primera",
    "vlan_renombrar",
)
LIMITE_NOC_S = 900
# Escenarios con una espera declarada mayor que esto no entran en «Todo» (AP: ~10 min).
LENTO_S = 600
# Login RADIUS de los equipos del lab (instalado por install-login-radius-ec2.sh, PR #171).
NE_ACCESO = "/usr/local/bin/ne-acceso"
EQUIPOS_ACCESO = (
    "r1 r2 r3 r4 isp1 isp2 fwa fwb fw1 acc1 acc2 acc3 sw-transito-aaa "
    "host1 host2 host3 host-aaa radius syslog"
).split()


@dataclass(frozen=True)
class Acceso:
    """Usuario RADIUS personal y el parámetro SecureString de su clave (la clave no se guarda)."""

    usuario: str
    parametro: str
    region: str = "us-east-1"

    def __post_init__(self) -> None:
        # Van dentro de un script bash: solo caracteres seguros (igual que exige ne-acceso).
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,32}", self.usuario):
            raise ValueError("usuario RADIUS no válido")
        if not re.fullmatch(r"/netenforcer/radius/[A-Za-z0-9._-]{1,64}", self.parametro):
            raise ValueError("el parámetro debe ser /netenforcer/radius/<nombre>")
        if not re.fullmatch(r"[a-z]{2}-[a-z]+-\d", self.region):
            raise ValueError("región AWS no válida")

    @property
    def etiqueta(self) -> str:
        return f"RADIUS {self.usuario}"


def acceso_desde_config(config: dict[str, Any]) -> Acceso | None:
    """Lee `radius: {usuario, parametro}` de la configuración personal (None si no está)."""
    r = config.get("radius") or {}
    if not r.get("usuario") or not r.get("parametro"):
        return None
    return Acceso(r["usuario"], r["parametro"], config.get("region", "us-east-1"))


# Tiempo máximo de cada espera de un escenario (detección o vuelta a sync). Al agotarse, el
# comando SSM se cancela y se revierte (incidente del 02/11: una espera sin límite dejó el
# catálogo pegado mientras el servidor seguía inyectando).
LIMITE_FORZADO_S = 300
LIMITE_CRON_S = 720

# (script, intentos, cancelable=True) → (estado, salida, errores). Las reversiones se piden con
# cancelable=False: «Detener» corta la inyección o la espera, nunca la vuelta atrás.
Ssm = Callable[..., tuple[str, str, str]]


def limite(forzar: bool) -> int:
    return LIMITE_FORZADO_S if forzar else LIMITE_CRON_S


def intentos_para(limite_s: int) -> int:
    """Vueltas de consulta a SSM (≥ 3 s cada una) para cubrir la espera remota con holgura."""
    return limite_s // 3 + 30


@dataclass
class Resultado:
    """Lo que pasó con un escenario (se guarda en JSON y en la tabla de resumen)."""

    id: str
    equipo: str
    titulo: str
    esperado: str
    obtenido: str = ""
    deteccion_s: int | None = None
    restauracion_s: int | None = None
    restaurado: bool = False
    linea_encontrada: bool | None = None
    diff: list[str] = field(default_factory=list)
    carpeta: str = ""
    error: str = ""
    resuelto_por: str = ""  # "consola" (reversión automática) o "NOC" (botón Rollback)
    pendiente: str = ""  # archivo en pendientes/ si el drift quedó abierto
    inyectado: bool = (
        True  # False si la precondición (equipo en sync) lo impidió: nada que revertir
    )
    acceso: str = ""  # "RADIUS <usuario>", "plataforma (sin usuario)" o "API Meraki"
    syslog_lineas: int | None = None  # líneas device-config que dejó ne-acceso al inyectar
    evento_noc: str = ""  # lo que quedó en el historial del NOC antes de revertir

    @property
    def veredicto(self) -> str:
        if not self.inyectado:
            return "NO INYECTADO"
        if self.error and not self.obtenido:
            return "ERROR"
        if self.pendiente:
            return "PENDIENTE (abierto)"
        if self.restauracion_s is not None and not self.restaurado:
            return "NO RESTAURADO"
        if self.esperado == "offline":  # AP: se vigila su estado, no su configuración
            return "OK" if self.obtenido == "offline" else "FALSO NEGATIVO"
        if self.esperado == "drift":
            if self.obtenido != "drift":
                return "FALSO NEGATIVO"
            return "OK" if self.linea_encontrada is not False else "OK (línea distinta)"
        return "OK" if self.obtenido == "sync" else "FALSO POSITIVO"


def cargar(ruta: Path = CATALOGO) -> list[dict[str, Any]]:
    """Lee el catálogo y valida lo mínimo para no inyectar algo que no se sabe revertir."""
    escenarios = yaml.safe_load(ruta.read_text(encoding="utf-8"))["escenarios"]
    ids = [e["id"] for e in escenarios] + [e["antes"] for e in escenarios if e.get("antes")]
    if len(ids) != len(set(ids)):
        raise ValueError("IDs repetidos en el catálogo de drift (contando los «antes:»)")
    for e in escenarios:
        if e["tipo"] not in TIPOS:
            raise ValueError(f"{e['id']}: tipo desconocido {e['tipo']}")
        if e["esperado"] not in ("drift", "sync", "offline"):
            raise ValueError(f"{e['id']}: esperado debe ser drift, sync u offline")
        if e["esperado"] == "offline" and e.get("vuelve") != "online":
            raise ValueError(f"{e['id']}: un escenario offline debe volver a online")
        if e["tipo"] == "l2" and not e.get("revertir"):
            raise ValueError(f"{e['id']}: un escenario l2 necesita su reversión")
        if e["tipo"] == "meraki" and e.get("mutacion") not in MUTACIONES:
            raise ValueError(f"{e['id']}: mutación Meraki desconocida")
        if e["tipo"] != "meraki" and not e.get("inyectar"):
            raise ValueError(f"{e['id']}: falta el comando de inyección")
    return escenarios


def alias_ids(ruta: Path = CATALOGO) -> dict[str, str]:
    """{ID anterior: ID vigente} desde los «antes:» del catálogo (QA-BGP-01 → DRIFT-R1-BGP-01).

    Sirve para leer corridas, pendientes y carpetas /root/drift/QA-… anteriores al 05/11. Son
    23 entradas en un diccionario: la búsqueda es directa y no pesa en la consola.
    """
    return {e["antes"]: e["id"] for e in cargar(ruta) if e.get("antes")}


def normalizar_id(eid: str, alias: dict[str, str] | None = None) -> str:
    """El ID vigente de un escenario, aunque llegue con el nombre anterior."""
    return (alias if alias is not None else alias_ids()).get(eid, eid)


def puede_noc(e: dict[str, Any]) -> bool:
    """True si el botón Rollback del NOC sabe restaurar este escenario."""
    if e["tipo"] == "meraki":
        return e.get("mutacion") in MUTACIONES_NOC
    return e["tipo"] in TIPOS_NOC and e["esperado"] == "drift"


def _respaldo(e: dict[str, Any]) -> str:
    if e["tipo"] == "frr":
        return (
            "docker exec $C vtysh -c 'show running-config' "
            "| grep -v -E '^(Building configuration|Current configuration:)' > $D/antes.conf\n"
            "chmod 600 $D/antes.conf\n"
        )
    if e["tipo"] == "iptables":
        return "docker exec $C iptables-save > $D/antes.rules\nchmod 600 $D/antes.rules\n"
    return "docker exec $C ip -o link > $D/antes.link\n"


def _clave_radius(acceso: Acceso) -> str:
    """Deja la clave en NE_PASS leyéndola en la EC2 (rol de la instancia), nunca en el comando."""
    py = (
        f'import boto3; print(boto3.client("ssm", region_name="{acceso.region}").get_parameter('
        f'Name="{acceso.parametro}", WithDecryption=True)["Parameter"]["Value"])'
    )
    return (
        f"NE_PASS=$(python3 -c {shlex.quote(py)} 2>/dev/null) || "
        f'{{ echo "NO_INYECTADO=no se pudo leer la clave RADIUS ({acceso.parametro})"; exit 3; }}\n'
    )


def _ne_acceso(equipo: str, acceso: Acceso, *args: str) -> str:
    """Llamada a ne-acceso con el usuario personal; canal consola-r4 en el syslog."""
    return (
        f'NE_USER={acceso.usuario} NE_PASS="$NE_PASS" NE_CANAL=consola-r4 {NE_ACCESO} '
        f"{equipo} " + " ".join(shlex.quote(a) for a in args)
    )


def _cuerpo_reversion_radius(e: dict[str, Any], acceso: Acceso) -> str:
    """revertir.sh por ne-acceso: la vuelta atrás también queda atribuida a la persona."""
    eq = e["equipo"]
    if e["tipo"] == "frr":
        cuerpo = (
            "docker cp $D/antes.conf $C:/tmp/drift-antes.conf\n"
            + _ne_acceso(
                eq,
                acceso,
                "--sh",
                "python3 /usr/lib/frr/frr-reload.py --reload /tmp/drift-antes.conf > /dev/null; "
                "rm -f /tmp/drift-antes.conf",
            )
            + "\n"
        )
    elif e["tipo"] == "iptables":
        cuerpo = _ne_acceso(eq, acceso, "--sh", "iptables-restore") + " < $D/antes.rules\n"
    else:
        cuerpo = _ne_acceso(eq, acceso, "--sh", e["revertir"]) + "\n"
    return _clave_radius(acceso) + cuerpo


def _cuerpo_reversion(e: dict[str, Any]) -> str:
    """Comandos de revertir.sh: el respaldo completo (frr, iptables) o la reversión declarada."""
    if e["tipo"] == "frr":
        return (
            "docker cp $D/antes.conf $C:/tmp/drift-antes.conf\n"
            "docker exec $C python3 /usr/lib/frr/frr-reload.py --reload /tmp/drift-antes.conf "
            "> /dev/null\n"
            "docker exec $C rm -f /tmp/drift-antes.conf\n"
        )
    if e["tipo"] == "iptables":
        return "docker exec -i $C iptables-restore < $D/antes.rules\n"
    return f"docker exec $C sh -c {shlex.quote(e['revertir'])}\n"


def _api_py(dispositivo: str) -> str:
    """Encabezado Python para leer la API del NOC desde la EC2 (token de servicio y resolver())."""
    return f"""
import json, os, re, time, urllib.request
API = "{API_NOC}"
def token_servicio():
    # Con el login activo, la API exige sesión: los procesos locales usan el token de servicio
    # de solo lectura (archivo de root indicado en AUTH_SERVICE_TOKEN_FILE). Sin login, vacío.
    for env in {ENV_API!r}:
        try:
            m = re.search(r"^AUTH_SERVICE_TOKEN_FILE=(.+)$", open(env).read(), re.M)
            if m:
                return open(m.group(1).strip().strip('"')).read().strip()
        except OSError:
            pass
    return ""
TOKEN = token_servicio()
def leer(ruta):
    cab = {{"X-Service-Token": TOKEN}} if TOKEN else {{}}
    return json.load(urllib.request.urlopen(urllib.request.Request(ruta, headers=cab), timeout=20))
def resolver():
    ids = [d["id"] for d in leer(API)]
    return "{dispositivo}" if "{dispositivo}" in ids else next(
        (i for i in ids if i.startswith("{dispositivo}")), "{dispositivo}")
"""


def script_previo(dispositivo: str) -> str:
    """Precondición: imprime PREVIO=<estado del equipo en el NOC> (sync, drift…), sin tocar nada.

    Si el equipo ya tiene drift, el respaldo guardaría ese drift y la reversión lo volvería a
    inyectar (incidente del 02/11 con BGP-02): por eso solo se inyecta sobre un equipo en sync.
    """
    sondeo = (
        _api_py(dispositivo)
        + """
try:
    print("PREVIO=" + leer(API + "/" + resolver())["status"])
except Exception:
    print("PREVIO=error-api")
"""
    )
    return f"python3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"


def carpeta_nueva(e: dict[str, Any], ahora: datetime | None = None) -> str:
    """Carpeta del escenario en la EC2, decidida antes de lanzar el comando: así la consola sabe
    dónde está revertir.sh aunque cancele la inyección a medias y no reciba la salida."""
    return f"/root/drift/{e['id']}-{(ahora or datetime.now()):%Y%m%d-%H%M%S}"


def _espera(
    dispositivo: str, esperado: str, forzar: bool, limite: int, carpeta: str, estricto: bool = False
) -> str:
    """Corre el pipeline (o espera al cron) y consulta la API del NOC hasta ver el estado.

    Con ``estricto``, también `sync` se espera hasta verlo (rollback desde el NOC); si no, basta
    la primera corrida del pipeline tras T0 (la reversión de la consola ya es inmediata).
    Con ``estricto`` el estado se lee desde la primera vuelta, sin esperar otra corrida: el
    Rollback del NOC deja el equipo en sync por sí mismo (03/11: la espera no vio un Rollback
    hecho en vivo porque aguardaba una corrida nueva del pipeline).
    Imprime ESTADO=, SEGUNDOS= (desde T0) y una línea DIFF: por cada línea agregada o quitada.
    """
    basta_una = "False" if estricto else f'"{esperado}" == "sync"'
    sin_corrida = "True" if estricto else "False"
    pipeline = (
        f"flock -w {limite} /run/netenforcer-pipeline.lock "
        "/opt/netenforcer/netenforcer-pipeline-ec2.sh "
        f"> {carpeta}/pipeline-$$.log 2>&1 || true\n"
        if forzar
        else ""
    )
    sondeo = (
        _api_py(dispositivo)
        + f"""
T0 = float(os.environ["T0"])
d = {{"status": "sin-respuesta", "diff": []}}
while True:
    corrio = {sin_corrida} or (
        os.path.exists("{ULTIMA_CORRIDA}") and os.path.getmtime("{ULTIMA_CORRIDA}") > T0
    )
    if corrio:
        try:
            d = leer(API + "/" + resolver())
        except Exception as exc:
            d = {{"status": "error-api", "diff": [], "detalle": str(exc)}}
        if d["status"] == "{esperado}" or {basta_una}:
            break
    if time.time() - T0 > {limite}:
        break
    time.sleep(5)
print("ESTADO=" + d["status"])
print("SEGUNDOS=%d" % (time.time() - T0))
for l in d.get("diff", []):
    if l.get("type") in ("added", "removed"):
        print("DIFF:" + ("+ " if l["type"] == "added" else "- ") + l["text"])
"""
    )
    return pipeline + f"python3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"


def _precondicion_radius(e: dict[str, Any], acceso: Acceso) -> str:
    """ne-acceso instalado con --sh, clave legible y login aceptado, antes de tocar nada."""
    if e["equipo"] not in EQUIPOS_ACCESO:
        raise ValueError(f"{e['id']}: ne-acceso no conoce el equipo {e['equipo']}")
    return (
        f"grep -q -e '--sh' {NE_ACCESO} 2>/dev/null || "
        '{ echo "NO_INYECTADO=ne-acceso no está instalado o no tiene --sh"; exit 3; }\n'
        + _clave_radius(acceso)
        + _ne_acceso(e["equipo"], acceso, "--check")
        + " > /dev/null 2>&1 || "
        f'{{ echo "NO_INYECTADO=login RADIUS rechazado para {acceso.usuario}"; exit 3; }}\n'
        f'echo "ACCESO={acceso.etiqueta}"\n'
    )


def script_inyectar(
    e: dict[str, Any],
    forzar: bool = True,
    limite: int = LIMITE_CRON_S,
    carpeta: str | None = None,
    acceso: Acceso | None = None,
) -> str:
    """Precondición (equipo en sync), respaldo, revertir.sh, inyección y espera del drift.

    Con ``acceso`` la inyección y revertir.sh entran por ne-acceso con login RADIUS (el syslog
    registra usuario y línea cambiada); sin él, por `docker exec` directo (acceso de plataforma).
    """
    carpeta = carpeta or carpeta_nueva(e)
    if acceso:
        previa = _precondicion_radius(e, acceso)
        # Cuerpo escrito con heredoc sin comillas: todo $ se escapa para que llegue literal.
        reversion = _cuerpo_reversion_radius(e, acceso).replace("$", "\\$")
        inyeccion = (
            f"SALIDA=$({_ne_acceso(e['equipo'], acceso, '--sh', e['inyectar'])} 2>&1) || "
            '{ echo "$SALIDA" | tail -3; exit 4; }\n'
            'echo "SYSLOG_LINEAS=$(echo "$SALIDA" | sed -n '
            "'s/^Cambios registrados en syslog: \\([0-9]*\\).*/\\1/p')\"\n"
            "unset NE_PASS\n"
        )
    else:
        previa = 'echo "ACCESO=plataforma (sin usuario)"\n'
        reversion = _cuerpo_reversion(e).replace("$C", "\\$C").replace("$D", "\\$D")
        inyeccion = f"docker exec $C sh -c {shlex.quote(e['inyectar'])}\n"
    return (
        "set -eu\n"
        + script_previo(e["equipo"]).replace("<<'EOP'\n", "<<'EOP' > /tmp/r4-previo.$$\n", 1)
        + "PREVIO=$(sed -n 's/^PREVIO=//p' /tmp/r4-previo.$$); rm -f /tmp/r4-previo.$$\n"
        + 'echo "PREVIO=$PREVIO"\n'
        + '[ "$PREVIO" = sync ] || { echo "ERROR=el equipo no está en sync: no se inyecta"; '
        + "exit 3; }\n"
        + previa
        + f"X={X}; C=$X-{e['equipo']}\n"
        f"D={shlex.quote(carpeta)}; mkdir -p $D; chmod 700 $D\n"
        'echo "CARPETA=$D"\n' + _respaldo(e) + "cat > $D/revertir.sh <<EOR\n"
        "#!/bin/bash\n"
        f"# Revierte {e['id']} ({e['titulo']})\n"
        "set -eu\n"
        "C=$C; D=$D\n" + reversion + "EOR\n"
        "chmod 700 $D/revertir.sh\n"
        "export T0=$(date +%s)\n"
        + inyeccion
        + 'echo "INYECTADO=$T0"\n'
        + _espera(e["equipo"], e["esperado"], forzar, limite, "$D")
    )


def script_probar_acceso(acceso: Acceso, equipo: str = "r1") -> str:
    """Solo lectura de configuración: ¿ne-acceso tiene --sh, la clave se lee y RADIUS acepta?"""
    e = {"id": "PRUEBA", "equipo": equipo}
    return "set -eu\n" + _precondicion_radius(e, acceso) + 'echo "AUTH=ok"\n'


def script_revertir(
    carpeta: str, dispositivo: str, forzar: bool = True, limite: int = LIMITE_CRON_S
) -> str:
    """Ejecuta revertir.sh (si la inyección alcanzó a dejarlo) y espera que el NOC vuelva a sync."""
    return (
        "set -eu\n"
        f"D={shlex.quote(carpeta)}\n"
        "export T0=$(date +%s)\n"
        'if [ -f $D/revertir.sh ]; then bash $D/revertir.sh; echo "REVERTIDO=1"; '
        'else echo "REVERTIDO=0"; mkdir -p $D; fi\n'
        + _espera(dispositivo, "sync", forzar, limite, "$D")
    )


def script_esperar(
    dispositivo: str, esperado: str, t0: float, forzar: bool, limite: int, estricto: bool = False
) -> str:
    """Solo la espera del NOC (Meraki: la inyección se hizo por API desde el PC)."""
    return (
        "set -eu\nD=/root/drift/meraki; mkdir -p $D; chmod 700 $D\n"
        f"export T0={int(t0)}\n" + _espera(dispositivo, esperado, forzar, limite, "$D", estricto)
    )


def script_esperar_noc(dispositivo: str, limite: int = LIMITE_NOC_S) -> str:
    """Espera, sin tocar nada, a que el NOC vuelva a `sync` tras el botón Rollback."""
    return (
        "set -eu\nD=/root/drift/noc; mkdir -p $D; chmod 700 $D\n"
        "export T0=$(date +%s)\n" + _espera(dispositivo, "sync", False, limite, "$D", estricto=True)
    )


def _escribir_json(carpeta: Path, nombre: str, datos: dict[str, Any]) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    return ruta


def guardar_pendiente(
    r: Resultado,
    e: dict[str, Any],
    entorno: str,
    reversion: dict[str, Any],
    base: Path = PENDIENTES,
    ahora: datetime | None = None,
    extra: dict[str, Any] | None = None,
) -> Path:
    """Deja el drift abierto registrado con todo lo necesario para revertirlo después.

    ``extra`` agrega campos (el lote guarda su sello y los ids del NOC que tocó).
    """
    ahora = ahora or datetime.now()
    datos = {
        **(extra or {}),
        "id": e["id"],
        "equipo": e["equipo"],
        "titulo": e["titulo"],
        "tipo": e["tipo"],
        "entorno": entorno,
        "creado": ahora.isoformat(timespec="seconds"),
        "deteccion_s": r.deteccion_s,
        "reversion": reversion,
    }
    return _escribir_json(base, f"{ahora:%Y-%m-%d_%H%M%S}_{e['id']}.json", datos)


def listar_pendientes(base: Path = PENDIENTES) -> list[dict[str, Any]]:
    """Drift abiertos (los cerrados se mueven a pendientes/cerrados/)."""
    if not base.is_dir():
        return []
    filas = []
    alias: dict[str, str] | None = None
    for ruta in sorted(base.glob("*.json")):
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if str(datos.get("id", "")).startswith("QA-") or str(datos.get("id", "")) in (
            "NEG-01",
            "NEG-02",
            "NEG-03",
        ):  # pendiente anterior al 05/11: se muestra con su ID vigente
            alias = alias if alias is not None else alias_ids()
            datos = {**datos, "id_antes": datos["id"], "id": normalizar_id(datos["id"], alias)}
        filas.append({**datos, "archivo": ruta.name})
    return filas


def cerrar_pendiente(archivo: str, como: str, base: Path = PENDIENTES) -> Path:
    """Marca el pendiente como resuelto (``NOC`` o ``consola``) y lo archiva."""
    ruta = base / Path(archivo).name
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    datos["cerrado"] = {"como": como, "cuando": datetime.now().isoformat(timespec="seconds")}
    destino = _escribir_json(base / "cerrados", ruta.name, datos)
    ruta.unlink()
    return destino


def leer_salida(salida: str) -> tuple[dict[str, str], list[str]]:
    """Separa las líneas CLAVE=valor y las líneas DIFF: de la salida del script remoto."""
    datos: dict[str, str] = {}
    diff: list[str] = []
    for linea in salida.splitlines():
        if linea.startswith("DIFF:"):
            diff.append(linea[5:])
        elif "=" in linea and linea.split("=", 1)[0].isupper():
            clave, valor = linea.split("=", 1)
            datos[clave] = valor.strip()
    return datos, diff


def anotar_deteccion(r: Resultado, e: dict[str, Any], salida: str, errores: str = "") -> None:
    datos, diff = leer_salida(salida)
    r.carpeta = datos.get("CARPETA", r.carpeta)
    r.obtenido = datos.get("ESTADO", "")
    r.deteccion_s = int(datos["SEGUNDOS"]) if "SEGUNDOS" in datos else None
    r.diff = diff
    r.acceso = datos.get("ACCESO", r.acceso)
    if datos.get("SYSLOG_LINEAS", "").isdigit():
        r.syslog_lineas = int(datos["SYSLOG_LINEAS"])
    if e.get("linea") and r.obtenido == "drift":
        r.linea_encontrada = any(e["linea"] in d for d in diff)
    if not r.obtenido:
        r.error = (errores or salida).strip()[-300:]


def anotar_restauracion(
    r: Resultado, salida: str, errores: str = "", esperado: str = "sync"
) -> None:
    datos, _ = leer_salida(salida)
    r.restaurado = datos.get("ESTADO") == esperado
    r.restauracion_s = int(datos["SEGUNDOS"]) if "SEGUNDOS" in datos else None
    if r.restaurado:
        r.resuelto_por = "consola"
    else:
        r.error = (r.error + " · reversión: " + (errores or salida).strip()[-200:]).strip(" ·")


# --- Meraki: mutaciones (función pura: estado actual → ruta, cuerpo nuevo y cuerpo para revertir)


def _reglas_l3(actual: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {**{k: r.get(k) for k in CAMPOS_L3}, "syslogEnabled": False}
        for r in actual.get("rules", [])
        if r.get("comment") != "Default rule"
    ]


def l3_permitir_todo(cliente: Cliente, red: str) -> tuple[str, Any, Any]:
    ruta = f"/networks/{red}/appliance/firewall/l3FirewallRules"
    antes = _reglas_l3(cliente.get(ruta))
    regla = {
        "comment": "DRIFT-MX-MRK-01 permitir todo",
        "policy": "allow",
        "protocol": "any",
        "srcPort": "Any",
        "srcCidr": "Any",
        "destPort": "Any",
        "destCidr": "Any",
        "syslogEnabled": False,
    }
    return ruta, {"rules": [regla, *antes]}, {"rules": antes}


def puerto_habilitar(cliente: Cliente, red: str, puerto: str = "15") -> tuple[str, Any, Any]:
    equipos = cliente.get(f"/networks/{red}/devices")
    serial = next(d["serial"] for d in equipos if str(d.get("model", "")).startswith("MS"))
    ruta = f"/devices/{serial}/switch/ports/{puerto}"
    actual = cliente.get(ruta)
    campos = ("enabled", "type", "vlan", "name")
    antes = {k: actual.get(k) for k in campos}
    return ruta, {"enabled": True, "type": "access", "vlan": 10, "name": "DRIFT-PIRATA"}, antes


def puerto_apagar(
    cliente: Cliente, red: str, switch: str = "Perimetral 1", puerto: str = "2"
) -> tuple[str, Any, Any]:
    """Apaga un puerto de un switch MS: drift de configuración del switch (≈ 15 s en el NOC).

    Es el drift rápido para el catálogo y el video; la caída del AP (DRIFT-AP1-MRK-05) va aparte.
    Si el AP está en ese puerto, queda fuera de línea hasta revertir.
    """
    equipos = cliente.get(f"/networks/{red}/devices")
    d = next(
        (
            x
            for x in equipos
            if x.get("name") == switch and str(x.get("model", "")).startswith("MS")
        ),
        None,
    )
    if d is None:
        raise RuntimeError(f"no está el switch {switch} en la red")
    ruta = f"/devices/{d['serial']}/switch/ports/{puerto}"
    if not cliente.get(ruta).get("enabled"):
        raise RuntimeError(f"el puerto {puerto} de {switch} ya está apagado: revísalo antes")
    return ruta, {"enabled": False}, {"enabled": True}


def l7_quitar_primera(cliente: Cliente, red: str) -> tuple[str, Any, Any]:
    ruta = f"/networks/{red}/appliance/firewall/l7FirewallRules"
    reglas = [
        {
            "policy": r["policy"],
            "type": r["type"],
            "value": {"id": r["value"]["id"]} if isinstance(r["value"], dict) else r["value"],
        }
        for r in cliente.get(ruta).get("rules", [])
    ]
    if not reglas:
        raise RuntimeError("no hay reglas L7 que quitar: aplica antes la línea base (etapa A)")
    return ruta, {"rules": reglas[1:]}, {"rules": reglas}


def vlan_renombrar(cliente: Cliente, red: str, vlan: int = 40) -> tuple[str, Any, Any]:
    ruta = f"/networks/{red}/appliance/vlans/{vlan}"
    nombre = cliente.get(ruta)["name"]
    return ruta, {"name": f"{nombre}-DRIFT"[:32]}, {"name": nombre}


def ap_puerto_apagar(cliente: Cliente, red: str, ap: str = "NE-LAB-AP1-P1") -> tuple[str, Any, Any]:
    """Apaga el puerto del switch donde LLDP ve al AP: el AP queda offline (tiene su propia
    fuente de 12 V, así que solo pierde el enlace). Requiere el DHCP guard con la MAC virtual
    del MX (30/10), o el AP no recupera su IP al volver."""
    for d in cliente.get(f"/networks/{red}/devices"):
        if not str(d.get("model", "")).startswith("MS"):
            continue
        for p in cliente.get(f"/devices/{d['serial']}/switch/ports/statuses"):
            if ap in str((p.get("lldp") or {}).get("systemName") or ""):
                ruta = f"/devices/{d['serial']}/switch/ports/{p['portId']}"
                if not cliente.get(ruta).get("enabled"):
                    raise RuntimeError(f"el puerto de {ap} ya está apagado: revísalo antes")
                return ruta, {"enabled": False}, {"enabled": True}
    raise RuntimeError(f"LLDP no muestra a {ap} en ningún switch (¿ya está offline?)")


MUTACIONES: dict[str, Callable[[Cliente, str], tuple[str, Any, Any]]] = {
    "l3_permitir_todo": l3_permitir_todo,
    "puerto_habilitar": puerto_habilitar,
    "puerto_apagar": puerto_apagar,
    "l7_quitar_primera": l7_quitar_primera,
    "vlan_renombrar": vlan_renombrar,
    "ap_puerto_apagar": ap_puerto_apagar,
}


# --- Orquestación


def esperar_noc(r: Resultado, dispositivo: str, ssm: Ssm, limite: int = LIMITE_NOC_S) -> bool:
    """Espera el Rollback del NOC; True si el equipo volvió a `sync` dentro del plazo."""
    try:
        estado, salida, errores = ssm(script_esperar_noc(dispositivo, limite), limite // 3 + 30)
    except Exception as exc:  # noqa: BLE001 — queda pendiente, no se revierte solo
        r.error = (r.error + f" · espera del NOC: {exc}").strip(" ·")
        return False
    datos, _ = leer_salida(salida)
    if datos.get("ESTADO") == "sync":
        r.restaurado = True
        r.restauracion_s = int(datos["SEGUNDOS"]) if "SEGUNDOS" in datos else None
        r.resuelto_por = "NOC"
        return True
    return False


# --- Evento en el historial del NOC antes de revertir (09/11: 5 de 19 drift sin evento)

#: El NOC guarda un drift en su historial en el barrido que corre cada 20 s, no en el pipeline que
#: fuerza la consola. Antes de revertir se espera a ver el evento: sin esto, un drift revertido en
#: ~12 s a veces no alcanzaba a quedar registrado (prueba del 09/11 en PRD).
LIMITE_EVENTO_S = 45


def script_evento_noc(ids: list[str], t0: float, limite: int = LIMITE_EVENTO_S) -> str:
    """Solo lectura: espera (hasta ``limite``) un evento de drift nuevo de cada uno de ``ids``."""
    sondeo = (
        _api_py("")
        + f"""
from datetime import datetime
T0 = {float(t0)}
IDS = {ids!r}
def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0
t1 = time.time()
while True:
    try:
        ev = leer("{API_EVENTOS}")
    except Exception:
        ev = []
    n, quien = {{}}, {{}}
    for e in ev:
        h = e.get("hostId")
        if h in IDS and ts(e.get("createdAt")) >= T0 - 5:
            n[h] = n.get(h, 0) + 1
            if e.get("user"):
                quien.setdefault(h, set()).add(str(e["user"]))
    if all(n.get(i) for i in IDS) or time.time() - t1 > {int(limite)}:
        break
    time.sleep(5)
for i in IDS:
    print("LOTE|ATRIB|%s|%d|%s" % (i, n.get(i, 0), ",".join(sorted(quien.get(i, [])))))
"""
    )
    return f"python3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"


def anotar_evento(r: Resultado, salida: str) -> None:
    """Resume en ``r.evento_noc`` lo que el historial del NOC registró del drift."""
    filas = [f for f in leer_lote(salida) if f[0] == "ATRIB" and len(f) >= 4]
    if not filas:
        r.evento_noc = "no se pudo leer"
        return
    total = sum(int(f[2]) for f in filas if f[2].isdigit())
    usuarios = sorted({u for f in filas for u in f[3].split(",") if u})
    if total == 0:
        r.evento_noc = "sin evento en el NOC"
    else:
        r.evento_noc = f"{total} · {', '.join(usuarios) or 'sin usuario'}"


def esperar_evento(r: Resultado, ids: list[str], t0: float, ssm: Ssm) -> None:
    """Tras detectar el drift, espera su evento en el historial del NOC (best-effort)."""
    try:
        _, salida, _ = ssm(script_evento_noc(ids, t0), intentos_para(LIMITE_EVENTO_S), False)
        anotar_evento(r, salida)
    except Exception as exc:  # noqa: BLE001 — no detiene la reversión
        r.evento_noc = f"no se pudo leer ({str(exc)[:60]})"


def correr_lab(
    e: dict[str, Any],
    ssm: Ssm,
    pausa: Callable[[Resultado], None] = lambda r: None,
    forzar: bool = True,
    noc: bool = False,
    entorno: str = "QA",
    pendientes: Path = PENDIENTES,
    esperar: bool = True,
    acceso: Acceso | None = None,
    evento: bool = False,
) -> Resultado:
    """Un escenario del lab. La reversión corre siempre que exista la carpeta de respaldo.

    Con ``acceso``, la inyección y la reversión entran por ne-acceso con login RADIUS; sin él,
    por `docker exec` (acceso de plataforma, sin usuario en el NOC).

    Con ``noc``, tras la detección se espera el Rollback del NOC; si no llega, el drift queda
    abierto en ``pendientes`` con su ``revertir.sh`` (no se revierte solo). Con ``noc`` y sin
    ``esperar``, queda abierto en ``pendientes`` de inmediato (drift acumulados en el NOC).
    """
    r = Resultado(e["id"], e["equipo"], e["titulo"], e["esperado"])
    tope = limite(forzar)
    intentos = intentos_para(tope)
    # La carpeta se decide aquí: si la inyección se corta sin salida, igual se sabe qué revertir.
    r.carpeta = carpeta_nueva(e)
    dejar_al_noc = False
    no_inyectado = False
    r.acceso = acceso.etiqueta if acceso else "plataforma (sin usuario)"
    try:
        t_inyeccion = time.time()
        estado, salida, errores = ssm(script_inyectar(e, forzar, tope, r.carpeta, acceso), intentos)
        datos = leer_salida(salida)[0]
        previo = datos.get("PREVIO")
        if previo and previo != "sync":
            no_inyectado = True
            r.inyectado = False
            r.error = (
                f"no se inyectó: el equipo estaba en «{previo}» en el NOC (debe estar en sync)"
            )
        elif "NO_INYECTADO" in datos:  # precondición del login RADIUS: no se tocó nada
            no_inyectado = True
            r.inyectado = False
            r.error = f"no se inyectó: {datos['NO_INYECTADO']}"
        else:
            anotar_deteccion(r, e, salida, errores if estado != "Success" else "")
            if evento and r.obtenido == "drift":
                esperar_evento(r, [e["equipo"]], t_inyeccion, ssm)
            pausa(r)
            dejar_al_noc = noc and r.obtenido == "drift"
    except Exception as exc:  # noqa: BLE001 — se revierte igual
        r.error = str(exc)
    finally:
        if dejar_al_noc:
            if not esperar or not esperar_noc(r, e["equipo"], ssm):
                r.pendiente = guardar_pendiente(
                    r, e, entorno, {"carpeta": r.carpeta}, pendientes
                ).name
        elif not no_inyectado:
            try:
                estado, salida, errores = ssm(
                    script_revertir(r.carpeta, e["equipo"], forzar, tope), intentos, False
                )
                anotar_restauracion(r, salida, errores if estado != "Success" else "")
            except Exception as exc:  # noqa: BLE001
                r.error = (r.error + f" · reversión falló: {exc}").strip(" ·")
    return r


def correr_meraki(
    e: dict[str, Any],
    cliente: Cliente,
    red: str,
    ssm: Ssm,
    pausa: Callable[[Resultado], None] = lambda r: None,
    forzar: bool = True,
    reloj: Callable[[], float] = time.time,
    noc: bool = False,
    entorno: str = "QA",
    pendientes: Path = PENDIENTES,
    respaldos: Path = MERAKI_ANTES,
    esperar: bool = True,
    evento: bool = False,
) -> Resultado:
    """Un escenario Meraki: PUT por API, espera del NOC por SSM y PUT de reversión.

    El estado previo se escribe en disco antes del PUT. Con ``noc``, igual que en el lab:
    se espera el Rollback del NOC (salvo sin ``esperar``) y, si no llega, queda pendiente con
    el PUT de reversión.
    """
    r = Resultado(e["id"], e["equipo"], e["titulo"], e["esperado"])
    r.acceso = "API Meraki (change log con el usuario de la API key)"
    # Un AP tarda minutos en caer y en volver a la nube: su escenario declara un límite mayor.
    tope = int(e.get("limite", limite(forzar)))
    intentos = intentos_para(tope)
    vuelta = e.get("vuelve", "sync")
    if e["esperado"] != "offline":
        _, salida, _ = ssm(script_previo(e["equipo"]), 30)
        previo = leer_salida(salida)[0].get("PREVIO", "sin respuesta")
        if previo != "sync":
            r.inyectado = False
            r.error = (
                f"no se inyectó: el equipo estaba en «{previo}» en el NOC (debe estar en sync)"
            )
            return r
    ruta, nuevo, antes = MUTACIONES[e["mutacion"]](cliente, red)
    r.carpeta = f"API {ruta}"
    reversion = {"metodo": "PUT", "ruta": ruta, "cuerpo": antes}
    _escribir_json(respaldos, f"{datetime.now():%Y-%m-%d_%H%M%S}_{e['id']}.json", reversion)
    dejar_al_noc = False
    try:
        t0 = reloj()
        cliente.put(ruta, nuevo)
        estado, salida, errores = ssm(
            script_esperar(e["equipo"], e["esperado"], t0, forzar, tope), intentos
        )
        anotar_deteccion(r, e, salida, errores if estado != "Success" else "")
        if evento and r.obtenido == "drift":
            equipos_red = cliente.get(f"/networks/{red}/devices")
            esperar_evento(r, ids_noc_meraki(ruta, equipos_red), t0, ssm)
        pausa(r)
        dejar_al_noc = noc and r.obtenido == "drift"
    except Exception as exc:  # noqa: BLE001
        r.error = str(exc)
    finally:
        if dejar_al_noc:
            if not esperar or not esperar_noc(r, e["equipo"], ssm):
                r.pendiente = guardar_pendiente(r, e, entorno, reversion, pendientes).name
        else:
            try:
                t0 = reloj()
                cliente.put(ruta, antes)
                estado, salida, errores = ssm(
                    script_esperar(
                        e["equipo"], vuelta, t0, forzar, tope, estricto=vuelta != "sync"
                    ),
                    intentos,
                    False,
                )
                anotar_restauracion(r, salida, errores if estado != "Success" else "", vuelta)
            except Exception as exc:  # noqa: BLE001
                r.error = (r.error + f" · reversión falló: {exc}").strip(" ·")
    return r


def metricas(resultados: list[Resultado]) -> dict[str, Any]:
    """Indicadores del sprint: detección, falsos positivos y tiempos (promedio y máximo)."""
    positivos = [r for r in resultados if r.esperado in ("drift", "offline")]
    negativos = [r for r in resultados if r.esperado == "sync"]
    det = [
        r.deteccion_s for r in positivos if r.obtenido == r.esperado and r.deteccion_s is not None
    ]
    res = [r.restauracion_s for r in resultados if r.restaurado and r.restauracion_s is not None]
    return {
        "escenarios": len(resultados),
        "detectados": f"{sum(r.obtenido == r.esperado for r in positivos)}/{len(positivos)}",
        "falsos_positivos": sum(r.obtenido == "drift" for r in negativos),
        "linea_correcta": sum(r.linea_encontrada is True for r in positivos),
        "restaurados": f"{sum(r.restaurado for r in resultados)}/{len(resultados)}",
        "deteccion_prom_s": round(sum(det) / len(det), 1) if det else None,
        "deteccion_max_s": max(det) if det else None,
        "restauracion_prom_s": round(sum(res) / len(res), 1) if res else None,
    }


def guardar(
    resultados: list[Resultado],
    modo: str,
    base: Path = RESULTADOS,
    ahora: datetime | None = None,
    entorno: str = "QA",
    eventos: list[dict[str, str]] | None = None,
) -> Path:
    """Deja resultados.json y resumen.md (tabla para el informe y la bitácora) fuera de Git.

    ``eventos``: lo que la prueba dejó en el historial del NOC (``leer_eventos_noc``), para
    cruzar uno a uno el registro de la consola con la base del NOC.
    """
    ahora = ahora or datetime.now()
    carpeta = base / f"{ahora:%Y-%m-%d_%H%M%S}_{entorno}"
    carpeta.mkdir(parents=True, exist_ok=True)
    m = metricas(resultados)
    filas = [{**asdict(r), "veredicto": r.veredicto} for r in resultados]
    datos: dict[str, Any] = {"modo": modo, "metricas": m, "escenarios": filas}
    if eventos is not None:
        datos["eventos_noc"] = eventos
    (carpeta / "resultados.json").write_text(
        json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    tabla = [
        f"# Pruebas de drift en {entorno} — {ahora:%Y-%m-%d %H:%M}",
        "",
        f"Modo: {modo}. Detectados {m['detectados']} · falsos positivos {m['falsos_positivos']} · "
        f"restaurados {m['restaurados']} · detección promedio {m['deteccion_prom_s']} s "
        f"(máx. {m['deteccion_max_s']} s) · restauración promedio {m['restauracion_prom_s']} s.",
        "",
        "| ID | Equipo | Acceso | Esperado | Obtenido | Detección (s) | Evento en el NOC "
        "| Restauración (s) | Resuelto por | Veredicto |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        tabla.append(
            f"| {r.id} | {r.equipo} | {r.acceso or '—'} | {r.esperado} | {r.obtenido or '—'} | "
            f"{r.deteccion_s if r.deteccion_s is not None else '—'} | {r.evento_noc or '—'} | "
            f"{r.restauracion_s if r.restauracion_s is not None else '—'} | "
            f"{r.resuelto_por or '—'} | {r.veredicto} |"
        )
    if eventos is not None:
        tabla += ["", *tabla_eventos_noc(eventos)]
    (carpeta / "resumen.md").write_text("\n".join(tabla) + "\n", encoding="utf-8")
    return carpeta


# --- Lo que una prueba deja en el historial del NOC (base de datos, «Eventos de auditoría»)

API_EVENTOS_TODOS = "http://127.0.0.1:8000/api/audit-events?days=1&limit=2000"


def script_eventos_noc(desde: float) -> str:
    """Solo lectura: los eventos del NOC creados desde ``desde`` (epoch), uno por línea."""
    sondeo = (
        _api_py("")
        + f"""
from datetime import datetime
def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0
try:
    ev = leer("{API_EVENTOS_TODOS}")
except Exception as exc:
    ev = []
    print("LOTE|ERROR|" + str(exc)[:200])
for e in sorted(ev, key=lambda x: ts(x.get("createdAt"))):
    t = ts(e.get("createdAt"))
    if t < {float(desde)}:
        continue
    campos = [str(e.get(k) or "") for k in ("id", "category", "hostId", "action", "status",
              "user", "resolvedBy", "reason", "line")]
    # Solo si la IP de origen ya llegó (sí/vacío): la IP misma no sale del NOC.
    campos.append("sí" if e.get("sourceIp") else "")
    hora = datetime.fromtimestamp(t).strftime("%H:%M:%S")
    print("LOTE|EV|" + hora + "|" + "|".join(c.replace("|", "/")[:80] for c in campos))
"""
    )
    return f"python3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"


def leer_eventos_noc(salida: str) -> list[dict[str, str]]:
    claves = ("hora_utc", "id", "categoria", "equipo", "accion", "estado", "usuario",
              "resuelto_por", "motivo", "linea", "ip_origen")  # fmt: skip
    return [dict(zip(claves, f[1:])) for f in leer_lote(salida) if f[0] == "EV" and len(f) >= 11]


def tabla_eventos_noc(eventos: list[dict[str, str]]) -> list[str]:
    """Markdown: cada evento que la prueba dejó en el NOC, con los «sin usuario» marcados."""
    sin = [e for e in eventos if e["categoria"] in ("drift", "accion") and not e["usuario"]]
    lineas = [
        "## Eventos que la prueba dejó en el historial del NOC",
        "",
        f"{len(eventos)} eventos leídos de la base del NOC al terminar"
        + (f" · ⚠️ {len(sin)} sin usuario" if sin else " · todos con usuario")
        + ". Hora UTC de la EC2.",
        "",
        "| Hora (UTC) | ID | Tipo | Equipo | Acción | Usuario | Resuelto por | Motivo o línea |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in eventos:
        usuario = e["usuario"] or (
            "⚠️ SIN USUARIO" if e["categoria"] in ("drift", "accion") else "—"
        )
        lineas.append(
            f"| {e['hora_utc']} | {e['id']} | {e['categoria']} | {e['equipo']} | "
            f"{e['accion'] or e['estado'] or '—'} | {usuario} | {e['resuelto_por'] or '—'} | "
            f"{e['motivo'] or e['linea'] or '—'} |"
        )
    return lineas


# --- Lote para el video: todos los drift de una vez y una sola corrida del pipeline
#
# Los escenarios del lote se marcan con «lote: true» en el catálogo (revisados y aprobados por
# R4). Reglas que hacen seguro el lote, verificadas antes de tocar nada:
#   - solo drift que el botón Rollback del NOC sabe restaurar (nada de negativos ni del AP);
#   - un escenario por equipo del NOC (en Meraki: uno de red en el MX y uno de puerto en el MS);
#   - todo el NOC en sync antes de empezar (ningún drift abierto, de nadie);
#   - cada escenario del lab deja respaldo y revertir.sh ANTES de inyectar; si una inyección
#     falla, se revierten en el acto las anteriores y el lote se cancela entero.
# Tras inyectar, una sola corrida del pipeline; luego se lee en el NOC que cada equipo esté en
# drift y que el evento guardado en la base del NOC tenga el usuario de quien prueba.

# Espera del usuario en la base del NOC, ya con cada equipo en drift (fase propia, visible).
LIMITE_ATRIBUCION_S = 60
API_EVENTOS = "http://127.0.0.1:8000/api/audit-events?category=drift&days=1&limit=1000"
MERAKI_PUERTOS = ("puerto_habilitar", "puerto_apagar")


def objetivo_lote(e: dict[str, Any]) -> str:
    """Equipo del NOC que toca el escenario: el del lab, o «meraki-mx» / «meraki-ms»."""
    if e["tipo"] != "meraki":
        return str(e["equipo"])
    return "meraki-ms" if e.get("mutacion") in MERAKI_PUERTOS else "meraki-mx"


_MERAKI_VISIBLE = {
    "meraki-mx": "Meraki MX (los 2, warm spare)",
    "meraki-ms": "Meraki MS (switch)",
}


def equipo_visible(e: dict[str, Any]) -> str:
    """A qué equipo de la topología le pega el escenario, tal como se busca en el NOC."""
    if e["tipo"] != "meraki":
        return str(e["equipo"])
    if e.get("mutacion") == "ap_puerto_apagar":
        return "Meraki AP1 (por su puerto del switch)"
    if e.get("mutacion") == "puerto_apagar":
        return "Meraki MS Perimetral 1 (puerto 2)"
    return _MERAKI_VISIBLE[objetivo_lote(e)]


def texto_escenario(e: dict[str, Any]) -> str:
    """«DRIFT-R1-BGP-01 → r1 · Quitar el filtro…»: lo que se ve en la lista de la tarea."""
    return f"{e['id']} → {equipo_visible(e)} · {e['titulo']}"


def del_lote(catalogo: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Escenarios marcados ``lote: true`` en el catálogo, en el orden del catálogo."""
    return [e for e in catalogo if e.get("lote")]


def validar_lote(escenarios: list[dict[str, Any]]) -> None:
    """Rechaza el lote entero si algún escenario no cumple las reglas (no inyecta nada)."""
    if not escenarios:
        raise ValueError("el catálogo no marca ningún escenario con «lote: true»")
    vistos: dict[str, str] = {}
    for e in escenarios:
        if e["esperado"] != "drift" or not puede_noc(e):
            raise ValueError(
                f"{e['id']}: el lote solo admite drift que el Rollback del NOC sabe restaurar"
            )
        objetivo = objetivo_lote(e)
        if objetivo in vistos:
            raise ValueError(
                f"{vistos[objetivo]} y {e['id']} tocan el mismo equipo ({objetivo}): "
                "el lote admite uno por equipo"
            )
        vistos[objetivo] = e["id"]


def ids_noc_meraki(ruta: str, equipos_red: list[dict[str, Any]]) -> list[str]:
    """IDs del NOC que cambian con un PUT: el del switch (ruta de puerto) o los MX de la red."""
    if ruta.startswith("/devices/"):
        return ["meraki-" + ruta.split("/")[2].lower()]
    return sorted(
        "meraki-" + str(d["serial"]).lower()
        for d in equipos_red
        if str(d.get("model", "")).startswith("MX")
    )


def script_estado_noc() -> str:
    """Solo lectura: una línea ``LOTE|EQUIPO|<id>|<estado>`` por equipo del NOC."""
    sondeo = (
        _api_py("")
        + """
try:
    for d in leer(API):
        print("LOTE|EQUIPO|" + str(d["id"]) + "|" + str(d.get("status")))
except Exception as exc:
    print("LOTE|ERROR|" + str(exc)[:200])
"""
    )
    return f"python3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"


def leer_lote(salida: str) -> list[list[str]]:
    """Líneas ``LOTE|...`` de la salida remota, ya separadas por «|»."""
    return [ln.split("|")[1:] for ln in salida.splitlines() if ln.startswith("LOTE|")]


def estados_noc(salida: str) -> dict[str, str]:
    return {f[1]: f[2] for f in leer_lote(salida) if f[0] == "EQUIPO" and len(f) >= 3}


def revisar_previo_lote(estados: dict[str, str], objetivos: list[str]) -> list[str]:
    """Motivos para NO inyectar: NOC sin respuesta, algún drift abierto u objetivo fuera de sync."""
    if not estados:
        return ["el NOC no respondió con la lista de equipos"]
    motivos = [f"{i} ya tiene drift abierto" for i, s in sorted(estados.items()) if s == "drift"]
    for i in objetivos:
        if i not in estados:
            motivos.append(f"{i} no aparece en el NOC")
        elif estados[i] not in ("sync", "drift"):
            motivos.append(f"{i} está en «{estados[i]}» (debe estar en sync)")
    return motivos


def _sondeo_deteccion(ids: list[str], limite: int) -> str:
    """Espera que todos los ids estén en drift tras la corrida e imprime estado y diff."""
    return (
        _api_py("")
        + f"""
T0 = float(os.environ["T0"])
IDS = {ids!r}
fin, ds, corrio = {{}}, {{}}, False
while True:
    corrio = os.path.exists("{ULTIMA_CORRIDA}") and os.path.getmtime("{ULTIMA_CORRIDA}") > T0
    if corrio:
        try:
            ds = {{d["id"]: d for d in leer(API)}}
        except Exception:
            ds = {{}}
        for i in IDS:
            if i not in fin and ds.get(i, {{}}).get("status") == "drift":
                fin[i] = int(time.time() - T0)
        if len(fin) == len(IDS):
            break
    if time.time() - T0 > {limite}:
        break
    time.sleep(3)
for i in IDS:
    estado = "drift" if i in fin else (ds.get(i, {{}}).get("status") or "sin-corrida")
    print("LOTE|NOC|%s|%s|%s" % (i, estado, fin.get(i, "")))
    if i in fin:
        try:
            for l in leer(API + "/" + i).get("diff", []):
                if l.get("type") in ("added", "removed"):
                    signo = "+ " if l["type"] == "added" else "- "
                    print("LOTE|DIFF|%s|%s" % (i, signo + l["text"].replace("|", "/")))
        except Exception:
            pass
"""
    )


def _sondeo_atribucion(ids: list[str], limite: int) -> str:
    """Lee en la base del NOC el usuario de cada evento nuevo de esos equipos (hasta ``limite``).

    Espera solo a los ``ids`` que quedaron en drift; los que no, no tienen evento que leer.
    """
    return (
        _api_py("")
        + f"""
from datetime import datetime
T0 = float(os.environ["T0"])
IDS = {ids!r}
def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0
t1 = time.time()
n, quien = {{}}, {{}}
while True:
    try:
        ev = leer("{API_EVENTOS}")
    except Exception:
        ev = []
    n, quien = {{}}, {{}}
    for e in ev:
        h = e.get("hostId")
        if h in IDS and ts(e.get("createdAt")) >= T0 - 5:
            n[h] = n.get(h, 0) + 1
            if e.get("user"):
                quien.setdefault(h, set()).add(str(e["user"]))
    if all(quien.get(i) for i in IDS) or time.time() - t1 > {limite}:
        break
    time.sleep(5)
for i in IDS:
    print("LOTE|ATRIB|%s|%d|%s" % (i, n.get(i, 0), ",".join(sorted(quien.get(i, [])))))
print("LOTE|FIN|%d" % (time.time() - T0))
"""
    )


def script_lote_inyectar(
    lab: list[dict[str, Any]],
    carpetas: dict[str, str],
    acceso: Acceso,
    carpeta_lote: str,
) -> str:
    """Fase 1 del lote: login de prueba, respaldos e inyecciones; imprime ``LOTE|T0|<epoch>``.

    Si una inyección falla, revierte las ya hechas (en orden inverso) y termina con código 4:
    el lote no queda a medias. El T0 se fija antes de la primera inyección y lo usan las fases
    siguientes (detección y atribución), cada una en su propio comando SSM para que la consola
    muestre el avance en vez de esperar todo junto (05/11: 2 min sin avance con el NOC al día).
    """
    previa = (
        "set -u\n"
        f"D_LOTE={shlex.quote(carpeta_lote)}; mkdir -p $D_LOTE; chmod 700 $D_LOTE\n"
        f"grep -q -e '--sh' {NE_ACCESO} 2>/dev/null || "
        '{ echo "NO_INYECTADO=ne-acceso no está instalado o no tiene --sh"; exit 3; }\n'
        + _clave_radius(acceso)
    )
    for e in lab:
        if e["equipo"] not in EQUIPOS_ACCESO:
            raise ValueError(f"{e['id']}: ne-acceso no conoce el equipo {e['equipo']}")
        previa += (
            _ne_acceso(e["equipo"], acceso, "--check") + " > /dev/null 2>&1 || "
            f'{{ echo "NO_INYECTADO=login RADIUS rechazado en {e["equipo"]}"; exit 3; }}\n'
        )
    preparar = ""
    for e in lab:
        reversion = _cuerpo_reversion_radius(e, acceso).replace("$", "\\$")
        preparar += (
            f"X={X}; C=$X-{e['equipo']}; D={shlex.quote(carpetas[e['id']])}\n"
            "mkdir -p $D; chmod 700 $D\n"
            + _respaldo(e)
            + "cat > $D/revertir.sh <<EOR\n#!/bin/bash\n"
            f"# Revierte {e['id']} ({e['titulo']}) — lote\n"
            "set -eu\nC=$C; D=$D\n" + reversion + "EOR\n"
            "chmod 700 $D/revertir.sh\n"
        )
    inyectar = (
        'HECHOS=""\n'
        "revertir_hechos() {\n"
        "  for d in $HECHOS; do\n"
        '    if bash $d/revertir.sh > /dev/null 2>&1; then echo "LOTE|REVERTIDO|$d"; '
        'else echo "LOTE|NO_REVERTIDO|$d"; fi\n'
        "  done\n"
        "}\n"
        "export T0=$(date +%s)\n"
    )
    for e in lab:
        inyectar += (
            f"SALIDA=$({_ne_acceso(e['equipo'], acceso, '--sh', e['inyectar'])} 2>&1) || "
            f'{{ echo "LOTE|FALLO|{e["id"]}|$(echo "$SALIDA" | tail -1)"; revertir_hechos; '
            "exit 4; }\n"
            f'HECHOS="{carpetas[e["id"]]} $HECHOS"\n'
            f'echo "LOTE|INYECTADO|{e["id"]}|$(echo "$SALIDA" | sed -n '
            "'s/^Cambios registrados en syslog: \\([0-9]*\\).*/\\1/p')\"\n"
        )
    inyectar += 'unset NE_PASS\necho "LOTE|T0|$T0"\n'
    return previa + preparar + inyectar


def script_lote_detectar(
    ids_noc: list[str], carpeta_lote: str, t0: int, limite: int = LIMITE_FORZADO_S
) -> str:
    """Fase 2 del lote: una corrida del pipeline y la espera a que cada id esté en drift."""
    sondeo = _sondeo_deteccion(ids_noc, limite)
    return (
        "set -u\n"
        f"export T0={int(t0)}\n"
        f"D_LOTE={shlex.quote(carpeta_lote)}; mkdir -p $D_LOTE; chmod 700 $D_LOTE\n"
        f"flock -w {limite} /run/netenforcer-pipeline.lock "
        "/opt/netenforcer/netenforcer-pipeline-ec2.sh > $D_LOTE/pipeline.log 2>&1 || true\n"
        f"python3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"
    )


def script_lote_atribucion(ids_noc: list[str], t0: int, limite: int = LIMITE_ATRIBUCION_S) -> str:
    """Fase 3 del lote: el usuario guardado en la base del NOC para cada equipo en drift."""
    sondeo = _sondeo_atribucion(ids_noc, limite)
    return f"export T0={int(t0)}\npython3 - <<'EOP'\n{sondeo.strip()}\nEOP\n"


def leer_t0(salida: str) -> int | None:
    """El T0 que dejó la fase de inyección (None si el comando no llegó a fijarlo)."""
    for f in leer_lote(salida):
        if f[0] == "T0" and len(f) > 1 and f[1].isdigit():
            return int(f[1])
    return None


def script_lote_revertir(
    lab: dict[str, str], ids_noc: list[str], carpeta_lote: str, limite: int = LIMITE_FORZADO_S
) -> str:
    """Revierte solo lo que siga abierto (lo que el NOC ya resolvió no se toca) y espera sync.

    ``lab`` es {id del NOC: carpeta con revertir.sh}. Meraki se revierte antes, desde el PC.
    """
    pares = " ".join(shlex.quote(f"{i}|{c}") for i, c in lab.items())
    abiertos = (
        _api_py("")
        + """
try:
    for d in leer(API):
        if d.get("status") != "sync":
            print(d["id"])
except Exception:
    pass
"""
    )
    esperar = (
        _api_py("")
        + f"""
T0 = float(os.environ["T0"])
IDS = {ids_noc!r}
ds = {{}}
while True:
    corrio = os.path.exists("{ULTIMA_CORRIDA}") and os.path.getmtime("{ULTIMA_CORRIDA}") > T0
    if corrio:
        try:
            ds = {{d["id"]: d.get("status") for d in leer(API)}}
        except Exception:
            ds = {{}}
        if all(ds.get(i) == "sync" for i in IDS):
            break
    if time.time() - T0 > {limite}:
        break
    time.sleep(3)
for i in IDS:
    print("LOTE|NOC|%s|%s|%d" % (i, ds.get(i) or "sin-corrida", time.time() - T0))
"""
    )
    return (
        "set -u\n"
        f"D_LOTE={shlex.quote(carpeta_lote)}; mkdir -p $D_LOTE; chmod 700 $D_LOTE\n"
        "export T0=$(date +%s)\n"
        f"python3 - <<'EOP' > $D_LOTE/abiertos.txt\n{abiertos.strip()}\nEOP\n"
        f"for par in {pares}; do\n"
        "  i=${par%%|*}; d=${par#*|}\n"
        '  if grep -qx "$i" $D_LOTE/abiertos.txt; then\n'
        "    if [ -f $d/revertir.sh ] && bash $d/revertir.sh > /dev/null 2>&1; then "
        'echo "LOTE|REVERTIDO|$i"; else echo "LOTE|NO_REVERTIDO|$i"; fi\n'
        '  else echo "LOTE|YA_EN_SYNC|$i"; fi\n'
        "done\n"
        f"flock -w {limite} /run/netenforcer-pipeline.lock "
        "/opt/netenforcer/netenforcer-pipeline-ec2.sh > $D_LOTE/pipeline-revertir.log 2>&1 "
        "|| true\n"
        f"python3 - <<'EOP'\n{esperar.strip()}\nEOP\n"
    )


# Ping en vivo del video (guion v4): host1 (LAN A) → host2 (LAN B). DRIFT-ACC2-L2-01 apaga el
# puerto de host2 en acc2: el ping se corta con el drift y vuelve con el Rollback del NOC.
PING_VIDEO = {"origen": "host1", "destino": "host2", "ip": "10.1.23.10"}


def comando_ping_vivo(origen: str, destino: str, ip: str) -> str:
    """Comando de solo lectura para una sesión interactiva de SSM: el ping estándar de Linux.

    Corre el ``ping`` de iputils de la EC2 dentro de la red de ``origen`` (``nsenter -n``), así
    la salida es la de siempre («64 bytes from … icmp_seq=… ttl=… time=… ms»). Con ``-O``
    escribe «no answer yet for icmp_seq=N» cuando no hay respuesta, para que el corte se vea; al
    cerrar con Ctrl+C muestra las estadísticas (paquetes perdidos).
    """
    for valor in (origen, destino, ip):
        if not re.fullmatch(r"[A-Za-z0-9.-]+", valor):
            raise ValueError(f"valor no permitido en el ping: {valor!r}")
    return (
        f'bash -c \'P=$(sudo docker inspect -f "{{{{.State.Pid}}}}" {X}-{origen}); '
        f'echo "root@{origen}:~# ping {ip}"; '
        f"sudo nsenter -t $P -n ping -O {ip}'"
    )
