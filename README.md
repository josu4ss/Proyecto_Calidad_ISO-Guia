# ISO-Guía 29110

Biblioteca web y herramienta de autoevaluación académica para la familia ISO/IEC 29110. Desarrollada con Django 5.2 LTS, SQLite, plantillas HTML y openpyxl.

## Instalación y demostración

Requisitos para el equipo de laboratorio. Windows con PowerShell y Python 3.11 o posterior. Python 3.12 es la versión verificada. El ZIP de entrega incluye las dependencias para instalar sin Internet después de instalar Python.

Extrae el ZIP y abre PowerShell en la carpeta que contiene `manage.py`. Ejecuta:

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

Abre [ISO-Guía en el equipo local](http://127.0.0.1:8000/). En **Iniciar sesión**, usa el usuario `docente` y la contraseña `ISO-Guia-Demo-29110!`. La cuenta es de prueba y tiene el rol Evaluador. El tablero muestra las evaluaciones ficticias de Nodo Andino.

Para explorar **Administración**, crea tu propia cuenta:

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

## Recorrido

1. **Biblioteca.** Busca por palabra o código y abre una ficha. El mapa conecta los grupos de documentos con sus fichas. Cada ficha enlaza al catálogo oficial e indica el tipo de acceso.
2. **Evaluación.** Registra una organización desde el tablero. En una ficha elige la organización, abre la lista y marca uno de los cuatro resultados. **Editar detalles** permite adjuntar archivo o enlace y registrar responsable, fecha, observaciones y una acción de mejora.
3. **Tablero.** Revisa cumplimiento ponderado, avances por norma y proceso, acciones de mejora e historial. Abre una evaluación para descargar el Excel o cerrarla con los ítems ya marcados.
4. **Administración.** Gestiona familias, normas, apartados, ítems y usuarios. Asigna al usuario el grupo **Evaluador** o **Consultor**. El administrador usa la cuenta con permisos administrativos.

El catálogo está disponible para consulta pública. Las evaluaciones, sus evidencias y las exportaciones requieren una sesión iniciada. El rol Consultor tiene lectura. El rol Evaluador agrega organizaciones y trabaja en evaluaciones abiertas. Este proyecto tiene un único espacio de trabajo compartido entre las cuentas.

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
