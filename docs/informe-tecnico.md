# ISO-Guía 29110

Informe técnico del proyecto final del segundo parcial

Universidad de las Fuerzas Armadas ESPE

Departamento de Ciencias de la Computación · Carrera de Ingeniería de Software

Aseguramiento de la Calidad del Software · NRC 36844 / paralelo 5

Docente Ing. Diego Gamboa Mgtr.

Integrantes del equipo · Completar antes de entregar

Sangolquí, noviembre de 2026

<!-- pagebreak -->

## Introducción

ISO-Guía 29110 reúne en una aplicación web la consulta de la familia ISO/IEC 29110 y la autoevaluación de sus prácticas. Las entidades muy pequeñas pueden consultar qué documentos corresponden a su perfil, registrar evidencias de aplicación y conservar un historial de resultados. El alcance académico corresponde a la Tabla 6 de la guía de la ESPE (2026).

La serie distingue documentos introductorios, especificaciones de perfil, documentos de evaluación y guías de aplicación. La visión general y el vocabulario facilitan la selección y el uso coherente de esos documentos (ISO/IEC, 2024a, 2024b). La aplicación presenta las ediciones catalogadas, incluidos los reemplazos de Entrada y Básico en 2025 (ISO/IEC, 2025a, 2025b). Para el ejercicio del Perfil Básico, la lista conserva las tareas históricas de GP e IS de la referencia de 2011, como pide la guía académica (ISO/IEC, 2011).

## Requisitos y trazabilidad

- **RF-01 a RF-04.** La biblioteca contiene 14 fichas agrupadas, con búsqueda, índice de capítulos, mapa navegable, referencias y acceso oficial.
- **RF-05 a RF-08.** El evaluador registra una organización y abre una lista por norma. Los ítems muestran proceso, actividad, tarea, evidencia esperada y rol. Cada respuesta guarda resultado, responsable, fecha, observación, acción de mejora y evidencias.
- **RF-09 a RF-12.** El tablero muestra avances por organización, norma y proceso. Los estados usan el porcentaje de la guía. Las brechas enlazan a las respuestas que las originaron.
- **RF-13 a RF-15.** Cada evaluación exporta un libro Excel, conserva sus cierres anteriores y ofrece administración de contenido y usuarios.
- **RNF-01 a RNF-03.** Desde una ficha con organización seleccionada, abrir la lista y marcar un estado toma dos acciones. SQLite conserva el registro. Django aplica autenticación mediante hash de contraseña, sesiones, protección CSRF y permisos.
- **RNF-04 a RNF-07.** Las páginas usan HTML renderizado por el servidor. El equipo dispone de instalación reproducible, pruebas, código legible, contraste, enlaces descriptivos y navegación por teclado.

<!-- pagebreak -->

## Arquitectura y justificación tecnológica

La presentación utiliza plantillas Django y CSS adaptable. La aplicación funciona con HTML y formularios. Los enlaces y los controles nativos admiten teclado y el estado de una respuesta se comunica con texto.

La lógica de aplicación se distribuye en vistas, formularios y servicios. Las vistas comprueban permisos y coordinan los flujos. Los formularios validan datos y evidencias. El cálculo y la creación de la instantánea de evaluación residen en servicios. openpyxl produce un libro con resumen y detalle.

La capa de datos usa el ORM de Django, migraciones y SQLite. El mismo archivo contiene las evidencias adjuntas. Una transacción guarda la respuesta y su adjunto. Otra protege el cierre frente a modificaciones concurrentes. Una restricción de base de datos permite un borrador por organización y norma. El catálogo se inicializa desde JSON y el administrador puede añadir familias sin desplegar código.

Se eligió Django 5.2 LTS porque proporciona formularios, permisos, autenticación, migraciones y administración con una sola dependencia principal. SQLite simplifica la instalación y el respaldo en un laboratorio. El almacenamiento y las cuentas comparten un espacio de trabajo local. El instalador cubre este escenario de uso.

## Modelo entidad-relación

<!-- er-diagram -->

Las respuestas retienen una instantánea del código, enunciado, apartado, evidencia esperada y rol. Si se elimina un ítem del catálogo, las respuestas existentes conservan esa información. La evaluación también conserva la edición de catálogo, la base usada para su lista y los datos de identificación del evaluador y la organización.

<!-- pagebreak -->

## Indicador y decisiones de cálculo

Cumplimiento = 100 × (C + 0,5 × P) / (T − NA). C representa Cumple, P Cumple parcialmente, T el total de ítems y NA los excluidos. Las respuestas todavía sin evaluar permanecen en el denominador y su aporte es cero.

Los límites se aplican antes del redondeo. Sin respuestas el estado es No iniciado. Si todos los ítems se excluyen, el estado es No aplica y se omite el porcentaje. Una lista revisada con 0 % se clasifica En inicio. Desde 40 % queda En progreso, desde 80 % Casi conforme y el 100 % exacto corresponde a Conforme. Para cerrar al 100 %, se requiere evidencia en cada ítem conforme.

La agregación de una organización toma los ítems de su última evaluación de cada norma iniciada. Así cada ítem aplicable tiene el mismo peso. Los borradores se identifican en el tablero y cada cierre queda disponible para comparaciones posteriores.

## Pruebas y caso de ejemplo

Las pruebas de Django verificaron el cálculo, los límites, las exclusiones, el control de acceso, la protección CSRF, los conteos de catálogo, la búsqueda, la descarga de adjuntos, las acciones de mejora, el cierre y la exportación. Las verificaciones de configuración y migraciones se ejecutaron sin incidencias. Los pasos reproducibles están en el manual técnico.

El cliente de pruebas midió cinco peticiones por ruta. El procesamiento máximo fue de 84 ms para la ficha del Perfil Básico y de 17 ms para su lista. El resultado corresponde al equipo de desarrollo. El criterio completo de carga se debe comprobar en el equipo de laboratorio.

Nodo Andino es un caso ficticio con ocho personas y perfil Básico. En la última evaluación del Perfil Básico, 39 ítems cumplen, 10 cumplen parcialmente, 9 no cumplen y 9 no aplican. El resultado es 75,86 % sobre 58 ítems aplicables y el estado es En progreso. El Excel de entrega fue generado por la aplicación.

## Declaración de herramientas de IA

Se usó OpenAI Codex para elaborar la implementación inicial, apoyar la búsqueda de fuentes, redactar preguntas de autoevaluación y borradores de documentación, generar el caso ficticio y ejecutar verificaciones. El equipo debe completar la revisión de contenido, registrar sus aportes individuales y formalizar las aprobaciones académicas con evidencia real.

<!-- pagebreak -->

## Referencias

Django Software Foundation. (2026). Django documentation (Version 5.2). https://docs.djangoproject.com/en/5.2/

International Organization for Standardization & International Electrotechnical Commission. (2011). Software engineering — Lifecycle profiles for Very Small Entities (VSEs) — Part 5-1-2 (ISO/IEC TR 29110-5-1-2:2011). https://www.iso.org/standard/51153.html

International Organization for Standardization & International Electrotechnical Commission. (2024a). Systems and software engineering — Lifecycle profiles for very small entities (VSEs) — Part 1-1: Overview (ISO/IEC 29110-1-1:2024). https://www.iso.org/standard/85337.html

International Organization for Standardization & International Electrotechnical Commission. (2024b). Systems and software engineering — Lifecycle profiles for very small entities (VSEs) — Part 1-2: Vocabulary (ISO/IEC 29110-1-2:2024). https://www.iso.org/standard/85338.html

International Organization for Standardization & International Electrotechnical Commission. (2025a). Systems and software engineering — Life cycle profiles for very small entities (VSEs) — Part 5-1-1 (ISO/IEC 29110-5-1-1:2025). https://www.iso.org/standard/85420.html

International Organization for Standardization & International Electrotechnical Commission. (2025b). Systems and software engineering — Life cycle profiles for very small entities (VSEs) — Part 5-1-2 (ISO/IEC 29110-5-1-2:2025). https://www.iso.org/standard/82669.html

Universidad de las Fuerzas Armadas ESPE. (2026). Guía de actividad del proyecto final del segundo parcial. Departamento de Ciencias de la Computación.
