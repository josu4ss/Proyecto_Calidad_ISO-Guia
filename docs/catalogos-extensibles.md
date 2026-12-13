# Integrar otra familia ISO

El catálogo se administra como un archivo JSON por familia. Los valores `key` de `document_types` son claves estables; `label` es el texto que aparece en la biblioteca y el mapa. Cada norma indica su `kind` con una de esas claves. Los tipos de documento no están limitados a los usados por ISO/IEC 29110.

## Estructura de una familia

Parte de `guide/data/catalogo.json`. El nivel superior contiene:

- `family`: `name`, `description` y `document_types` (lista de `{ "key", "label" }`).
- `standards`: lista de normas con `slug`, `code`, `title`, `edition`, `kind`, propósito, introducción, audiencia, perfiles, contenidos, acceso, enlace oficial, relaciones y apartados.
- `sections`: lista de objetos `{ "process", "code", "title", "items" }`. Cada ítem es `[code, statement, expected, role]`. Se aceptan también las listas de cuatro elementos usadas por el catálogo existente.
- `scoring_scheme` (opcional): respuestas, pesos, exclusiones y umbrales del instrumento. Si se omite, se aplica la escala actual de ISO-Guía 29110.

Los campos de ficha actuales (`purpose`, `introduction`, `audience`, `profiles`, `contents`, `access`) se mantienen para la consulta pública. `contents` puede ser texto o una lista de líneas. Incluye `official_url`, o `iso` si el enlace oficial sigue el patrón `https://www.iso.org/standard/<id>.html`. Usa los enlaces de fuentes autorizadas y verifica edición, alcance y permisos de reproducción antes de publicar preguntas o material normativo.

## Instrumento configurable

Ejemplo de configuración técnica; adapta los rótulos, pesos, exclusiones y límites al método que corresponda. No representa requisitos de una norma específica:

```json
{
  "responses": [
    {"code": "OK", "label": "Implementado", "weight": 1},
    {"code": "PA", "label": "Parcial", "weight": 0.5},
    {"code": "NO", "label": "Pendiente", "weight": 0},
    {"code": "NA", "label": "Fuera de alcance", "weight": 0, "excluded": true}
  ],
  "thresholds": [
    {"minimum": 0, "label": "Inicial"},
    {"minimum": 50, "label": "En desarrollo"},
    {"minimum": 80, "label": "Avanzado"},
    {"minimum": 100, "label": "Completo"}
  ],
  "unstarted_label": "No iniciado",
  "excluded_label": "No aplica"
}
```

La aplicación calcula el porcentaje normalizado respecto del mayor peso no excluido. El cálculo y la configuración se copian a la evaluación al iniciarla, para que editar luego el catálogo no cambie sus resultados. Los umbrales ordenados se comparan contra el porcentaje sin redondear.

## Validar, cargar y sincronizar

Desde la carpeta que contiene `manage.py`:

```powershell
python manage.py inicializar --catalog .\catalogos\nueva-familia.json --check
python manage.py inicializar --catalog .\catalogos\nueva-familia.json
python manage.py inicializar --catalog .\catalogos\nueva-familia.json --sync
```

`--check` valida el JSON sin escribir en la base. La carga normal agrega registros faltantes y no sobrescribe las fichas instaladas. `--sync` actualiza metadatos y apartados/ítems con el mismo slug y código, agrega entradas nuevas y relaciones. No borra apartados ni ítems ausentes del archivo; archiva o elimina contenido manualmente desde Administración después de revisar sus dependencias. Las evaluaciones existentes conservan sus textos y respuestas como instantánea, además de su escala de puntuación.

Aplica las migraciones antes de importar en una instalación existente:

```powershell
python manage.py migrate
```

También puedes importar el mismo archivo desde **Administración → Familias → Importar catálogo JSON**. La cuenta necesita permisos para agregar o cambiar familias. La pantalla valida el archivo antes de importarlo y ofrece la sincronización segura como opción.

Las organizaciones y los ítems de todas las familias aparecen en el mismo espacio de trabajo de la aplicación. Las puntuaciones de distintas escalas se combinan en el tablero mediante un promedio ponderado por ítems aplicables; cada evaluación conserva y muestra su propia metodología.

El código puede repetirse para distintas ediciones dentro de una familia; la combinación familia, código y edición debe ser única. Asigna un `slug` distinto a cada edición. Esto permite mantener varias versiones publicadas en el catálogo a la vez. Si sincronizas cambios de texto en una edición ya usada, los enunciados, roles, evidencia esperada y esquema de puntuación de las evaluaciones iniciadas permanecen como estaban al comenzar.
