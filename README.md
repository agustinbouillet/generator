# Generator

Herramienta en Python que organiza un directorio de recursos (JavaScript, SCSS y HTML) y compila su contenido dentro de plantillas de texto. Comprime los archivos fuente y, a continuación, sustituye los marcadores de las plantillas por el contenido resultante.

## ¿Qué hace?

1. **Comprime JavaScript** con `uglifyjs` (elimina `console.log`, minifica y ofusca nombres).
2. **Compila SCSS** a CSS comprimido con `sass`.
3. **Minifica HTML** con `html-minifier`.
4. **Genera plantillas**: lee cada archivo comprimido, lo asocia a una clave y sustituye los marcadores `$clave` de la plantilla por su contenido.

## Requisitos

- Python 3.10 o superior.
- Las siguientes herramientas de línea de comandos instaladas y disponibles en el `PATH`:
  - [`uglify-js`](https://github.com/mishoo/UglifyJS): `npm install -g uglify-js`
  - [`sass`](https://sass-lang.com/install): `npm install -g sass`
  - [`html-minifier`](https://github.com/kangax/html-minifier): `npm install -g html-minifier`

## Instalación

```bash
git clone https://github.com/agustinbouillet/generator.git
cd generator
pip install .
```

> Si trabajas con los archivos descargados en lugar de con el repositorio, recuerda que `utils_-___init__.py` debe guardarse dentro de una carpeta `utils/` con el nombre `__init__.py`, es decir, `utils/__init__.py`. Lo mismo aplica a los módulos `html.py`, `sass.py` y `uglifyjs.py`, que deben estar en esa carpeta.

## Uso

### 1. Crear el archivo de configuración

Copia `config_json.dist` a `config.json` en el directorio de trabajo de tu proyecto y ajústalo:

```json
{
    "templates": [
        ["./src/tpl/template.txt", "./compiled.txt"]
    ],
    "scope": "mecon",
    "compressors": {
        "js": [{
            "sources": ["./src/js"],
            "dest": "./dist/js",
            "prefix": "",
            "suffix": "js"
        }],
        "html": [{
            "sources": ["./src/html"],
            "dest": "./dist/html",
            "prefix": "",
            "suffix": "html"
        }],
        "scss": [{
            "sources": ["./src/scss"],
            "dest": "./dist/css",
            "prefix": "",
            "suffix": "css"
        }]
    }
}
```

| Campo | Descripción |
|---|---|
| `templates` | Lista de pares `[origen, destino]`. `origen` es la plantilla y `destino` el archivo generado. |
| `scope` | Texto que forma parte del identificador único `$id` disponible en las plantillas. |
| `compressors.js` / `html` / `scss` | Listas de configuraciones con las claves `sources` (carpetas de origen), `dest` (carpeta de destino comprimida), `prefix` y `suffix`. |

Las claves de sustitución se forman como `prefix_nombre_suffix`, omitiendo los campos vacíos. Por ejemplo, `src/js/menu.js` con `suffix: "js"` produce la clave `menu_js`. Los caracteres que no son letras ni números se reemplazan por `_`.

### 2. Escribir la plantilla

En el archivo de plantilla, usa `$clave` (o `${clave}`) para insertar el contenido de un archivo comprimido:

```html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Mi proyecto</title>
    <style>$scss_css</style>
</head>
<body>
    $html_html
    <script>$menu_js</script>
    <!-- id: $id -->
</body>
</html>
```

La clave `$id` se genera automáticamente con el formato `scope__hash`, donde el hash procede del nombre de la carpeta actual.

### 3. Ejecutar

Desde la raíz del proyecto, con `config.json` en el directorio de trabajo:

```bash
generator
```

O bien indicando otra ruta de configuración:

```bash
generator -c ruta/a/config.json
```

También puede ejecutarse directamente como módulo:

```bash
python -m generator -c config.json
```

### Resultado esperado

Con la configuración anterior, el programa:

- Escribe los archivos minificados en `./dist/js`, `./dist/html` y `./dist/css`.
- Genera `./compiled.txt` a partir de `./src/tpl/template.txt`.

## Solución de problemas

| Mensaje | Causa probable |
|---|---|
| `Error: The command 'sass' was not found` | La herramienta no está instalada o no está en el `PATH`. |
| `Error al leer el archivo de configuración` | `config.json` no existe o no es JSON válido. |
| `La clave de sustitución ... no se encontró` | La plantilla usa un `$clave` que no corresponde a ningún archivo. Revisa `prefix`, `suffix` y el nombre del archivo. |
| `Error al leer '...'` | Archivo inexistente o no codificado en UTF-8. |

Las carpetas de `sources` que no existen se omiten sin error.

## Licencia

Distribuido bajo licencia MIT. Consulta el archivo `LICENCE` para más detalles.

## Autor

Agustín Bouillet · [agustin.bouillet@gmail.com](mailto:agustin.bouillet@gmail.com)