# Manual de operación del laboratorio NetEnforcer

> **Versión:** 2.0 · 03-11-2026  
> **Responsable:** María Constanza Bravo Mellado (Rol 1: Infraestructura de red y laboratorio)  
> **Dirigido a:** Docente guía y comisión evaluadora  
> **Cliente:** AFP UNO  
> Documento sin claves, contraseñas ni direcciones IP públicas. Versión con formato:
> `Manual_Operacion_Laboratorio.docx` (misma carpeta).

## 1. Propósito de este manual

Este manual explica, en lenguaje simple, qué es el laboratorio de NetEnforcer, cómo está armado, cómo se enciende y se apaga, cómo comprobar que funciona y qué hacer si algo falla. Está pensado para quien no participó en su construcción.

Los comandos técnicos se reúnen en el Anexo A. Las claves, contraseñas y direcciones públicas no aparecen en este documento: se guardan solo en los servidores y se comparten por un canal seguro del equipo.

## 2. Qué es el laboratorio

NetEnforcer detecta cambios de configuración no autorizados en los equipos de red. Para eso compara, cada 5 minutos, la configuración real de cada equipo con la configuración aprobada, que se guarda en un repositorio versionado (Git) y se conoce como la «fuente de verdad» (SoT). Cuando encuentra una diferencia, la muestra en un panel web e indica qué cambió, cuándo y desde dónde.

Para probar la solución sin intervenir la red productiva de AFP UNO, el equipo construyó un laboratorio con dos partes, unidas por un túnel cifrado (VPN IPsec):

- Red simulada en la nube (Amazon Web Services): 20 equipos virtuales —routers, firewalls, switches y servidores— que reproducen la red de AFP UNO.
- Equipos Meraki reales en el sitio de AFP UNO: dos firewalls MX100 que se respaldan entre sí, dos switches MS120 y dos puntos de acceso Wi-Fi MR42.

### 2.1 Dos ambientes

|  | Producción (PRD) | Pruebas (QA) |
|---|---|---|
| Servidor | netenforcer-lab | netenforcer-sandbox |
| Para qué se usa | Demostración, video y operación oficial | Probar cada cambio antes de llevarlo a producción |
| Configuración aprobada | Rama main del repositorio | Rama qa/sot del repositorio |
| Conexión con Meraki | Túnel cifrado y consulta por API | Solo consulta por API |

> **Regla principal: todo cambio se prueba primero en QA y pasa a PRD solo con acuerdo del equipo.**

## 3. Cómo está armado

La red sigue un diseño jerárquico por capas. Cada capa tiene equipos duplicados: si uno falla, el otro toma su lugar sin cortar el servicio (alta disponibilidad).

| Capa | Equipos | Qué hace |
|---|---|---|
| Borde | 2 routers y 2 proveedores de Internet simulados | Conecta la red con Internet por dos salidas independientes. |
| Perímetro | 2 firewalls (uno activo y otro de respaldo) | Filtra el tráfico que entra y sale. |
| Núcleo | 2 routers | Reparte el tráfico interno y comparte la puerta de enlace de los usuarios. |
| Acceso | 3 switches y 3 equipos de usuario | Red de usuarios y servidores (LAN A, B y C). |
| Módulo AAA | 1 firewall, servidor RADIUS, servidor de registros y base de datos | Controla quién entra a los equipos y guarda el registro de cada cambio. |
| Sitio Meraki | 2 MX100, 2 MS120 y 2 MR42 | Equipos reales de AFP UNO, auditados por NetEnforcer. |

![Topología PRD](../../02_Arquitectura_Diseno/Diagramas_Red/Topologia_NetEnforcer_PRD_2026-11-12.jpg)

*Figura 1. Topología del ambiente de producción (PRD). Archivo: 02_Arquitectura_Diseno/Diagramas_Red/Topologia_NetEnforcer_PRD_2026-11-12.jpg*

El plan de direcciones IP de cada subred está en el diagrama Direccionamiento_IP_Capa3_NetEnforcer_PRD_2026-11-12.jpg, en la misma carpeta.

## 4. Reglas de operación

- Primero QA, después PRD.
- Avisar al equipo por WhatsApp antes de encender o modificar PRD, y otra vez al terminar.
- Cada persona entra con su propio usuario y verificación en dos pasos (MFA). Así cada acción queda registrada con su autor.
- Ningún cambio se aplica directo: todo pasa por una solicitud revisada en GitHub (Pull Request) con las pruebas automáticas en verde.
- Apagar el servidor al terminar para cuidar los créditos de AWS, que vencen el 02-12-2026.
- Cualquier cambio en la VPN de Meraki reinicia el túnel: coordinarlo antes con el equipo.

## 5. Encender y apagar

Se hace desde la consola web de AWS, sin instalar nada.

### 5.1 Encender

1. Avisar al equipo por WhatsApp.
2. Entrar a la consola de AWS con el usuario propio y el código de verificación en dos pasos.
3. Elegir la región Norte de Virginia (us-east-1).
4. Ir a EC2 → Instancias y seleccionar netenforcer-lab.
5. Elegir Estado de la instancia → Iniciar instancia.
6. Esperar unos 15 minutos. En ese tiempo el laboratorio se arma solo: levanta los 20 equipos, el enrutamiento, el túnel con Meraki y la primera revisión.

### 5.2 Apagar

1. En la misma pantalla, elegir Estado de la instancia → Detener instancia.
2. Avisar al equipo que el laboratorio quedó apagado.

> **Apagar no borra nada: la configuración queda guardada y al encender se vuelve a armar igual.**

## 6. Cómo saber si funciona

Abrir el panel web (NOC) en la dirección que comparte el equipo e iniciar sesión con usuario y verificación en dos pasos. En la portada se revisan estos indicadores:

| Indicador | Valor esperado | Qué significa |
|---|---|---|
| Equipos arriba | 27 de 27 | Todos los equipos (virtuales y Meraki) responden. |
| Desviaciones (drift) | 0 | Ningún equipo difiere de su configuración aprobada. |
| Enlaces arriba | 37 de 37 | Todas las conexiones entre equipos funcionan. |
| Vecinos OSPF | 10 de 10 | Los routers se ven entre sí y comparten rutas. |
| Túnel con Meraki | Conectado | La nube y el sitio de AFP UNO están unidos. |
| Última revisión | Hace menos de 5 minutos | NetEnforcer está revisando de forma continua. |

Valores comprobados en producción el 04-11-2026 a las 00:14 UTC.

## 7. Qué pasa cuando NetEnforcer detecta un cambio

1. El equipo afectado aparece en rojo en el panel.
2. Al abrirlo se ve la línea exacta que cambió, cuándo, desde qué dirección y con qué usuario.
3. Si el cambio no estaba autorizado, el operador elige Revertir (rollback) y el equipo vuelve a su configuración aprobada.
4. Si el cambio era legítimo, se incorpora a la configuración aprobada mediante una solicitud revisada, con su número de cambio.

En las pruebas de producción del 03-11-2026, NetEnforcer detectó 19 de 19 cambios no autorizados en unos 15 segundos en promedio, sin falsas alarmas (0 de 3), y restauró los 22 equipos afectados.

## 8. Problemas frecuentes

| Qué se ve | Qué significa | Qué hacer |
|---|---|---|
| El panel dice «CONECTANDO…» o faltan equipos justo después de encender | El laboratorio todavía se está armando | Esperar 15 minutos y recargar. Si sigue igual, avisar a Rol 1. |
| Un equipo aparece en rojo sin que nadie lo haya tocado | Posible cambio no autorizado | Revisar el detalle. Si no estaba autorizado, Revertir y avisar a Rol 4. |
| El túnel con Meraki aparece desconectado | Cambio en la VPN de Meraki o el MX de respaldo quedó activo | No hacer cambios y avisar a Rol 1. |
| No se puede iniciar sesión en el panel | Usuario o verificación en dos pasos | Avisar a Rol 3. |
| La instancia no enciende | Problema de la cuenta o de los créditos de AWS | Avisar a Rol 1 y Rol 4. |

## 9. Seguridad del laboratorio

- No hay acceso remoto abierto a Internet: se entra por AWS Systems Manager con usuario personal y verificación en dos pasos.
- El servidor tiene su propio firewall y los parches de seguridad al día.
- Las claves y contraseñas nunca se suben al repositorio.
- El acceso a los equipos de red pasa por RADIUS y cada cambio queda en el registro central, que se conserva 90 días.
- El Rol 4 audita la seguridad de forma periódica. La auditoría de producción del 03-11-2026 (20:41) terminó sin fallas.

## 10. Responsables

| Rol | Integrante | Responde por |
|---|---|---|
| Rol 1 | María Constanza Bravo | Laboratorio, red, túnel con Meraki y este manual. |
| Rol 2 | Cristian Tapia | Motor de NetEnforcer y configuración aprobada (SoT). |
| Rol 3 | Isidora Jaramillo | Panel web (NOC), inicio de sesión y manual de usuario. |
| Rol 4 | Giovanni Borzone | Seguridad, pruebas, auditorías y coordinación del proyecto. |

## Anexo A. Referencia técnica

Para personal técnico. Los comandos se ejecutan con la herramienta de línea de comandos de AWS y el perfil propio, o dentro del servidor mediante AWS Systems Manager.

| Tarea | Comando o archivo |
|---|---|
| Encender el laboratorio | `aws ec2 start-instances --instance-ids i-074bb42f940068d89 --region us-east-1` |
| Apagar el laboratorio | `aws ec2 stop-instances --instance-ids i-074bb42f940068d89 --region us-east-1` |
| Entrar al servidor | `aws ssm start-session --target i-074bb42f940068d89 --region us-east-1` |
| Ver si terminó el arranque | `systemctl status netenforcer-lab-boot` |
| Ver los equipos virtuales | `sudo containerlab inspect --all` |
| Ver el túnel con Meraki | `sudo swanctl --list-sas` |
| Ver las revisiones del motor | `tail -n 20 /var/log/netenforcer/pipeline.log` |
| Rearmar el laboratorio | `sudo bash /opt/netenforcer/lab-boot-redeploy-ec2.sh` |
| Reponer el enlace con RADIUS | `sudo bash /opt/netenforcer/harden-radius-ec2.sh` |

El detalle completo para operadores técnicos está en 01_Documentacion/Manuales/Manual_Operacion_Laboratorio_Tecnico.md.

## Anexo B. Glosario

| Término | Significado |
|---|---|
| AWS | Amazon Web Services, la nube donde corre la red simulada. |
| Desviación (drift) | Diferencia entre la configuración real de un equipo y la aprobada. |
| Fuente de verdad (SoT) | Repositorio con la configuración aprobada de cada equipo. |
| Meraki | Línea de equipos de red de Cisco que se administra desde la nube. |
| MFA | Verificación en dos pasos: contraseña más un código del teléfono. |
| NOC | Panel web de operación donde se ve el estado de la red. |
| OSPF | Protocolo con el que los routers comparten rutas entre sí. |
| Revertir (rollback) | Devolver un equipo a su configuración aprobada. |
| Túnel IPsec (VPN) | Conexión cifrada entre la nube y el sitio de AFP UNO. |
