# ISO-Guía 29110

Biblioteca web y herramienta de autoevaluación académica para la familia ISO/IEC 29110. Desarrollada con Django 5.2 LTS, SQLite, plantillas HTML y openpyxl.

## Instalación y demostración

Requisitos para el equipo de laboratorio. Windows con PowerShell y Python 3.11 o posterior. Python 3.12 es la versión verificada. El ZIP de entrega incluye las dependencias para instalar sin Internet después de instalar Python.

Extrae el ZIP y abre PowerShell en la carpeta que contiene `manage.py`. Ejecuta:

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

Abre [ISO-Guía en el equipo local](http://127.0.0.1:8000/). La instalación de demostración crea estas cuentas:

| Perfil | Usuario | Contraseña |
| --- | --- | --- |
| Evaluador | `docente` | `ISO-Guia-Demo-29110!` |
| Consultor | `consultor` | `ISO-Guia-Consulta-29110!` |
| Administrador | `admin-demo` | `ISO-Guia-Admin-Demo!` |

Son credenciales locales para pruebas académicas; no las uses en una instalación publicada. El tablero del Evaluador muestra las evaluaciones ficticias de Nodo Andino.

Si prefieres una cuenta administrativa propia en lugar de `admin-demo`, crea un superusuario:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

En un equipo con Python y una terminal Bash, puedes hacer la instalación equivalente:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py inicializar --demo
python manage.py runserver 127.0.0.1:8000
```

Si tienes la carpeta `wheels/` del ZIP, usa `python -m pip install --no-index --find-links wheels -r requirements.txt`. Para trabajo con datos propios inicia una instalación limpia con `instalar.ps1 -SinDemo` en Windows, o con `manage.py inicializar` en los demás sistemas.

## Perfiles y flujos de trabajo

La demostración incluye las cuentas y contraseñas de la tabla anterior. En instalaciones existentes, ejecuta `python manage.py inicializar --demo` para agregar las cuentas demo que falten. El comando no cambia la contraseña de una cuenta que ya existía.

### Evaluador

**Cuenta demo:** `docente` · `ISO-Guia-Demo-29110!`

1. Inicia sesión en la página principal. El tablero muestra la organización de ejemplo y sus resultados.
2. Para empezar un caso propio, pulsa **Registrar organización** y completa nombre, tamaño del equipo y perfil.
3. Ve a **Biblioteca**, busca la norma que quieres evaluar y abre su ficha. En **Lista de verificación**, selecciona la organización y pulsa **Abrir lista de verificación**.
4. En cada ítem, marca el resultado. Los botones guardan la respuesta. En **Editar detalles** puedes completar responsable, fecha, observación, acción de mejora y una evidencia mediante archivo o enlace.
5. Cuando todos los ítems estén respondidos, cierra la evaluación. Si el resultado es 100 %, adjunta evidencia a cada ítem con puntuación máxima. El cierre queda en el historial.
6. Desde el tablero o la evaluación consulta brechas y exporta el reporte a Excel.

Puede crear organizaciones y editar cualquier evaluación abierta del espacio compartido. No administra el catálogo ni las cuentas.

### Consultor

**Cuenta demo:** `consultor` · `ISO-Guia-Consulta-29110!`

1. Inicia sesión y abre **Tablero**.
2. Selecciona una organización para consultar sus indicadores, evaluaciones recientes, historial y acciones de mejora.
3. Abre una evaluación para revisar respuestas y evidencias. Puede descargar evidencias y exportar el reporte a Excel.
4. Usa **Biblioteca** y **Mapa de la familia** para consultar las fichas y normas disponibles.

Es un perfil de solo lectura: no puede registrar organizaciones, iniciar ni editar evaluaciones, ni administrar cuentas o catálogo.

### Administrador

**Cuenta demo:** `admin-demo` · `ISO-Guia-Admin-Demo!`

1. Entra a `/admin/` con una cuenta administrativa.
2. Para crear una familia manualmente, abre **Familias → Añadir**. Escribe una categoría por línea en el formato `clave | Nombre`, por ejemplo `gestion | Gestión`.
3. Abre **Normas → Añadir**, selecciona familia y tipo, y completa la ficha. Puedes definir la escala de respuesta y los umbrales con las líneas que explica el formulario.
4. Añade los apartados en el formulario de la norma. Guarda; luego abre cada apartado y añade sus ítems.
5. Para cargar una familia preparada, abre **Familias → Importar catálogo JSON**. El importador valida el archivo y ofrece sincronizar registros coincidentes sin borrar ítems.
6. En **Usuarios**, crea cuentas y asigna el grupo **Evaluador** o **Consultor**. Para conceder Administración, activa los permisos de personal y superusuario solo en la cuenta que corresponda.

El administrador puede gestionar familias, normas, apartados, ítems y usuarios. También puede usar las funciones del sistema. El perfil administrativo se determina por los permisos de Django; no es un grupo llamado “Administrador”.

### Acceso y datos compartidos

La Biblioteca y las fichas de normas son públicas. El tablero, las evaluaciones, las evidencias y las exportaciones requieren iniciar sesión. La aplicación usa un único espacio de trabajo compartido: los usuarios autenticados pueden consultar las organizaciones disponibles, según los permisos de su perfil.

Las credenciales publicadas son solo para la demostración local. No las uses en una instalación accesible desde una red o Internet; crea cuentas y contraseñas propias para ese caso.

## Indicador e historial

`100 × (C + 0,5 × P) / (T − NA)`. Los ítems sin marcar siguen en el denominador y valen cero. Los estados se asignan con el valor previo al redondeo.

| Caso | Estado |
| --- | --- |
| Sin respuestas | No iniciado |
| Con respuestas aplicables y menos de 40 % | En inicio |
| Desde 40 % y menos de 80 % | En progreso |
| Desde 80 % y menos de 100 % | Casi conforme |
| 100 % | Conforme |
| Todos los ítems excluidos | No aplica, sin porcentaje |

La ficha del Perfil Básico muestra la edición vigente de 2025. Su lista académica usa las 67 tareas del perfil de 2011 que toma como referencia la guía ESPE. El tablero agrega los ítems de la última evaluación de cada norma que la organización haya iniciado. Cada evaluación conserva sus enunciados, metadatos y respuestas. El cierre al 100 % requiere evidencia por cada ítem marcado Cumple.

## Código y pruebas

| Ruta | Responsabilidad |
| --- | --- |
| `config/` | Configuración, acceso y URLs |
| `guide/templates/`, `guide/static/` | Presentación web |
| `guide/views.py`, `forms.py`, `services.py`, `reports.py` | Flujos, validación, cálculo y reporte |
| `guide/models.py`, `migrations/`, `data/` | Modelo, persistencia y catálogo inicial |
| `docs/` | Fuentes editables de la documentación y guion de exposición |
| `output/` | PDFs, reporte de ejemplo e instalador |

Para integrar otras familias, consulta [Integrar otra familia ISO](docs/catalogos-extensibles.md). Los catálogos se validan con `manage.py inicializar --catalog <archivo.json> --check` y se incorporan con el mismo comando sin `--check`.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

La base de datos local queda en `var/iso-guia.sqlite3` e incluye los adjuntos. Detén el servidor antes de copiarla para un respaldo. El comando de inicialización conserva los datos de catálogo que ya existen. Usa Administración para editar el catálogo instalado.

## Entrega académica

- [Informe técnico editable](docs/informe-tecnico.md) y [fuentes de consulta](docs/fuentes.md).
- [Manual de usuario](docs/manual-usuario.md) y [manual técnico](docs/manual-tecnico.md).
- [Evidencias de GP e IS](docs/evidencias-gp-is.md) y [guion de exposición de 10 minutos](docs/guion-demo.md).
- El equipo debe incorporar sus nombres, realizar y documentar sus revisiones, validar en un segundo equipo y registrar sus propios aportes en el repositorio GitHub definido para la asignatura.

Los PDF se pueden actualizar desde los Markdown de `docs/`. Instala `reportlab` en un entorno de documentación y ejecuta `python docs/generar_pdf.py` en Windows con Times New Roman instalado.
