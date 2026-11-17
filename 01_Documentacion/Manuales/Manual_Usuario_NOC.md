# Manual de usuario del NOC de NetEnforcer

> **Versión:** 1.0 · 16-11-2026  
> **Responsable:** Isidora María Jaramillo Soffia (Rol 3: Product Owner, panel de monitoreo y acceso seguro)  
> **Dirigido a:** Operadores del NOC de AFP UNO, docente guía y comisión evaluadora  
> **Cliente:** AFP UNO  
> Documento sin claves, contraseñas ni direcciones IP públicas. Versión con formato: `Manual_Usuario_NOC.docx` (misma carpeta).  
> Las capturas se tomaron en un ambiente de prueba con una copia de los datos del laboratorio; los usuarios que aparecen son de ejemplo.

## 1. Propósito de este manual

Este manual explica cómo usar el NOC de NetEnforcer: cómo ingresar, cómo leer lo que muestra la pantalla y qué hacer cuando un equipo de la red cambia sin autorización. Está escrito para quien usará el sistema sin haber participado en su construcción.

**Qué cubre:** el uso diario del NOC (panel web de monitoreo), los permisos de cada perfil, los avisos automáticos y las ventanas de mantenimiento.

**Qué no cubre:** la instalación, el encendido y el apagado del laboratorio. Eso se explica en el *Manual de operación del laboratorio* (`Manual_Operacion_Laboratorio.md`, misma carpeta).

## 2. Qué es NetEnforcer

NetEnforcer vigila la configuración de los equipos de red de AFP UNO: routers, firewalls, switches y puntos de acceso Wi-Fi. Para eso usa cuatro ideas:

| Concepto | Qué significa |
|---|---|
| **Fuente de verdad (SoT)** | La copia oficial y aprobada de la configuración de cada equipo. Se guarda en Git, con historial, como las versiones de un documento. |
| **Drift (desviación)** | Cuando la configuración real de un equipo ya no coincide con su fuente de verdad. |
| **Rollback** | Devolver un equipo a su configuración aprobada. |
| **NOC** | El panel web donde el equipo de redes ve el estado de toda la red y actúa. |

Cada 5 minutos el sistema lee la configuración real de los 26 equipos supervisados (20 del laboratorio en la nube y 6 equipos Meraki del sitio de AFP UNO), la compara línea por línea con la fuente de verdad y muestra en el NOC cualquier diferencia: qué línea cambió, quién la cambió, desde dónde y a qué hora.

La Figura 1 muestra el ciclo completo: cómo el sistema detecta y avisa, cómo decide el operador y cómo aprueba el administrador un cambio autorizado. Las tareas de la sección 8 siguen este mismo orden.

![Figura 1. Ciclo de detección y gestión de un drift (BPMN).](img_manual_noc/figura_01_ciclo_drift.png)
*Figura 1. Ciclo de detección y gestión de un drift (BPMN).*

## 3. Perfiles y permisos

Cada persona entra con su propio usuario, y su perfil define qué puede hacer. El NOC oculta los botones que el perfil no permite, y además el sistema vuelve a revisar el permiso cada vez que alguien intenta una acción.

| Puede… | Lector | Auditor | Operador | Administrador |
|---|:---:|:---:|:---:|:---:|
| Ver el estado de la red, la topología y los eventos | ✔ | ✔ | ✔ | ✔ |
| Marcar alertas como revisadas | | ✔ | ✔ | ✔ |
| Descargar evidencia (.txt) | | ✔ | ✔ | ✔ |
| Hacer rollback, pedir la actualización de la SoT y usar el botón **Actualizar** | | | ✔ | ✔ |
| Actualizar la SoT y aprobar o rechazar solicitudes | | | | ✔ |
| Administrar usuarios | | | | ✔ |

En resumen:

- **Lector:** solo mira.
- **Auditor:** mira, revisa y descarga evidencia.
- **Operador:** además corrige cambios no autorizados con rollback. No puede aprobar un cambio por sí mismo: lo solicita a un administrador.
- **Administrador:** acceso total, incluida la aprobación de cambios y la gestión de usuarios.

Tu perfil aparece en el menú de cuenta (sección 5.4).

## 4. Antes de empezar

Necesitas:

1. **Un navegador actualizado:** Chrome, Edge o Firefox, en computador.
2. **La dirección del NOC:** `https://netenforcer.duckdns.org`. El candado del navegador indica que la conexión está cifrada con un certificado válido.
3. **Tu usuario y una clave temporal**, que te entrega un administrador por un canal seguro.
4. **Una app de códigos de verificación en el celular**, como Google Authenticator o Microsoft Authenticator. Genera el código de 6 dígitos del ingreso en dos pasos (MFA).

> Si el laboratorio está apagado, el NOC no carga datos. El encendido está a cargo del Rol 1 (sección 12).

## 5. Ingresar y salir

### 5.1 Primer ingreso

1. Abre la dirección del NOC. Aparece la pantalla **NetEnforcer · Acceso**.
2. Escribe tu **Usuario** y la **clave temporal**, y presiona **Ingresar**.
3. Si tu perfil usa verificación en dos pasos, aparece un **código QR**. Escanéalo con Google Authenticator o Microsoft Authenticator y escribe el **Código de verificación** de 6 dígitos que muestra la app. El QR es solo tuyo: no lo compartas.
4. El sistema pide cambiar la clave temporal: escribe la **Clave nueva** (mínimo 10 caracteres) y **Repite la clave nueva**. Presiona **Guardar y entrar**.

![Captura 1. Pantalla de inicio de sesión del NOC.](img_manual_noc/captura_01_login.png)
*Captura 1. Pantalla de inicio de sesión del NOC.*

### 5.2 Ingreso habitual

1. Escribe tu **Usuario** y tu **clave** y presiona **Ingresar**. Si aparece el aviso **Bloq Mayús está activado**, desactívalo antes de escribir la clave.
2. Escribe el **Código de verificación** de 6 dígitos que muestra tu app.
3. Entras a la pantalla de **Inicio**.

**Recordar este dispositivo.** Los perfiles Lector y Auditor pueden marcar *Recordar este dispositivo por 8 horas* para no escribir el código en cada ingreso. Úsalo solo en tu equipo personal. Los perfiles que pueden cambiar la red (Operador y Administrador) escriben su código siempre.

**Usar otro usuario.** Si el navegador recuerda a otra persona, presiona **Usar otro usuario**.

![Captura 2. Paso del código de verificación (ingreso en dos pasos).](img_manual_noc/captura_02_codigo_verificacion.png)
*Captura 2. Paso del código de verificación (ingreso en dos pasos).*

### 5.3 Duración de la sesión

La sesión se cierra sola después de **8 horas sin actividad**. Al volver, el NOC te lleva a la pantalla de acceso y después te devuelve a la vista donde estabas.

### 5.4 Menú de cuenta y cierre de sesión

El botón con la silueta de persona, arriba a la derecha, abre el menú de cuenta. Muestra tu usuario, tu perfil y tu rol, y permite:

- activar o desactivar el **Modo oscuro**;
- **Cerrar sesión**. Ciérrala siempre al terminar, en especial en un equipo compartido.

![Captura 3. Menú de cuenta abierto.](img_manual_noc/captura_03_menu_cuenta.png)
*Captura 3. Menú de cuenta abierto.*

## 6. Recorrido por la pantalla

### 6.1 Barra superior

Siempre visible. De izquierda a derecha:

| Elemento | Qué muestra |
|---|---|
| **Logo NetEnforcer** | Vuelve al Inicio. |
| **Total equipos** | Cantidad de equipos supervisados. |
| **Sync** | Equipos conformes con su SoT, más los que están en línea y no tienen SoT (AP, hosts y servicios). |
| **Drift** | Equipos con un cambio respecto de lo aprobado. |
| **Caídos / sin datos** | Aparece solo si hay equipos apagados o sin lectura. |
| **Indicador de conexión** | **EN VIVO** (verde): el NOC recibe datos.<br>**LAB ARRANCANDO** (amarillo): el laboratorio se está encendiendo.<br>**SIN SEÑAL** o **SIN CONEXIÓN** (rojo): el NOC no recibe datos. |
| **Cuenta** | Menú de la sección 5.4. |

### 6.2 Menú lateral

| Vista | Para qué sirve |
|---|---|
| **Inicio** | Resumen del estado de la red. |
| **Inventario** | Lista de todos los equipos, con su estado. |
| **Topología** | Mapa de la red con el estado de cada equipo y enlace. |
| **Eventos de auditoría** | Alertas, solicitudes, acciones y el historial. El número rojo indica cuántas alertas esperan revisión. |
| **Conectividad** | Estado de los enlaces entre equipos. |
| **VPN Site-to-Site** | Estado del túnel cifrado entre el laboratorio y el sitio Meraki. |
| **Configuración** | Usuarios y permisos. Solo la ve el administrador. |

### 6.3 Inicio

- **Alerta drift detectado:** el último equipo con drift, con acceso directo a la topología.
- **Equipos por sitio:** cuántos equipos hay en el laboratorio en AWS y cuántos en el sitio Meraki de AFP UNO.
- **Equipos con drift por tipo:** un gráfico por tipo (switch, router, firewall, AP, hosts y servicios). Al hacer clic en un gráfico se abren sus eventos en Eventos de auditoría.

![Captura 4. Pantalla de Inicio.](img_manual_noc/captura_04_inicio.png)
*Captura 4. Pantalla de Inicio.*

### 6.4 Inventario

Tabla con todos los equipos: nombre, tipo, sitio y estado. Al hacer clic en un equipo se abre su ficha (sección 6.6).

![Captura 5. Inventario de equipos.](img_manual_noc/captura_05_inventario.png)
*Captura 5. Inventario de equipos.*

### 6.5 Topología

Mapa de la red del laboratorio y del sitio Meraki. El color de cada equipo indica su estado (sección 7) y la línea entre el Router ISP y el MX sigue el estado de la conexión a Internet.

- **Acercar**, **Alejar** y **Ajustar a la vista** controlan el zoom.
- **Restablecer** devuelve los equipos a su posición original.
- Al hacer clic en un equipo se abre su resumen.
- El botón **Actualizar** pide al sistema una revisión inmediata, sin esperar los 5 minutos (sección 8.8).

![Captura 6. Topología con un equipo en drift (r2).](img_manual_noc/captura_06_topologia.png)
*Captura 6. Topología con un equipo en drift (r2).*

### 6.6 Ficha del equipo

Tiene cuatro pestañas:

| Pestaña | Qué muestra |
|---|---|
| **Comparación** | La configuración aprobada frente a la real, línea por línea: en rojo lo que se quitó y en verde lo que se agregó. Al costado, el **evento registrado**: hora en que se detectó, usuario, cómo se identificó al usuario (**Detectado por**) y riesgo. |
| **Source of Truth** | La configuración aprobada vigente y su versión en Git. |
| **Detalle del equipo** | Datos del equipo: tipo, sitio y estado de su lectura. |
| **Bitácora** | Las acciones hechas sobre este equipo (rollback, actualizaciones de SoT y solicitudes), con quién y cuándo. |

Desde esta ficha se hacen las acciones de la sección 8: **Rollback**, **Solicitar actualización de SoT** o **Actualizar SoT** y **Descargar evidencia**.

![Captura 7. Ficha del equipo, pestaña Comparación.](img_manual_noc/captura_07_ficha_equipo.png)
*Captura 7. Ficha del equipo, pestaña Comparación.*

### 6.7 Conectividad y VPN Site-to-Site

- **Conectividad** muestra si cada enlace entre equipos está arriba o abajo.
- **VPN Site-to-Site** muestra el estado del túnel entre el laboratorio en la nube y el sitio Meraki.

Estas vistas sirven para distinguir un cambio de configuración de una falla de conexión.

## 7. Cómo leer los estados

### 7.1 Estado de un equipo

| Estado | Color | Significado |
|---|---|---|
| **Conforme (Sync)** | Verde | La configuración real coincide con la SoT. |
| **Drift** | Rojo | Hay una diferencia con la SoT. Requiere revisión. |
| **Online** | Verde | Equipo en línea que no tiene SoT (AP, hosts y servicios). |
| **Offline** | Gris | El equipo no responde. |
| **Sin datos** | Gris | El motor no pudo leer el equipo en la última revisión. |
| **Sin SoT** | Gris | El equipo no tiene configuración aprobada registrada. |

### 7.2 Gravedad de un cambio

El motor clasifica cada línea cambiada según la parte de la configuración que toca. El NOC muestra el riesgo con colores: rojo (crítico), naranjo (alto) y amarillo (medio).

| Gravedad | Ejemplos |
|---|---|
| **Alta** | Enrutamiento (BGP, OSPF, rutas estáticas, filtros de prefijos), interfaces y direcciones IP, reglas de firewall, VPN, y puertos o VLAN de los equipos Meraki. |
| **Media** | Nombre del equipo, MTU, y nombres de VLAN, DHCP o DNS en Meraki. |
| **Baja** | El resto, como descripciones o mensajes. |

### 7.3 Etiquetas especiales

| Etiqueta | Significado |
|---|---|
| **No identificado** | El cambio se detectó, pero no hay registro de quién lo hizo (por ejemplo, alguien entró sin su usuario personal). El drift se muestra igual. |
| **Mantenimiento** (nota gris) | El cambio ocurrió dentro de una ventana de mantenimiento programada. **No significa que esté aprobado**: hay que decidir igual (sección 9.2). |
| **LAB ARRANCANDO** | El laboratorio se está encendiendo y la lectura de los equipos todavía no es confiable. El botón **Actualizar** queda desactivado hasta que termine. |

## 8. Tareas paso a paso

Cada tarea indica para qué sirve y qué perfiles pueden hacerla.

### 8.1 Revisar el estado de la red

*Perfiles: todos.*

1. Ingresa al NOC y mira la barra superior. Si **Drift** está en 0 y el indicador dice **EN VIVO**, la red coincide con lo aprobado.
2. Si **Drift** es mayor que 0, abre **Eventos de auditoría → Alertas Drift** o haz clic en el equipo rojo de la **Topología**.

### 8.2 Investigar un drift

*Perfiles: todos.*

1. Abre la ficha del equipo con drift (pestaña **Comparación**).
2. Revisa las líneas en rojo (quitadas) y en verde (agregadas).
3. En **Evento registrado**, revisa:
   - la **hora** en que se detectó el cambio;
   - el **usuario** que lo hizo y cómo se identificó (**Detectado por**, por ejemplo *Syslog + RADIUS*);
   - el **riesgo**.

   En **Eventos de auditoría → Alertas Drift** aparece además la **IP de origen** de cada línea.
4. Decide junto con tu equipo si el cambio estaba autorizado, por ejemplo si tiene ticket:
   - **No autorizado:** corrígelo con **Rollback** (8.3).
   - **Autorizado:** pide incorporarlo a la SoT (8.4) o, si eres administrador, actualízala (8.5).

![Captura 8. Líneas del drift y evento registrado.](img_manual_noc/captura_08_cambio_y_evento.png)
*Captura 8. Líneas del drift y evento registrado.*

### 8.3 Hacer rollback

*Perfiles: Operador y Administrador. Solo aparece en equipos con drift.*

Devuelve el equipo a su configuración aprobada.

1. En la ficha del equipo, presiona **Rollback**.
2. Revisa la ventana: muestra las líneas que se quitarán y las que se restaurarán.
3. Escribe una **nota** de al menos 10 caracteres con el motivo, por ejemplo *CHG-051 · cambio no autorizado en la descripción de eth1*. Queda en el registro histórico.
4. Para confirmar, **escribe el nombre del equipo** tal como aparece.
5. Presiona **Ejecutar rollback**. Al terminar aparece **Rollback aplicado**, con la versión de la SoT a la que volvió el equipo y la verificación del motor.

> Si el drift cambia mientras confirmas, el sistema rechaza la acción y muestra **No se aplicó**. Revisa el nuevo drift y vuelve a empezar.

![Captura 9. Ventana de Rollback.](img_manual_noc/captura_09_rollback.png)
*Captura 9. Ventana de Rollback.*

### 8.4 Solicitar la actualización de la SoT

*Perfil: Operador.*

Úsala cuando el cambio estaba autorizado y debe pasar a ser la nueva configuración aprobada. El operador no cambia la SoT: le pide a un administrador que lo haga.

1. En la ficha del equipo, presiona **Solicitar actualización de SoT**.
2. Revisa el drift que se solicita incorporar y escribe la nota con el número de ticket.
3. Presiona **Enviar solicitud**. Aparece **Solicitud … enviada**.
4. Un administrador la revisará (8.5). Si el drift cambia antes, la solicitud **vence** y hay que crear otra.

![Captura 10. Solicitud de actualización de SoT enviada.](img_manual_noc/captura_08b_solicitud_enviada.png)
*Captura 10. Solicitud de actualización de SoT enviada.*

### 8.5 Revisar una solicitud y actualizar la SoT

*Perfil: Administrador.*

1. Abre **Eventos de auditoría → Solicitudes**.
2. Abre la solicitud pendiente. Muestra quién la pidió, desde dónde, cuándo, su nota y el drift.
3. Decide:
   - **Aceptar:** abre **Actualizar SoT**. Si tu cuenta lo exige, escribe tu **código MFA** (segundo factor). Confirma. La configuración real pasa a ser la aprobada y el equipo vuelve a **Conforme**.
   - **Rechazar:** el sistema pide una segunda confirmación. El drift se considera no legítimo y la alerta vuelve al operador para que haga **Rollback**.

El administrador también puede usar **Actualizar SoT** directamente desde la ficha de un equipo con drift, sin solicitud previa. El segundo factor se pide de la misma forma.

![Captura 11. Solicitudes pendientes; el botón Revisar abre la revisión (IP de origen difuminada).](img_manual_noc/captura_10_solicitudes.png)
*Captura 11. Solicitudes pendientes; el botón Revisar abre la revisión (IP de origen difuminada).*

### 8.6 Descargar evidencia

*Perfiles: Auditor, Operador y Administrador.*

1. En **Eventos de auditoría**, presiona el ícono de descarga de la fila.
2. Se descarga un archivo `.txt` con el detalle del evento.
3. La descarga queda registrada: la fila muestra **Descargada por** con el usuario y la hora.

### 8.7 Consultar Eventos de auditoría

*Perfiles: todos (la pestaña Solicitudes solo la ve el administrador).*

| Pestaña | Contenido |
|---|---|
| **Alertas Drift** | Cada línea en drift vigente, con usuario, origen y hora. ID con formato `DR-MMDD-NNN`. |
| **Solicitudes** | Solicitudes de actualización de SoT pendientes. |
| **Cambios ejecutados** | Rollback y actualizaciones de SoT, con quién las hizo. ID `AC-MMDD-NNN`. |
| **Enlaces** | Caídas y recuperaciones de enlaces. ID `EN-MMDD-NNN`. |
| **Historial** | Todo lo de los últimos 30 días. Las solicitudes aparecen solo cuando ya se decidieron (Autorizado o Rechazado). |

Usa el **buscador** y los **filtros** para encontrar un equipo, un usuario o un ID. **Quitar la búsqueda y todos los filtros** vuelve a la lista completa. El ícono junto a cada ID lo copia.

![Captura 12. Eventos de auditoría, pestaña Alertas Drift (correo difuminado).](img_manual_noc/captura_11_alertas_drift.png)
*Captura 12. Eventos de auditoría, pestaña Alertas Drift (correo difuminado).*

### 8.8 Pedir una revisión inmediata (botón Actualizar)

*Perfiles: Operador y Administrador. Para Lector y Auditor, el botón solo vuelve a cargar los datos.*

1. En **Topología**, presiona **Actualizar**. El botón cambia a **Corriendo…**.
2. El sistema lee los equipos y compara de inmediato, sin esperar el ciclo de 5 minutos.

El botón queda desactivado mientras el laboratorio está arrancando.

### 8.9 Administrar usuarios

*Perfil: Administrador.*

En **Configuración → Administrar usuarios**:

- **Nuevo usuario:** usuario, nombre, perfil y clave temporal. Presiona **Crear usuario**. Entrega la clave temporal por un canal seguro; la persona la cambiará en su primer ingreso.
- **Restablecer acceso:**
  - **Restablecer clave** genera una clave temporal nueva.
  - **Restablecer MFA** obliga a registrar el código otra vez.

  Ambas cierran las sesiones abiertas de esa persona.
- **Desactivar MFA al ingresar:** solo en casos justificados.
- **Eliminar usuario:** pide confirmación.

En **Roles y permisos** se consulta la tabla de la sección 3.

![Captura 13. Administrar usuarios.](img_manual_noc/captura_12_usuarios.png)
*Captura 13. Administrar usuarios.*

## 9. Avisos automáticos y ventanas de mantenimiento

### 9.1 Avisos por Telegram

Cuando aparece un drift, el sistema envía un aviso al grupo de Telegram del equipo de redes, en menos de un minuto. El aviso dice:

- el ambiente, el equipo y el riesgo;
- las líneas que cambiaron (las direcciones IP aparecen ocultas);
- el usuario que hizo el cambio, la hora de Chile y el ID del evento;
- el enlace al NOC (pestaña **Historial**).

**Qué hacer al recibirlo:** entra al NOC y sigue la sección 8.2.

![Captura 14. Aviso de Telegram de un drift en un equipo Meraki (correo difuminado).](img_manual_noc/captura_13_aviso_telegram.png)
*Captura 14. Aviso de Telegram de un drift en un equipo Meraki (correo difuminado).*

### 9.2 Ventanas de mantenimiento

Una ventana de mantenimiento avisa al sistema que habrá cambios programados en ciertos equipos durante un horario. Se declara en el archivo `mantenimientos.yaml` de la fuente de verdad, por PR, con estos datos:

| Campo | Regla |
|---|---|
| **ticket** | Obligatorio, por ejemplo `CHG-1234`. |
| **equipos** | Equipos del inventario. `meraki` cubre todos los equipos del sitio Meraki. |
| **desde / hasta** | Fecha y hora de Chile. Máximo 8 horas. |
| **responsable** y **motivo** | Quién hace el cambio y para qué. |

Durante la ventana:

1. Los drift de esos equipos **no generan aviso** y aparecen en el NOC con la nota gris **Mantenimiento** y el ticket.
2. **La ventana no aprueba el cambio.** Al terminar, el operador o el administrador decide:
   - **Actualizar SoT**, si el cambio quedó como se planificó;
   - **Rollback**, si no.
3. Si al terminar la ventana el equipo sigue distinto de la SoT, llega un **recordatorio** por Telegram.

## 10. Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| Vuelve a la pantalla de acceso | La sesión venció (8 horas sin actividad) | Ingresa de nuevo. |
| El código de verificación no funciona | La hora del celular está desfasada o el código ya cambió | Usa el código nuevo. Si sigue fallando, pide a un administrador **Restablecer MFA**. |
| No veo el botón Rollback o Actualizar SoT | Tu perfil no lo permite, o el equipo no tiene drift | Revisa tu perfil (5.4) y el estado del equipo. |
| **No se aplicó** al confirmar una acción | El drift cambió mientras confirmabas | Revisa el drift nuevo y repite la acción. |
| La solicitud aparece vencida | El drift cambió antes de que se revisara | Crea una solicitud nueva. |
| Indicador **LAB ARRANCANDO** y botón Actualizar desactivado | El laboratorio se está encendiendo | Espera unos minutos. |
| Indicador **SIN SEÑAL** o **SIN CONEXIÓN** | El NOC no recibe datos del motor | Recarga la página. Si persiste, avisa al Rol 2. |
| Usuario **No identificado** en un drift | No hay registro de quién hizo el cambio | El drift es válido igual: investígalo (8.2) y avisa al Rol 4. |

## 11. Buenas prácticas y seguridad

- Cada persona usa **su propio usuario**. No se comparten cuentas ni códigos.
- **Cierra sesión** al terminar y no uses «Recordar este dispositivo» en equipos compartidos.
- Escribe **notas claras** en cada acción, con el número de ticket: quedan en el registro de auditoría.
- Antes de un **rollback**, confirma con el equipo que el cambio no estaba autorizado.
- Una **ventana de mantenimiento no reemplaza la decisión**: revisa cada cambio al terminar.
- Las claves temporales se entregan por un canal seguro, nunca por correo ni chat abierto.

## 12. Soporte

| Tema | A quién acudir |
|---|---|
| Laboratorio apagado, equipos o red | Rol 1: infraestructura de red y laboratorio |
| Motor de comparación, fuente de verdad o datos que no llegan | Rol 2: automatización |
| Uso del NOC, acceso, usuarios o avisos | Rol 3: panel de monitoreo (NOC) y acceso seguro |
| Seguridad, cambios no identificados o pruebas | Rol 4: ciberseguridad, pruebas y gestión |

## Anexo A. Glosario

| Término | Definición |
|---|---|
| **AP** | Punto de acceso Wi-Fi. |
| **Auditoría** | Registro de quién hizo qué, cuándo y desde dónde. |
| **Configuración** | Las instrucciones que le dicen a cada equipo de red cómo trabajar. |
| **Drift** | Diferencia entre la configuración real de un equipo y su SoT. |
| **Evidencia** | Archivo `.txt` con el detalle de un evento, para respaldo. |
| **Git** | Sistema que guarda las versiones de la SoT con su historial. |
| **Meraki** | Equipos Cisco que se administran desde la nube; AFP UNO facilitó seis para las pruebas. |
| **MFA** | Ingreso en dos pasos: clave más un código temporal del celular. |
| **NOC** | Centro de monitoreo de la red; aquí, el panel web de NetEnforcer. |
| **Rollback** | Devolver un equipo a su configuración aprobada. |
| **SoT (fuente de verdad)** | Copia oficial y aprobada de la configuración de cada equipo. |
| **Ticket** | Número de la solicitud de cambio aprobada, por ejemplo `CHG-1234`. |
| **Ventana de mantenimiento** | Horario programado para cambios autorizados en ciertos equipos. |

## Anexo B. Mensajes del sistema

| Mensaje | Significado |
|---|---|
| **Rollback aplicado** | El equipo volvió a su SoT; se indica la versión y la verificación del motor. |
| **SoT actualizada** | La configuración real pasó a ser la aprobada. |
| **Ya estaba en la última versión** | No había nada nuevo que incorporar a la SoT. |
| **Solicitud … enviada** | Un administrador la revisará en Eventos de auditoría → Solicitudes. |
| **Solicitud … rechazada** | El operador verá que debe hacer Rollback. |
| **No se aplicó: …** | La acción no se ejecutó; el motivo aparece a continuación. |
| **El rollback solo aplica a equipos con drift** | El equipo está conforme; no hay nada que revertir. |
| **Tu rol no permite exportar evidencia** | El perfil Lector no descarga evidencia. |
| **Evidencia descargada (…). La descarga quedó registrada.** | El archivo se bajó y quedó en la auditoría. |
| **Acceso restringido** | La vista Configuración es solo para administradores. |
