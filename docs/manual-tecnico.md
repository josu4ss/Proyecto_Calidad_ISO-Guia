# Manual técnico de instalación

ISO-Guía 29110 · Aplicación local para laboratorio

## Requisitos

Windows con PowerShell y Python 3.11 o posterior. El entorno de verificación utilizó Python 3.12, Django 5.2.19, SQLite y openpyxl 3.1.5. El ZIP contiene paquetes Python para instalar sin conexión. Las fuentes Git sin carpeta `wheels/` descargan dependencias desde PyPI.

## Instalar y ejecutar en Windows

Extrae el ZIP en una carpeta con permiso de escritura. Abre PowerShell en la carpeta que contiene `manage.py`.

```
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

La primera orden crea el entorno virtual, instala las dependencias, aplica las migraciones y agrega el catálogo y los datos de prueba. La segunda levanta el servidor local. Abre http://127.0.0.1:8000/. La cuenta de demostración es `docente` con la contraseña `ISO-Guia-Demo-29110!`.

Si el puerto 8000 está en uso, ejecuta `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1 -Puerto 8001` y abre la misma dirección con el puerto 8001. Para proporcionar otro Python, añade `-Python` y la ruta de su ejecutable al instalador. Pulsa Ctrl+C para detener el servidor.

Para trabajo con datos propios, parte de una copia limpia y ejecuta el instalador con `-SinDemo`. Crea la cuenta de administración con:

```
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## Verificar la instalación

```
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

En laboratorio, repite la prueba en un equipo que no participó en el desarrollo. Registra la versión de Python, los tiempos de carga, el resultado de los comandos y la prueba de persistencia tras reiniciar.

<!-- pagebreak -->

## Instalación con terminal Bash

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py inicializar --demo
python manage.py runserver 127.0.0.1:8000
```

Para instalar sin conexión desde el ZIP, sustituye la orden de pip por `python -m pip install --no-index --find-links wheels -r requirements.txt`. Omite `--demo` para cargar solo el catálogo y los grupos de acceso.

## Datos, respaldo y recuperación

Por defecto, los datos y los archivos adjuntos se guardan en `var/iso-guia.sqlite3`. Detén el servidor, copia el archivo SQLite a una ubicación autorizada y vuelve a iniciar. Para probar recuperación, restaura una copia en un directorio separado, configura `ISO_DATA_DIR` con esa ruta y comprueba que se abre una evaluación con sus adjuntos.

El comando `inicializar` crea los registros de catálogo faltantes. Las normas ya cargadas se actualizan en Administración. Archiva una norma con evaluaciones desactivando su visibilidad, para conservar la relación con el historial. Una norma sin evaluaciones se puede eliminar.

## Parámetros y alcance

- `ISO_DATA_DIR` define la carpeta de datos.
- `ISO_DEBUG` vale 1 por defecto para la instalación local. La opción 0 requiere una clave de sesión privada en `ISO_SECRET_KEY` y HTTPS.
- `ISO_ALLOWED_HOSTS` contiene los hosts autorizados separados por comas. El valor local permite localhost y loopback.
- `ISO_TRUST_PROXY=1` habilita el reconocimiento de HTTPS detrás de un proxy que controla el encabezado X-Forwarded-Proto.

La entrega usa el instalador local. Si el equipo decide hospedar la aplicación, debe configurar un servidor WSGI, HTTPS, sus propios usuarios, archivos estáticos obtenidos con `collectstatic` y almacenamiento persistente.
