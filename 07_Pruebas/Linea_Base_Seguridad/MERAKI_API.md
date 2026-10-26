# Uso de la Dashboard API de Meraki — diseño y línea base (R4)

Versión 0.1 · 24-10-2026 · Responsable del documento: R4 (Giovanni). Aplicado en QA (sandbox);
PRD (lab) sin cambios hasta acuerdo del equipo.

## 1. Por qué importa

La organización Meraki del caso AFP UNO (Administradora de Fondos de Pensiones) es una sola para QA
(Quality Assurance, ambiente de pruebas) y PRD (producción). La Dashboard API (Application
Programming Interface) tiene un límite **por organización**, compartido por todas las aplicaciones
que la consultan. Si una aplicación lo agota, todas las demás reciben errores HTTP 429 (*Too Many
Requests*): el motor de drift deja de ver Meraki, el NOC (Network Operations Center) de Isidora pierde
datos y la consola R4 no puede auditar. En una empresa real eso es una pérdida de disponibilidad del
monitoreo, que la normativa exige mantener (NCG 278 D.9; Ley 21.663 art. 8 c).

Límites oficiales ([Cisco Meraki, *Rate Limit*](https://developer.cisco.com/meraki/api-v1/rate-limit/)):

| Límite | Valor |
|---|---|
| Por organización | 10 solicitudes/s en régimen estable, más una ráfaga de 10 adicionales en el primer segundo (30 en 2 s) |
| Por IP de origen | 100 solicitudes/s |
| Al superarlo | HTTP 429 con encabezado `Retry-After` (segundos que se debe esperar) |

## 2. Diagnóstico (24-10-2026, datos reales de `apiRequests`)

- En una hora, la EC2 de QA hizo **≈ 25 700 solicitudes** (20 623 con 200 y 5 051 con 429).
- **991 de las últimas 1 000** fueron a `configurationChanges`.
- Causa raíz: Meraki devuelve un enlace `next` que apunta a la **misma página** (`startingAfter` =
  hora del último cambio) y el cliente del motor lo seguía sin fin. Cada corrida del pipeline nunca
  terminaba, el cron (cada 5 min) lanzaba otra encima y se acumulaban.
- Consecuencias observadas: 429 en todo el proyecto desde el 23-10, servicio de arranque del lab en
  `failed` por tiempo (15 min) y el enlace del dashboard en "API Meraki sin datos".

## 3. Diseño adoptado en QA

| # | Medida | Dónde | Qué evita |
|---|---|---|---|
| 1 | **Corte de paginación**: se detiene si `next` repite una URL ya leída, si una página no trae datos nuevos o al llegar a 50 páginas | Cliente del motor (`extractor/meraki.py`) | El bucle infinito |
| 2 | **Ritmo limitado**: máx. 5 solicitudes/s por cliente (`MERAKI_MAX_RPS`) | Cliente del motor | Que una sola aplicación ocupe todo el límite |
| 3 | **Reintento con espera creciente**: respeta `Retry-After`, la duplica en cada intento (más un margen aleatorio), máx. 5 intentos | Cliente del motor | Reintentos en ráfaga |
| 4 | **Tope por corrida**: máx. 500 solicitudes (`MERAKI_MAX_REQUESTS`); al llegar, la corrida falla y se registra | Cliente del motor | Que un error de lógica se convierta en miles de consultas |
| 5 | **Un pipeline a la vez** (candado `flock`) en el cron y en el arranque | EC2 de QA (`pipeline-con-candado.sh`) | Corridas acumuladas |
| 6 | **Identificación de la aplicación** (`User-Agent: NetEnforcer/1.0`) | Cliente del motor | Consumo anónimo: en *API Analytics* se ve qué aplicación consume |
| 7 | **Lectura desde caché**: el dashboard y el NOC leen `meraki/latest.json`, no la API | Motor (ya era así) | Una consulta por cada refresco de pantalla |
| 8 | **Consola R4 autolimitada** a 4 solicitudes/s | `07_Pruebas/Consola_R4` | Competir con el pipeline durante una auditoría |

**Presupuesto por consumidor** (sobre 10 solicitudes/s de la org):

| Consumidor | Frecuencia | Solicitudes por ejecución | Ritmo máximo |
|---|---|---|---|
| Pipeline de drift (QA; PRD igual) | cada 5 min | ≈ 10 | 5/s |
| Recolector de eventos M4 → syslog | cada 5 min | 1–2 | — |
| Consola R4 y auditoría | a pedido | 5–40 | 4/s |
| Margen para el panel web y otros | — | — | resto |

## 4. Gestión de la API key (pendiente de acuerdo del equipo)

Hoy la EC2 de QA usa la API key **personal** de una integrante. Las acciones quedan a su nombre y, si
deja el equipo o rota su key, el monitoreo se cae. Recomendación, alineada con la práctica de la
industria:

1. **Identidad de servicio de solo lectura por ambiente** (por ejemplo `svc-netenforcer-qa` y
   `svc-netenforcer-prd`), con rol *read-only* en la organización. En Meraki la key hereda los
   permisos de la identidad que la crea.
2. **Escrituras** (cambios de configuración) solo con la key personal de R4 desde su PC, como se
   acordó el 22-10, y siempre con respaldo y reversión.
3. **Almacenamiento**: la key en AWS SSM Parameter Store como `SecureString` (cifrada), leída al
   arrancar; nunca en Git ni en texto plano en el `.env` versionado.
4. **Rotación cada 90 días**. Meraki permite 2 keys válidas por identidad, lo que permite rotar sin
   corte: se crea la nueva, se espera la propagación (unos minutos), se cambia y se revoca la
   anterior. **Revocación inmediata** ante la salida de un integrante o sospecha de filtración.

## 5. Monitoreo y evidencia

- **Control M7** de la línea base (`controles.yaml`): el consumo de la última hora debe tener
  ≤ 1 % de respuestas 429. Lo mide la pre-auditoría (consola R4, opción 4) con
  `GET /organizations/{id}/apiRequests/overview`.
- **Consola R4, opción 3**: muestra solicitudes y 429 de la última hora.
- **API Analytics** del panel (Organization → API & Webhooks): consumo por aplicación
  (`User-Agent`) y por administrador.

## 6. Respaldo normativo

| Medida | Norma |
|---|---|
| Disponibilidad del monitoreo (límite respetado, M7) | NCG 278 D.9 · Ley 21.663 art. 8 c · ISO 27001 A.8.6 (gestión de la capacidad) · NIST CSF PR.IR-04 |
| Identidad de servicio de solo lectura | NCG 278 D.5 · ISO 27001 A.8.2 (derechos de acceso privilegiado) · NIST CSF PR.AA-05 (mínimo privilegio) |
| Rotación y custodia de la key | NCG 278 D.6 e · ISO 27001 A.5.17 (información de autenticación) · CIS 3.11 |
| Consumo identificado y registrado | NCG 278 D.6 b · Ley 21.663 art. 8 b · CIS 8.2 |

## 7. Estado y reversión

| Pieza | QA | PRD | Responsable para PRD |
|---|---|---|---|
| Cliente del motor (medidas 1–4 y 6) | ✅ aplicado (respaldo `/root/respaldo-meraki-cliente-*`, reversión `/root/rollback-meraki-cliente.sh`) | Sin cambios | R2 (Cristian), por PR a `main` |
| Candado del pipeline (medida 5) | ✅ aplicado (reversión `/root/rollback-pipeline-candado.sh`) | Sin cambios | R2 (Cristian) o R1 (Constanza) |
| Identidad de servicio y key en Parameter Store | Pendiente | Pendiente | Decisión del equipo; R4 crea la identidad en Meraki |
| Control M7 y consola | ✅ | — | R4 |
