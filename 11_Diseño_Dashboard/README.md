# 11_Diseño_Dashboard

Dashboard con el diseño NOC de NetEnforcer, conectado al motor (API) del lab. Un solo archivo,
sin build ni dependencias de Node.

- `NetEnforcer_Dashboard.html`: HTML + CSS + JS (incluye la simbología de equipos: switch, firewall, ap, router, pc, server, printer, phone).
- `servir.py`: servidor local (solo Python estándar) que sirve el HTML y reenvía `/api/*` al motor.

## Cómo usarlo en una prueba de laboratorio

1. Tener el motor accesible (la EC2 `netenforcer-lab` encendida, o la API local en `127.0.0.1:8000`).
2. Desde esta carpeta:

```powershell
python servir.py --api http://54.166.12.174      # API del lab en la EC2 (puerto 80, nginx)
python servir.py                                  # API local en http://127.0.0.1:8000
python servir.py --port 5180                      # puerto del dashboard (por defecto 5180)
```

3. Abrir http://localhost:5180/. Enlaces directos: `#topologia`, `#inventario`, `#eventos`,
   `#conectividad`, `#vpn` y `#equipo/r2`.

También sirve abrir el HTML con `?api=http://HOST` (requiere que la API permita CORS desde ese origen).

## De dónde salen los datos (no hay datos de ejemplo)

| Vista | Fuente |
|---|---|
| Inventario, KPIs, gráficos de Inicio | `GET /api/devices` + nodos de `GET /api/topology` |
| Comparación / Source of Truth de un equipo | `GET /api/devices/{id}` (diff) |
| Usuario y evidencia del cambio | `GET /api/attribution` (syslog + RADIUS; hoy r1 y r2) |
| Topología, Conectividad, VPN | `GET /api/topology` (cada 8 s) |
| Eventos de auditoría | Drift vigente de cada equipo + cambios de estado vistos con la página abierta |

Si el motor no responde se muestra un aviso y los contadores quedan en 0; no se inventan datos.

## Cosas a tener en cuenta

- El motor no entrega oficinas, severidades ni historial de eventos. El gráfico de Inicio agrupa por
  **sitio** (lab AWS / sitio Duoc · Meraki); no hay un gráfico de AP porque no hay APs registrados (queda en 0).
- «Marcar como revisada» solo se guarda en el navegador de quien la usa (no se comparte con el equipo).
- Las horas de los eventos de drift se muestran tal como las entrega el servidor (`lastCheck`).
- Es de solo lectura: no aplica cambios en los equipos.
