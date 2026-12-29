import hashlib
import json
import re
import sys
from itertools import chain
from pathlib import Path
from string import Template

from generator.utils import run_html, run_sass, run_uglifyjs


def hash_sha256(input_string: str) -> str:
    """Genera un hash SHA-256 para una cadena de texto.

    Args:
        input_string (str): texto a procesar.

    Returns:
        str: hash hexadecimal de 64 caracteres.
    """
    return hashlib.sha256(input_string.encode('utf-8')).hexdigest()


def uglifyjs(entries):
    """Comprime un listado de archivos js.

    Args:
        entries (list): listado de pares [master, comprimido].
    """
    for entry in entries:
        run_uglifyjs(entry)


def sass(entries):
    """Compila un listado de archivos scss.

    Args:
        entries (list): listado de pares [master, comprimido].
    """
    for entry in entries:
        run_sass(entry)


def name_replace(value):
    return re.sub(r'[^a-zA-Z0-9]', '_', value)


def html(entries):
    """Comprime un listado de archivos html.

    Args:
        entries (list): listado de pares [master, comprimido].
    """
    for entry in entries:
        run_html(entry)


def directory_files(path, extension=None):
    """Recorre las carpetas de configuración y lista sus archivos.

    Args:
        path (list): configuraciones con las claves 'sources', 'dest',
            'prefix' y 'suffix'.
        extension (str, optional): extensión a filtrar, con o sin punto.

    Returns:
        dict: con las claves
            'archivos': nombres de archivo por carpeta,
            'group': pares [origen, destino] para compresión,
            'files': pares [destino, clave] para la plantilla.
    """
    if extension:
        extension = extension.lstrip('.')
        patron = f"*.{extension}"
    else:
        patron = "*"

    archivos = []
    group = []
    files = []

    for item in path:
        # Datos compartidos por todas las carpetas del item
        dest = Path(item.get('dest'))
        prefix = item.get('prefix')
        suffix = item.get('suffix')

        for origen in item.get('sources', []):
            carpeta = Path(origen)

            # Ignora rutas que no existen o no son carpetas
            if not carpeta.is_dir():
                continue

            # Una sola lectura del directorio por carpeta
            archivos_carpeta = [
                p for p in carpeta.glob(patron) if p.is_file()
            ]

            # Clave: prefix_nombre_suffix, omitiendo los vacíos
            files.append([
                [
                    f'{dest}/{p.name}',
                    '_'.join(x for x in (prefix, name_replace(p.stem), suffix) if x),
                ]
                for p in archivos_carpeta
            ])

            group.append([
                [f'{carpeta}/{p.name}', f'{dest}/{p.name}']
                for p in archivos_carpeta
            ])

            archivos.append([p.name for p in archivos_carpeta])

    return {
        'archivos': archivos,
        'group': list(chain.from_iterable(group)),
        'files': list(chain.from_iterable(files)),
    }


def read_text(path):
    """Lee un archivo de texto en UTF-8.

    Args:
        path (str): ruta del archivo.

    Returns:
        str | None: contenido del archivo o None si ocurre un error.
    """
    try:
        return Path(path).read_text(encoding='utf-8')
    except (OSError, ValueError) as e:
        print(f"Error al leer '{path}': {e}", file=sys.stderr)
        return None


def process_template(config_path='./config.json'):
    """Procesa las plantillas indicadas en un archivo de configuración.

    Comprime los archivos js, scss y html, carga su contenido y genera
    cada plantilla sustituyendo los marcadores por dicho contenido.

    Args:
        config_path (str): ruta del archivo de configuración JSON.
    """
    print('___entra____')
    # Carga la configuración; si falla, no se continúa
    try:
        with open(config_path, 'r', encoding='utf-8') as conf_file:
            config = json.load(conf_file)
    except (OSError, json.JSONDecodeError) as e:
        print(
            f"Error al leer el archivo de configuración: {e}",
            file=sys.stderr)
        return

    compressors = config['compressors']

    files_js = directory_files(compressors['js'], 'js')
    files_scss = directory_files(compressors['scss'], 'scss')
    files_html = directory_files(compressors['html'], 'html')

    # Compresión de los archivos fuente
    uglifyjs(files_js['group'])
    sass(files_scss['group'])
    html(files_html['group'])

    files = list(chain(files_js['files'], files_scss['files'], files_html['files']))

    # Datos de sustitución: id único por scope y carpeta actual
    current_dir_name = Path.cwd().name
    data = {'id': f'{config["scope"]}__{hash_sha256(current_dir_name)[-20:]}'}

    # Carga el contenido de cada archivo con su clave
    for origen, clave in files:
        if (content := read_text(origen)) is not None:
            data[clave] = content

    # Genera cada plantilla y la escribe en su destino
    for origen, destino in config['templates']:
        template_content = read_text(origen)
        if template_content is None:
            continue

        try:
            result = Template(template_content).substitute(data)
            Path(destino).write_text(result, encoding='utf-8')
            print(f"Archivo generado exitosamente en '{destino}'")

        except KeyError as e:
            print(
                f"Error: La clave de sustitución {e} no se encontró "
                "en los archivos de entrada.",
                file=sys.stderr)
        except (OSError, ValueError) as e:
            print(f"Error al generar '{destino}': {e}", file=sys.stderr)


if __name__ == "__main__":
    process_template('./config.json')