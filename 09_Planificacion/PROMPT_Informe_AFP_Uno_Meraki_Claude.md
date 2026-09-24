# Prompt — Informe NetEnforcer × AFP Uno (para Claude con imágenes)

> **Uso:** copiar TODO el bloque entre `---BEGIN PROMPT---` y `---END PROMPT---`  
> en Claude (Claude.ai / Claude con generación de diagramas o imágenes).  
> Adjuntar, si puedes, las 3 topologías de AFP Uno (AWS, SD-WAN DCs, Casa Matriz).

---

## ---BEGIN PROMPT---

Eres un redactor técnico senior de proyectos de título en Ingeniería en Conectividad y Redes (Chile). Debes producir un **informe profesional ilustrado** (markdown o documento estructurado por secciones) sobre cómo adaptar el proyecto **NetEnforcer** al contexto real de la empresa **AFP Uno**, cuyo borde de red es **Cisco Meraki (SD-WAN)**.

### Contexto del proyecto NetEnforcer

NetEnforcer es un pipeline **NetDevOps / GitOps** de detección de *configuration drift*:

1. Source of Truth (SoT) versionada en Git  
2. Extracción del estado real de los equipos  
3. Comparación (Diff Engine, algoritmo LCS / diff estructurado)  
4. Alerta + dashboard  
5. Acción: rollback o incorporación del cambio a la SoT  

**Objetivo medible:** detectar cambios no autorizados en **menos de 5 minutos**.

**Estado actual del prototipo (laboratorio académico):**

- Lab en AWS EC2 (`netenforcer-lab`) con **Containerlab**: routers FRR (r1–r4), sw1, hosts, módulo AAA (fw1 iptables, RADIUS, syslog)  
- Extractor vía Docker/vtysh (no es Meraki aún)  
- Diff LCS, atribución por syslog, API FastAPI, dashboard React  
- SoT en GitHub (`04_Source_of_Truth/`)  
- Pipeline en EC2 cada 5 min  

**Cambio de alcance empresarial:**

- Antes (documentación antigua): Cisco IOS-XE / Fortinet  
- Ahora: empresa cliente/contexto = **AFP Uno**  
- AFP Uno opera borde predominantemente **Cisco Meraki** (MX SD-WAN, MS switches, AP), no Fortinet como destino  

### Arquitectura real AFP Uno (resumir e ilustrar; NO inventar IPs nuevas)

Usa y **anonimiza** datos sensibles (IPs públicas → `x.x.x.x` o rangos de ejemplo). Conceptos a reflejar en diagramas:

**A) AWS multi-región (Virginia + West)**

- Cuentas: Networking (TGW, VPC Egress / Inspección con Network Firewall / Ingreso), QA, Dev (EKS), Prod (+ VPC Nastel)  
- Peering TGW entre regiones  
- On-prem conecta por **VPN Site-to-Site + BGP** a ambos Transit Gateways  
- On-prem: SD-WAN Meraki (DC Quilicura hub principal, DC Teatinos hub secundario, Casa Matriz)  

**B) SD-WAN Meraki — Data Centers**

- Nube **SDWAN UNO AFP**  
- **DC Quilicura:** MX95 en **HA**, switch perimetral, WAN Internet + WAN SONDA, LAN con **eBGP** hacia Borde SONDA (ASN Meraki `65010` ↔ ASN SONDA `65020`)  
- **DC Teatinos:** MX (hub secundario), configuración aún parcial (TBD en algunos WAN), mismo patrón eBGP hacia Borde SONDA  
- Detrás del MX en DCs aparece **Firewall SONDA** (no Meraki) → servicios  

**C) Casa Matriz + sucursales**

- Sucursales: patrón **~16× MX68W** hacia Internet SD-WAN  
- Casa Matriz en 3 capas:  
  - Perímetro: MX95 (WAN Movistar + segundo ISP TBD)  
  - Core/distribución: MS130-24  
  - Acceso: MS210-24P + AP, otro MS130-24, y un **Catalyst 9200L-48P** (legado no Meraki)  

### Tesis del informe (debes defenderla con claridad)

**No** clonar toda la landing zone AWS ni Borde SONDA dentro del lab del título.  
**Sí** apegar el laboratorio a AFP Uno modelando la **capa Meraki** (lo que NetEnforcer auditará), con escala reducida, y documentar AWS/SONDA como contexto.

Principio:

| AFP Uno (real) | Capstone (fiel y defendible) |
|----------------|------------------------------|
| MX95 HA DCs, MX68W sucursales | Org Meraki lab o mocks JSON equivalentes |
| Política en Dashboard | SoT Git = JSON/YAML de esos objetos |
| 16 sucursales + 2 DC + Casa Matriz | 1 hub + 2–3 sitios lógicos |
| TGW / NFW / EKS / SONDA | Solo diagramas + ADR |
| Catalyst 9200 | Fuera de alcance |
| Lab FRR actual | Motor GitOps / demo académica en paralelo |

### Recomendación de laboratorio híbrido (núcleo del informe)

Dos capas:

1. **Capa A — Meraki (target AFP Uno):** Dashboard API → extract → SoT JSON → diff → API/dashboard  
2. **Capa B — FRR/Containerlab (ya existe):** sigue demostrando pipeline, cron, atribución, UI  

Relato defendible: *“El pipeline GitOps se validó en lab containerizado; el conector de producción para AFP Uno es Meraki Dashboard API.”*

### Contenido obligatorio del informe

Estructura el documento así (títulos claros):

1. **Portada / resumen ejecutivo** (½ página)  
2. **Contexto AFP Uno y cambio de alcance** (de Fortinet/IOS clásico a Meraki)  
3. **Arquitectura del cliente** (AWS híbrido + SD-WAN Meraki) — con diagramas  
4. **Qué audita NetEnforcer y qué no** (tabla de alcance)  
5. **Estrategia de fidelidad del laboratorio** (principio + tabla real vs lab)  
6. **Diseño del lab “AFP Uno–like” a escala** (roles: hub primario, hub secundario, casa matriz, branch-01/02)  
7. **SoT Meraki propuesta** (árbol de carpetas + objetos API: VLAN, BGP, firewall L3, AutoVPN/SD-WAN, HA, MS fase 2)  
8. **Extractor Dashboard API** (flujo; sin SSH; key read-only en `.env`)  
9. **Diff y dashboard** (reutilizar motor; hosts = networks Meraki)  
10. **Atribución:** FRR=syslog/RADIUS; Meraki=change log Dashboard  
11. **Promote SoT / cambios planificados** (GitOps: cambio aprobado → nueva SoT)  
12. **Plan por fases** (ADR + mocks → API real → UI → cierre informe)  
13. **Qué pedir a AFP Uno** (org lab, key read-only, export sanitizado, ¿templates?)  
14. **Riesgos y mitigaciones** (sin API, IPs sensibles, “solo Meraki” vs Catalyst)  
15. **Conclusiones y próxima decisión del equipo**  

### Requisitos de imágenes / diagramas

Genera **al menos 6 diagramas** (imagen o diagrama embebido de alta calidad), con estilo limpio profesional (sin clutter, tipografía legible, leyendas):

1. **Mapa híbrido AFP Uno** — AWS (2 regiones + TGW) ↔ VPN S2S BGP ↔ SD-WAN Meraki on-prem  
2. **Detalle SD-WAN DCs** — Quilicura HA MX95 vs Teatinos; eBGP a Borde SONDA; Firewall SONDA detrás (anonimizado)  
3. **Casa Matriz 3 capas** — MX95 → MS130 → acceso (MS + AP + nota Catalyst legado) + nube sucursales MX68W  
4. **Lab NetEnforcer propuesto** — caja “Documentación cliente” vs caja “Lab ejecutable” (Meraki API + FRR EC2)  
5. **Pipeline GitOps Meraki** — SoT Git → sync → extract API → diff → atribución/dashboard → promote/rollback  
6. **Topología lab a escala** — `net-dc-hub-primary`, `net-dc-hub-secondary`, `net-casa-matriz`, `net-branch-01/02` mapeados a roles AFP Uno  

Opcional 7: **Antes vs después** del alcance (Fortinet/IOS docs antiguos → Meraki AFP Uno).

En cada figura: título, numeración (Figura 1…), 1–2 líneas de pie de figura.

### Estilo de redacción

- Español formal académico, claro, directo  
- Tablas Markdown donde ayuden  
- No inventar acuerdos con AFP Uno que no estén en el prompt  
- Señalar explícitamente: IPs públicas de diagramas reales **no** deben versionarse en GitHub  
- Incluir una caja “Decisión recomendada” al final del resumen ejecutivo  

### Entregable

1. Informe completo en Markdown  
2. Lista de figuras al inicio o final  
3. Texto listo para pegar en informe de título / presentación al equipo  
4. Si puedes generar imágenes: genéralas; si no, entrega **diagramas Mermaid** equivalentes + descripción detallada para que un diseñador las dibuje  

### Mensaje corto para el equipo (incluir al final)

> NetEnforcer para AFP Uno audita configuración Meraki (MX/MS) versionada en Git vía Dashboard API. El lab FRR sigue como banco de pruebas del motor. AWS y SONDA se documentan como arquitectura del cliente, no como lab del software. Escala: 1 hub + N sucursales lógicas, no 16 equipos físicos.

## ---END PROMPT---

---

## Tips al usarlo en Claude

1. Pega el bloque BEGIN–END completo.  
2. Adjunta las 3 imágenes de topología AFP Uno (AWS, DCs, Casa Matriz).  
3. Añade al final, si quieres:  
   `Genera también una versión corta (2 páginas) para presentación al equipo.`  
4. Si Claude no genera imágenes: pide  
   `Prioriza Mermaid + descripción frame-by-frame de cada figura para Midjourney/DALL·E.`  
5. Revisa que **no** copie IPs públicas reales al informe final versionable.
