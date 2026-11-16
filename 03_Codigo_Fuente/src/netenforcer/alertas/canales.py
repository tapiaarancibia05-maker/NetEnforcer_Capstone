"""Canales de envío: Telegram (laboratorio) y Microsoft Teams por Workflows (empresa).

Los tokens y la URL del flujo viven solo en el ``.env`` de la EC2, nunca en Git. Cada canal lanza
la excepción de ``httpx`` si el envío falla; quien llama la registra y el barrido sigue.
"""

from __future__ import annotations

import httpx

from netenforcer.alertas.base import Aviso
from netenforcer.alertas.formato import formatear

_TELEGRAM_URL = "https://api.telegram.org/bot{token}/sendMessage"


class CanalTelegram:
    """Mensaje a un grupo de Telegram con la Bot API (``sendMessage``)."""

    nombre = "telegram"

    def __init__(self, token: str, chat_id: str, timeout: float = 5.0) -> None:
        self._token, self._chat_id, self._timeout = token, chat_id, timeout

    def enviar(self, aviso: Aviso) -> None:
        r = httpx.post(
            _TELEGRAM_URL.format(token=self._token),
            json={
                "chat_id": self._chat_id,
                "text": formatear(aviso),
                "disable_web_page_preview": True,
            },
            timeout=self._timeout,
        )
        r.raise_for_status()


class CanalTeams:
    """Mensaje a un canal de Teams con el flujo «Cuando se recibe una solicitud de webhook»."""

    nombre = "teams"

    def __init__(self, url: str, timeout: float = 5.0) -> None:
        self._url, self._timeout = url, timeout

    def enviar(self, aviso: Aviso) -> None:
        tarjeta = {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": "1.4",
            "body": [
                {"type": "TextBlock", "text": linea, "wrap": True}
                for linea in formatear(aviso).splitlines()
            ],
        }
        r = httpx.post(
            self._url,
            json={
                "type": "message",
                "attachments": [
                    {"contentType": "application/vnd.microsoft.card.adaptive", "content": tarjeta}
                ],
            },
            timeout=self._timeout,
        )
        r.raise_for_status()
