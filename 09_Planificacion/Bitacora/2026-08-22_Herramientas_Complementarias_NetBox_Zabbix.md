# Herramientas complementarias propuestas: NetBox + Zabbix

**Fecha:** 22 de agosto de 2026
**Estado:** Propuesta — pendiente de decisión definitiva junto con la arquitectura de infraestructura.
**Propuesto por:** Cristian Tapia (R2 + Integración)

## Contexto

Además del stack central de NetEnforcer (Python + Nornir + Diff Engine + FastAPI), se propone incorporar dos herramientas ampliamente utilizadas en la industria NetDevOps:

- **NetBox** — Source of Truth (SoT) para inventario de equipos, IPAM, y modelado de infraestructura de red.
- **Zabbix** — Monitoreo de disponibilidad, rendimiento y salud de dispositivos de red y servicios.

Ambas son open source y gratuitas.

---

## Aporte de cada herramienta al proyecto

### NetBox

**Qué es:** aplicación web open source para modelar y documentar redes. Es el estándar de facto de NetDevOps para gestión de inventario. Ofrece API REST completa.

**Aporte al APT:**
- Reemplaza (o complementa) los archivos YAML del Source of Truth con una interfaz visual profesional para el inventario de dispositivos.
- Nornir puede leer el inventario directamente desde NetBox mediante el plugin oficial `nornir-netbox`, eliminando la necesidad de mantener `hosts.yaml` a mano.
- Modela relaciones ricas: sitios, racks, dispositivos, interfaces, cables, VLANs, IPs, prefijos.
- Fortalece el mensaje NetDevOps: NetBox es la referencia industrial para "Network Source of Truth".
- Excelente argumento en el informe: adopción de herramientas estándar de la industria.

**Costo:** gratis (self-hosted). Requiere Docker, PostgreSQL, Redis. RAM mínima ~2 GB.

### Zabbix

**Qué es:** plataforma open source de monitoreo empresarial. Ampliamente usada en empresas latinoamericanas.

**Aporte al APT:**
- Complementa NetEnforcer con la visión de disponibilidad (up/down) y rendimiento (CPU, memoria, tráfico) de los equipos monitoreados.
- Provee alertas por SNMP y agentes, complementando las alertas de NetEnforcer (configuración) con alertas de estado (operacional).
- Permite construir un dashboard integral: "estado configuracional" (NetEnforcer) + "estado operacional" (Zabbix).
- Refuerza las competencias del perfil de egreso: C4 (mantener redes en pymes), C6 (administrar redes empresariales), C7 (monitorear políticas).

**Costo:** gratis (self-hosted). Requiere Docker o instalación nativa, base de datos MySQL/PostgreSQL. RAM mínima ~4 GB para uso ligero, 8 GB recomendado.

---

## Impacto en la arquitectura

**Requisito adicional de RAM:** NetBox (~2 GB) + Zabbix (~4-8 GB) suman **6-10 GB de RAM adicionales** que no estaban previstos en la arquitectura inicial.

**Opciones de despliegue a evaluar (una vez decidida la infraestructura por R1):**

1. **Todo en la misma VM del lab:** requiere VM con 16+ GB de RAM (Oracle E4.Flex 4/24 o AWS EC2 t3.xlarge).
2. **Herramientas separadas del lab:** el lab en una VM chica, NetBox + Zabbix + NetEnforcer en otra VM. Facilita el despliegue independiente.
3. **Todo containerizado con docker-compose:** un solo `docker-compose.yml` con todos los servicios (NetBox, Zabbix, NetEnforcer). Portable a cualquier VM que tenga Docker.

---

## Impacto en los roles del equipo

- **R1 María Bravo:** deberá dimensionar la VM del lab considerando RAM adicional. Podría tomar propiedad del despliegue de NetBox como extensión natural del Source of Truth (Fase 2).
- **R2 Cristian Tapia:** deberá adaptar el extractor Nornir para leer el inventario desde NetBox vía API en lugar de YAML plano (`nornir-netbox`). Cambio pequeño pero significativo en Fase 3.
- **R3 Isidora Jaramillo:** el dashboard NetEnforcer puede consumir datos de Zabbix vía API para mostrar estado operacional junto con estado configuracional. Extensión natural en Fase 5.
- **R4 Giovanni Borzone:** debe evaluar el impacto de seguridad (nuevos puertos expuestos, credenciales adicionales) y considerar NetBox/Zabbix en el pipeline CI/CD.

---

## Preguntas abiertas (a resolver cuando R1 defina infraestructura)

1. ¿Todo en una VM o separado en dos? Depende de cuántos GB de RAM esté disponible.
2. ¿NetBox como SoT único, o como capa visual sobre YAML? (Integración profunda vs. básica.)
3. ¿Zabbix se instala en Fase 2 (junto con el lab) o en Fase 5 (junto con el dashboard)?
4. ¿Se agrega una fase adicional al Gantt para integración con NetBox/Zabbix, o se incorpora dentro de las fases existentes?

---

## Recomendación técnica preliminar

Adoptar ambas herramientas — **agregan mucho valor profesional al proyecto** y las tres razones son fuertes:

1. **Industria real:** NetBox y Zabbix son estándares de la industria que empleadores DevOps buscan en un currículum.
2. **Coherencia con el mensaje:** NetEnforcer + NetBox + Zabbix = stack NetDevOps completo, no solo un script.
3. **Alineación con perfil de egreso:** refuerza C6, C7 y C11 con evidencia industrial-grade.

**Sugerencia de integración mínima viable:**
- NetBox como SoT del inventario (Nornir lo consume vía API).
- Zabbix como fuente de estado operacional (el dashboard NetEnforcer consulta su API).
- Ambos containerizados con Docker Compose en la VM que finalmente se elija.

---

## Referencias

- NetBox: https://netbox.dev/
- NetBox Docker: https://github.com/netbox-community/netbox-docker
- Zabbix: https://www.zabbix.com/
- Zabbix Docker: https://www.zabbix.com/documentation/current/en/manual/installation/containers
- nornir-netbox: https://github.com/wvandeun/nornir_netbox

## Próxima acción

Retomar esta decisión cuando María (R1) confirme si vamos con Oracle Cloud + EVE-NG o con la arquitectura AWS + Containerlab. Actualizar el ADR-001 con la decisión final y crear ADR-002 específicamente para la integración NetBox + Zabbix.
