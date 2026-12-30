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


def name_replace(value: str) -> str:
    """Sustituye los caracteres que no son alfanuméricos por guiones bajos.

    Args:
        value (str): texto original.

    Returns:
        str: texto con solo letras, números y guiones bajos.
    """
    return re.sub(r'[^a-zA-Z0-9]', '_', value)


def uglifyjs(entries):
    """Comprime un listado de archivos js.

    Args:
        entries (list): listado de pares [origen, destino].
    """
    for entry in entries:
        run_uglifyjs(entry)


def sass(entries):
    """Compila un listado de archivos scss.

    Args:
        entries (list): listado de pares [origen, destino].
    """
    for entry in entries:
        run_sass(entry)


def html(entries):
    """Comprime un listado de archivos html.

    Args:
        entries (list): listado de pares [origen, destino].
    """
    for entry in entries:
        run_html(entry)


def nombre_destino(p: Path) -> Path:
    """Devuelve la ruta de destino: los .scss pasan a .css, el resto no cambia.

    Args:
        p (Path): archivo de origen.

    Returns:
        Path: archivo de destino con la extensión final.
    """
    if p.suffix.lower() == '.scss':
        return p.with_suffix('.css')
    return p


def directory_files(configs, extension=None):
    """Recorre las carpetas de configuración y lista sus archivos.

    Args:
        configs (list): configuraciones con las claves 'sources', 'dest',
            'prefix' y 'suffix'.
        extension (str, optional): extensión a filtrar, con o sin punto.

    Returns:
        dict: con las claves
            'archivos': nombres de archivo por carpeta,
            'group': pares [origen, destino] para compresión,
            'files': pares [destino, clave] para la plantilla.

    Raises:
        ValueError: si alguna configuración no tiene la clave 'dest'.
    """
    if extension:
        extension = extension.lstrip('.')
        patron = f"*.{extension}"
    else:
        patron = "*"

    archivos = []
    group = []
    files = []

    for item in configs:
        # Datos compartidos por todas las carpetas del item
        dest_str = item.get('dest')
        if not dest_str:
            raise ValueError(
                f"Falta la clave 'dest' en la configuración: {item}")

        dest = Path(dest_str)
        prefix = item.get('prefix')
        suffix = item.get('suffix')

        for origen in item.get('sources', []):
            carpeta = Path(origen)

            # Ignora rutas que no existen o no son carpetas
            if not carpeta.is_dir():
                continue

            # Una sola lectura del directorio por carpeta
            archivos_carpeta = [p for p in carpeta.glob(patron) if p.is_file()]

            # Par (origen, nombre de destino) calculado una sola vez por archivo
            pares = [(p, nombre_destino(p)) for p in archivos_carpeta]

            # Clave: prefix_nombre_suffix, omitiendo los vacíos
            files.append([
                [
                    f'{dest}/{destino.name}',
                    '_'.join(x for x in (prefix, name_replace(p.stem), suffix) if x),
                ]
                for p, destino in pares
            ])

            group.append([
                [f'{carpeta}/{p.name}', f'{dest}/{destino.name}']
                for p, destino in pares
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
    # Carga la configuración; si falla, no se continúa
    try:
        with open(config_path, 'r', encoding='utf-8') as conf_file:
            config = json.load(conf_file)
    except (OSError, json.JSONDecodeError) as e:
        print(
            f"Error al leer el archivo de configuración: {e}", 
            file=sys.stderr
        )
        return

    # Claves obligatorias del JSON; un mensaje claro si falta alguna
    try:
        compressors = config['compressors']
        scope = config['scope']
        templates = config['templates']
        files_js = directory_files(compressors['js'], 'js')
        files_scss = directory_files(compressors['scss'], 'scss')
        files_html = directory_files(compressors['html'], 'html')
    except KeyError as e:
        print(
            f"Error: falta la clave {e} en el archivo de configuración.",
            file=sys.stderr)
        return
    except ValueError as e:
        print(f"Error en la configuración: {e}", file=sys.stderr)
        return

    # Compresión de los archivos fuente
    uglifyjs(files_js['group'])
    sass(files_scss['group'])
    html(files_html['group'])

    files = list(
        chain(files_js['files'], files_scss['files'], files_html['files']))

    # Datos de sustitución: id único por scope y carpeta actual
    current_dir_name = Path.cwd().name
    data = {'id': f'{scope}__{hash_sha256(current_dir_name)[-20:]}'}
    data.update(config.get('data', {}))

    # Carga el contenido de cada archivo con su clave
    for origen, clave in files:
        if (content := read_text(origen)) is not None:
            data[clave] = content

    # Genera cada plantilla y la escribe en su destino
    for origen, destino in templates:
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