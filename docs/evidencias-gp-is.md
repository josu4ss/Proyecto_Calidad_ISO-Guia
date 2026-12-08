# Carpeta de evidencias GP e IS

ISO-Guía 29110 · Perfil Básico · Registro de trabajo del equipo

Los documentos de trabajo describen el alcance y la implementación disponible. Los campos pendientes se completan con las actas, decisiones, revisiones y aportes reales del equipo. Nodo Andino es una organización ficticia independiente de la ejecución del proyecto.

## GP.1 · Enunciado del trabajo

Construir una biblioteca web navegable con las 14 partes indicadas en la Tabla 6 de la guía ESPE. Las personas usuarias deben consultar el contenido de las partes y su acceso oficial. Las personas evaluadoras deben registrar organizaciones, responder listas, adjuntar evidencias y consultar indicadores, brechas e historial.

La entrega incluye código fuente e instrucciones, instalador local, informe técnico, evidencias GP/IS, manuales, reporte generado por el sistema y una demostración de 10 minutos. Las fichas mantienen enlaces al portal oficial. El equipo usará una organización ficticia para demostrar el flujo.

Los criterios de aceptación incluyen las 14 fichas, los cuatro valores de respuesta, 67 tareas históricas de GP e IS en el Perfil Básico, el cálculo de la guía, persistencia, roles, exportación Excel y ejecución en un equipo de laboratorio. Se entregará el código en una versión identificada del repositorio del equipo.

Responsables de revisión · Gestor del proyecto y representante académico

Estado de revisión · Pendiente de constancia del equipo

## GP.1 · Plan de trabajo

La guía informa una duración de dos semanas y presenta tres fases sugeridas. Se conservan las tres fases en diez jornadas hábiles. La entrega se alinea con la fecha que confirme el equipo en Moodle.

1. **Días 1 a 2 · Planificación y análisis.** Asignar roles, validar alcance y trazabilidad de requisitos, acordar fuentes, definir casos de aceptación.
2. **Días 3 a 7 · Diseño y construcción.** Revisar el modelo, verificar fichas y listas, integrar gestión de evaluaciones, tablero, reportes y administración.
3. **Días 8 a 10 · Verificación y cierre.** Ejecutar pruebas, ensayar el flujo en el laboratorio, revisar productos, registrar la versión y ensayar la exposición.

<!-- pagebreak -->

## GP.1 · Recursos, roles y control de versiones

- **Integrante 1 · GP y AN.** Plan, enunciado, requisitos, actas y aceptación. Responsable nominal pendiente.
- **Integrante 2 · DIS y LT.** Arquitectura, datos, catálogo, fuentes y revisión de contenido. Responsable nominal pendiente.
- **Integrante 3 · PR y ET.** Flujos, pruebas, empaquetado y demostración. Responsable nominal pendiente.

Cada persona dispone de su equipo y acceso a Python, Git y un repositorio académico. Se propone un presupuesto de 15 horas por integrante, equivalente a 45 horas en total, sujeto al calendario del equipo.

Orden de dependencias. Requisitos y fuentes preceden a la revisión del catálogo. Modelo y permisos preceden a las evaluaciones. Evaluaciones preceden a tablero y exportación. Pruebas e instalación preceden a la revisión de aceptación.

Control de versiones. Cada persona registra sus propios cambios en Git y relaciona las revisiones con el requisito o evidencia correspondiente. Los productos revisados se identifican con una etiqueta de entrega que puede reproducirse desde un clon. El equipo confirma el respaldo del repositorio remoto y conserva una copia local de la base de demostración cuando sea necesario.

- **Riesgo R1.** Ediciones sustituidas o enlaces desactualizados. Confirmar cada ficha en ISO antes de entregar y registrar una fecha de consulta.
- **Riesgo R2.** Instalación con restricciones de red. Usar el ZIP con dependencias descargadas y repetir la instalación desde una copia limpia.
- **Riesgo R3.** Integración al cierre. Probar el flujo temprano con Nodo Andino y con un caso vacío.
- **Riesgo R4.** Aportes o aprobaciones sin trazabilidad. Relacionar commits, revisión de productos y actas con las personas que intervinieron.

<!-- pagebreak -->

## GP.2 · Acta de reunión y seguimiento

Registro editable para diligenciar después de cada reunión real.

- Fecha y modalidad · ______________________________
- Asistentes y roles · ______________________________
- Objetivo de la reunión · ______________________________
- Decisiones, responsable y fecha comprometida · ______________________________
- Productos verificados y referencia de commit · ______________________________
- Riesgos y seguimiento pendiente · ______________________________
- Confirmación de asistentes · ______________________________

En cada reporte de avance, consigna tareas planificadas, tareas completadas, avance real, impedimentos y acciones de corrección con responsable y fecha.

## GP.3 · Registro de decisiones y cambios

**DC-01 · Ediciones de Entrada y Básico.** El catálogo ISO registra ediciones de 2025 y los años 2012 y 2011 figuran en la guía de la ESPE. La implementación muestra la edición vigente, enlaza la referencia histórica y registra la base de 2011 en las evaluaciones del Perfil Básico. Revisión académica del equipo pendiente.

**DC-02 · División por cero.** Si todos los ítems se marcan como No aplica, el denominador es cero. La implementación muestra No aplica sin porcentaje. Se comprueba como caso de prueba del cálculo.

**DC-03 · Instalador local.** La guía admite instalador o URL. La implementación usa un ZIP con scripts Windows y dependencias para instalación local una vez que Python está disponible.

Para solicitudes nuevas, registra identificador, solicitante, fecha, descripción, impacto en alcance/tiempo/recursos, decisión, responsable, evidencia de verificación y cierre.

<!-- pagebreak -->

## IS.2 a IS.5 · Productos de ingeniería

- **IS.2 · Requisitos.** Los RF y RNF de la guía se relacionan con los módulos y sus verificaciones en el informe técnico.
- **IS.3 · Diseño.** El informe describe las capas y el modelo de entidades. La instantánea mantiene las listas evaluadas aunque cambie el catálogo.
- **IS.4 · Construcción.** La implementación se organiza en configuración, datos, lógica de evaluación, reportes y presentación web.
- **IS.5 · Pruebas.** Se ejecutó la suite automatizada con siete casos. Se verificaron límites del cálculo, roles y CSRF, persistencia de respuestas, adjuntos, exportación, búsqueda, catálogo y protección del historial.
- **IS.6 · Entrega.** El ZIP contiene el sistema, los manuales, el informe técnico, el caso de ejemplo y el guion de presentación.

## Resultado de pruebas ejecutadas

Entorno del 25 de noviembre de 2026. Windows, Python 3.12, Django 5.2.19 y SQLite. Comandos ejecutados: `manage.py test -v 2`, `manage.py check` y `manage.py makemigrations --check --dry-run`. Los siete casos pasaron y se comprobó que el modelo coincide con las migraciones.

En el navegador se verificaron biblioteca, inicio de sesión, tablero y evaluación de Nodo Andino. En cinco peticiones por ruta con el cliente de pruebas de Django, la ficha del Perfil Básico tomó hasta 84 ms y su evaluación hasta 17 ms de procesamiento local. La medición completa en el equipo de laboratorio y la revisión del cliente académico quedan pendientes de registro.

<!-- pagebreak -->

## GP.4 · Acta de aceptación

Estado · Pendiente de revisión y firma

- Proyecto · ISO-Guía 29110
- Representante que recibe · ______________________________
- Fecha y hora de revisión · ______________________________
- Enlace GitHub y etiqueta o commit revisados · ______________________________
- Entorno y versión de Python · ______________________________

### Criterios a verificar

1. Abrir la biblioteca, encontrar una parte con el buscador y visitar su fuente oficial.
2. Registrar o seleccionar una organización y evaluar una norma con los cuatro valores disponibles.
3. Adjuntar evidencia, revisar brechas y comparar dos evaluaciones cerradas.
4. Comprobar la exportación de Excel y el alcance de los roles.
5. Ejecutar el instalador y confirmar que los datos sobreviven al cierre y nuevo arranque.
6. Confirmar la recepción del código, el informe, los manuales, los productos GP/IS y la demostración.

Resultado de la revisión · ______________________________

Observaciones o compromisos · ______________________________

Firma de quien recibe · ______________________________

Firma del gestor del proyecto · ______________________________
