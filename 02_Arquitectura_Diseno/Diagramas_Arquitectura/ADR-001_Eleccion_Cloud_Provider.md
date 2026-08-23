# ADR-001: Elección de proveedor cloud y estrategia del laboratorio

**Estado:** Aceptada
**Fecha:** 22 de agosto de 2026
**Decisores:** Equipo NetEnforcer (R1 Constanza Bravo, R2 Cristian Tapia, R3 Isidora Jaramillo, R4 Giovanni Borzone)

---

## Contexto

El proyecto NetEnforcer requiere una infraestructura de red empresarial multi-vendor accesible desde un servidor Python que ejecuta Nornir. Al no contar con equipamiento físico on-premise, la topología debe ser virtualizada y accesible remotamente por los cuatro integrantes del equipo.

Se evaluaron inicialmente dos alternativas:

1. **Oracle Cloud Always Free (ARM Ampere)** con Containerlab + vrnetlab para soportar Cisco IOL y FortiGate en emulación x86 sobre ARM.
2. **AWS EC2 (cuenta empresarial del equipo)** con Containerlab 100% containerizado.

## Decisión

Se opta por **AWS EC2 con laboratorio 100% containerizado**.

### Justificación

**Ventajas técnicas de AWS + containers:**

- El equipo dispone de una cuenta AWS empresarial con facturación activa, lo que elimina las restricciones del Free Tier (crédito único de USD $200) y las limitaciones de shape del Always Free de Oracle.
- Todos los NOS containerizados (Arista cEOS, VyOS, FRRouting, Nokia SR Linux, Cisco XRd) corren nativamente en Docker sin requerir virtualización anidada (KVM). Esto simplifica enormemente el setup y elimina la principal fuente de fallos operativos.
- La arquitectura container-only es más rápida (booteo en segundos vs. minutos), más liviana (~200 MB por container vs. ~1 GB por VM qcow2) y más portable.
- Refuerza el mensaje central del proyecto: NetDevOps y Infrastructure as Code. Toda la topología queda como YAML declarativo versionable en Git.

**Compromiso aceptado:**

- Se renuncia a Cisco IOL y FortiGate en el laboratorio, ya que ambos requieren KVM nested virtualization no disponible en instancias EC2 estándar (solo en `.metal`, prohibitivamente caras).
- El firewall se implementará con **VyOS** o **pfSense containerizado**, ambos con CLI real y compatibles con Netmiko/NAPALM.
- La cobertura multi-vendor se mantiene con: Arista EOS, Nokia SR Linux, Cisco XRd (IOS-XR containerizado), VyOS y FRR — cinco stacks reales distintos, más que suficiente para demostrar la propuesta.

**Experiencia del equipo:**

- Cristian y otros integrantes tienen experiencia laboral previa con AWS, lo que reduce la curva de aprendizaje operativo respecto a Oracle Cloud.
- La documentación oficial y la comunidad AWS son considerablemente más extensas.

## Consecuencias

### Positivas
- Setup más rápido y confiable (Sprint 2 se ejecuta con menos riesgo).
- Snapshots EBS automáticos para backup del lab.
- Security Groups profesionales alineados con estándares de la industria (fortalece la sección de ciberseguridad del proyecto).
- Elastic IPs, IAM, CloudWatch disponibles sin costo adicional relevante.
- Argumento de valor profesional: "arquitectura cloud-native sobre AWS" es directamente empleable en un currículum DevOps.

### Negativas / a mitigar
- El proyecto ya no es de costo cero. Presupuesto estimado: **USD $50-80 por mes** durante 16 semanas (con auto-shutdown nocturno de instancias, ~USD $50; sin apagado, ~USD $80).
- La cuenta AWS empresarial debe tener límites de gasto configurados (**AWS Budgets con alerta a los USD $50 y a los USD $100 mensuales**) para evitar sorpresas.
- Se pierde soporte nativo para configuraciones reales de FortiOS y Cisco IOS-XE (imágenes qcow2); estos se reemplazan por equivalentes containerizados con CLI compatible.

## Arquitectura resultante

```
┌───────────────────────────────────────────────┐          ┌───────────────────────────────────────────┐
│  AWS EC2 · t3.large (2 vCPU / 8 GB)           │          │  AWS EC2 · t3.small (2 vCPU / 2 GB)        │
│  Ubuntu 22.04 + Docker + Containerlab         │◄─VPC────►│  Ubuntu 22.04 + Python 3.12                │
│                                                │  interna │  Nornir + Netmiko + NAPALM                 │
│  ─ Arista cEOS ×2 (switches L3 core/dist)     │          │  FastAPI dashboard                         │
│  ─ Nokia SR Linux ×1 (switch spine)           │          │  Slack SDK + GitHub Actions runner         │
│  ─ VyOS ×2 (routers WAN/LAN)                  │          │  Cron cada 5 minutos                       │
│  ─ FRR ×1 (router OSPF adicional)             │          │                                            │
│  ─ VyOS o pfSense (firewall perimetral)       │          │                                            │
│  ─ Alpine host (simulador internet externo)   │          │                                            │
│                                                │          │                                            │
│  Subred management: 172.20.20.0/24            │          │                                            │
└───────────────┬───────────────────────────────┘          └────────────────────┬───────────────────────┘
                │                                                                │
                └────────────────── Tailscale mesh (opcional) ───────────────────┘
                       (para acceso de los 4 integrantes desde sus PCs)
```

**Región AWS sugerida:** `us-east-1` (Virginia) por menor latencia relativa desde Chile y mayor disponibilidad de instancias, o `sa-east-1` (São Paulo) para minimizar latencia si el equipo lo prefiere.

**Conectividad interna:** las dos EC2 se ubican en la misma **VPC** y **subnet**, comunicándose por red interna de AWS (gratis, sin límite de tráfico). Tailscale se usa únicamente para que los cuatro integrantes puedan acceder desde sus PCs personales, no como puente entre las VMs.

## Alternativas descartadas

- **Oracle Cloud Always Free ARM Ampere:** rechazada tras la decisión del equipo por familiaridad con AWS y disponibilidad de cuenta pagada.
- **Instancias AWS `.metal`:** rechazadas por costo prohibitivo (~USD $500+/mes).
- **Laboratorio local en un PC del equipo:** rechazado por requerir que ese PC esté siempre encendido y accesible remotamente.

## Enlaces

- Containerlab docs: https://containerlab.dev/
- AWS EC2 pricing: https://aws.amazon.com/ec2/pricing/on-demand/
- AWS Budgets: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/budgets-managing-costs.html
- Arista cEOS-Lab: https://www.arista.com/en/support/software-download
- Nokia SR Linux: https://learn.srlinux.dev/get-started/lab/

## Historial de revisiones

| Versión | Fecha | Cambio | Autor |
|---|---|---|---|
| 1.0 | 2026-08-22 | Versión inicial. Reemplaza propuesta original con Oracle Cloud. | Equipo NetEnforcer |
