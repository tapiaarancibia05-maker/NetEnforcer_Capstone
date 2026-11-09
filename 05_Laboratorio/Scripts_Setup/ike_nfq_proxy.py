#!/usr/bin/env python3
"""
IKE NAT-T NFQUEUE Proxy para Meraki MX detrás de doble NAT.

Problema: El Meraki MX está detrás de un router hogar (doble NAT).
strongSwan envía IKE encapsulado en UDP 4500 (NONESP marker), pero el
Meraki responde en UDP 500. Este proxy:
  - OUTBOUND (queue 100): strip NONESP marker, dport 4500 → 500
  - INBOUND  (queue 101): sport → 4500; add NONESP marker solo a IKE
    (el MX manda también el ESP por el 500: ese va sin marcador)

Instalación:
  pip3 install netfilterqueue scapy   (o --break-system-packages)
  systemctl enable --now ike-nfq-proxy.service
"""

import sys
import logging
import signal
import threading
import netfilterqueue
from scapy.all import IP, UDP, Raw

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("/var/log/ike_nfq_proxy.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("ike_nfq")

NONESP = b"\x00\x00\x00\x00"
IKE_MIN = 28  # cabecera IKE mínima; keepalives 0xFF son 1 byte → ignorar


def handle_outbound(pkt):
    """Queue 100: EC2 → Meraki. Strip NONESP, rewrite dport 4500 → 500."""
    try:
        ip = IP(pkt.get_payload())
        udp = ip[UDP]
        payload = bytes(udp.payload)
        if len(payload) < 4:
            pkt.accept()
            return
        ike = payload[4:] if payload[:4] == NONESP else payload
        if payload[:4] == NONESP:
            log.info("OUT: stripped NONESP (%d IKE bytes), dport 4500->500", len(ike))
        new_pkt = IP(src=ip.src, dst=ip.dst) / UDP(sport=udp.sport, dport=500) / Raw(load=ike)
        pkt.set_payload(bytes(new_pkt))
        pkt.accept()
    except Exception as e:
        log.error("OUT error: %s", e)
        pkt.accept()


def es_ike(datos):
    """True si el payload UDP es IKEv2 (RFC 7296) y no ESP.

    El MX manda por el 500 tanto IKE como los datos cifrados (ESP en UDP). IKE trae la
    versión 2.0 (0x20) en el byte 17 y el largo total del mensaje en los bytes 24-27; un
    paquete ESP empieza con su SPI y no cumple ambas cosas.
    """
    return (
        len(datos) >= IKE_MIN
        and datos[17] == 0x20
        and int.from_bytes(datos[24:28], "big") == len(datos)
    )


def handle_inbound(pkt):
    """Queue 101: Meraki → EC2. Sport → 4500; NONESP solo a IKE (el ESP va sin marcador)."""
    try:
        ip = IP(pkt.get_payload())
        udp = ip[UDP]
        datos = bytes(udp.payload)
        if len(datos) < IKE_MIN:  # descartar keepalives NAT-T (0xFF, 1 byte)
            pkt.accept()
            return
        if es_ike(datos):
            log.info(
                "IN: %s:%d->:%d, %d bytes, NONESP + sport->4500",
                ip.src, udp.sport, udp.dport, len(datos),
            )
            carga = NONESP + datos
        else:
            # ESP en UDP: sin marcador, para que el kernel lo descifre (antes se marcaba
            # como IKE y strongSwan lo descartaba: el túnel negociaba pero no pasaban datos).
            carga = datos
        new_pkt = (
            IP(src=ip.src, dst=ip.dst)
            / UDP(sport=4500, dport=udp.dport)
            / Raw(load=carga)
        )
        pkt.set_payload(bytes(new_pkt))
        pkt.accept()
    except Exception as e:
        log.error("IN error: %s", e)
        pkt.accept()


def run_queue(qnum, handler, name):
    nfq = netfilterqueue.NetfilterQueue()
    nfq.bind(qnum, handler)
    log.info("%s listo en NFQUEUE %d", name, qnum)
    try:
        nfq.run()
    except Exception as e:
        log.error("%s error: %s", name, e)
    finally:
        nfq.unbind()


signal.signal(signal.SIGTERM, lambda s, f: sys.exit(0))
signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))

t1 = threading.Thread(target=run_queue, args=(100, handle_outbound, "OUT"), daemon=True)
t2 = threading.Thread(target=run_queue, args=(101, handle_inbound, "IN"), daemon=True)
t1.start()
t2.start()
t1.join()
t2.join()
