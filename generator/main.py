import hashlib
import json
import re
import sys
from itertools import chain
from pathlib import Path
from string import Template

from generator.utils import run_html, run_sass, run_uglifyjs


EXTENSIONES_SASS = {'.scss', '.sass'}
EXTENSIONES_VALIDAS = {'js', 'scss', 'sass', 'html'}
CLAVES_COMPRESSORS = ('js', 'scss', 'html')


class ConfigError(Exception):
    """Error en el contenido del archivo de configuración."""


def hash_sha256(input_string: str) -> str:
    """Genera un hash SHA-256 para una cadena de texto.

    Args:
        input_string (str): texto a procesar.

    Returns:
        str: hash hexadecimal de 64 caracteres.

    Raises:
        TypeError: si el argumento no es una cadena.
    """
    if not isinstance(input_string, str):
        raise TypeError(
            f"Se esperaba una cadena, se recibió {type(input_string).__name__}")
    return hashlib.sha256(input_string.encode('utf-8')).hexdigest()


def name_replace(value: str) -> str:
    """Sustituye los caracteres que no son alfanuméricos por guiones bajos.

    Args:
        value (str): texto original.

    Returns:
        str: texto con solo letras, números y guiones bajos.

    Raises:
        TypeError: si el argumento no es una cadena.
    """
    if not isinstance(value, str):
        raise TypeError(
            f"Se esperaba una cadena, se recibió {type(value).__name__}")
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


def es_parcial_sass(p: Path) -> bool:
    """Indica si el archivo es un parcial de Sass (nombre que empieza con '_').

    Args:
        p (Path): archivo a comprobar.

    Returns:
        bool: True si es un parcial .scss o .sass.
    """
    return p.name.startswith('_') and p.suffix.lower() in EXTENSIONES_SASS


def validar_extension(extension):
    """Valida y normaliza una extensión.

    Args:
        extension (str | None): extensión con o sin punto.

    Returns:
        str | None: extensión normalizada, o None si no se indicó.

    Raises:
        ValueError: si la extensión no está entre las admitidas.
    """
    if not extension:
        return None
    if not isinstance(extension, str):
        raise ValueError(f"La extensión debe ser texto: {extension!r}")
    limpia = extension.lstrip('.').lower()
    if limpia not in EXTENSIONES_VALIDAS:
        raise ValueError(
            f"Extensión no admitida: '{extension}'. "
            f"Valores válidos: {sorted(EXTENSIONES_VALIDAS)}")
    return limpia


def directory_files(configs, extension=None):
    """Recorre las carpetas de configuración y lista sus archivos.

    Los parciales de Sass (archivos `_*.scss` o `_*.sass`) se omiten.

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
        ConfigError: si la configuración no es una lista de objetos válidos.
        ValueError: si alguna configuración no tiene la clave 'dest',
            o la extensión no es válida.
    """
    if not isinstance(configs, list):
        raise ConfigError(
            f"Se esperaba una lista de configuraciones, "
            f"se recibió {type(configs).__name__}")

    extension = validar_extension(extension)
    patron = f"*.{extension}" if extension else "*"

    archivos = []
    group = []
    files = []

    for item in configs:
        if not isinstance(item, dict):
            raise ConfigError(
                f"Cada configuración debe ser un objeto: {item!r}")

        dest_str = item.get('dest')
        if not dest_str or not isinstance(dest_str, str):
            raise ValueError(
                f"Falta la clave 'dest' en la configuración: {item}")

        dest = Path(dest_str)
        prefix = item.get('prefix')
        suffix = item.get('suffix')

        sources = item.get('sources', [])
        if not isinstance(sources, list):
            raise ConfigError(
                f"'sources' debe ser una lista en la configuración: {item}")

        for origen in sources:
            carpeta = Path(origen)

            if not carpeta.is_dir():
                print(
                    f"Aviso: la carpeta '{origen}' no existe o no es "
                    "un directorio; se omite.",
                    file=sys.stderr)
                continue

            # Una sola lectura del directorio por carpeta, omitiendo parciales
            archivos_carpeta = sorted(
                p for p in carpeta.glob(patron)
                if p.is_file() and not es_parcial_sass(p)
            )

            pares = [(p, nombre_destino(p)) for p in archivos_carpeta]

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


def verificar_claves_duplicadas(files):
    """Comprueba que no haya dos archivos con la misma clave de sustitución.

    Args:
        files (list): pares [destino, clave].

    Raises:
        ValueError: si una clave aparece más de una vez.
    """
    vistas = {}
    for origen, clave in files:
        if clave in vistas:
            raise ValueError(
                f"Clave de sustitución duplicada '{clave}': "
                f"'{vistas[clave]}' y '{origen}'")
        vistas[clave] = origen


def read_text(path):
    """Lee un archivo de texto en UTF-8.

    Args:
        path (str): ruta del archivo.

    Returns:
        str | None: contenido del archivo o None si ocurre un error.
    """
    ruta = Path(path)
    if not ruta.is_file():
        print(f"Error: el archivo '{path}' no existe.", file=sys.stderr)
        return None
    try:
        return ruta.read_text(encoding='utf-8')
    except (OSError, ValueError) as e:
        print(f"Error al leer '{path}': {e}", file=sys.stderr)
        return None


def cargar_configuracion(config_path):
    """Carga y valida el archivo de configuración JSON.

    Args:
        config_path (str): ruta del archivo de configuración.

    Returns:
        dict | None: configuración cargada o None si no es válida.
    """
    if not Path(config_path).is_file():
        print(
            f"Error: no existe el archivo de configuración '{config_path}'.",
            file=sys.stderr)
        return None

    try:
        with open(config_path, 'r', encoding='utf-8') as conf_file:
            config = json.load(conf_file)
    except (OSError, json.JSONDecodeError) as e:
        print(
            f"Error al leer el archivo de configuración: {e}",
            file=sys.stderr)
        return None

    if not isinstance(config, dict):
        print(
            "Error: el archivo de configuración debe contener un objeto JSON.",
            file=sys.stderr)
        return None

    return config


def process_template(config_path='./config.json'):
    """Procesa las plantillas indicadas en un archivo de configuración.

    Comprime los archivos js, scss y html, carga su contenido y genera
    cada plantilla sustituyendo los marcadores por dicho contenido.

    Args:
        config_path (str): ruta del archivo de configuración JSON.
    """
    config = cargar_configuracion(config_path)
    if config is None:
        return

    try:
        compressors = config['compressors']
        scope = config['scope']
        templates = config['templates']
    except KeyError as e:
        print(
            f"Error: falta la clave {e} en el archivo de configuración.",
            file=sys.stderr)
        return

    if not isinstance(scope, str) or not scope.strip():
        print("Error: 'scope' debe ser un texto no vacío.", file=sys.stderr)
        return

    if not isinstance(templates, list) or not all(
            isinstance(t, (list, tuple)) and len(t) == 2 for t in templates):
        print(
            "Error: 'templates' debe ser una lista de pares [origen, destino].",
            file=sys.stderr)
        return

    if not isinstance(compressors, dict):
        print("Error: 'compressors' debe ser un objeto.", file=sys.stderr)
        return

    try:
        files_js = directory_files(compressors['js'], 'js')
        files_scss = directory_files(compressors['scss'], 'scss')
        files_html = directory_files(compressors['html'], 'html')
    except KeyError as e:
        print(
            f"Error: falta la clave {e} en 'compressors'.",
            file=sys.stderr)
        return
    except (ConfigError, ValueError) as e:
        print(f"Error en la configuración: {e}", file=sys.stderr)
        return

    # Compresión de los archivos fuente
    uglifyjs(files_js['group'])
    sass(files_scss['group'])
    html(files_html['group'])

    files = list(
        chain(files_js['files'], files_scss['files'], files_html['files']))

    try:
        verificar_claves_duplicadas(files)
    except ValueError as e:
        print(f"Error en la configuración: {e}", file=sys.stderr)
        return

    # Datos de sustitución: id único por scope y carpeta actual
    current_dir_name = Path.cwd().name
    data = {'id': f'{scope}__{hash_sha256(current_dir_name)[-20:]}'}
    extra = config.get('data', {})
    if not isinstance(extra, dict):
        print("Error: 'data' debe ser un objeto.", file=sys.stderr)
        return
    data.update(extra)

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
            Path(destino).parent.mkdir(parents=True, exist_ok=True)
            Path(destino).write_text(result, encoding='utf-8')
            print(f"Archivo generado exitosamente en '{destino}'")

        except KeyError as e:
            print(
                f"Error: La clave de sustitución {e} no se encontró "
                "en los archivos de entrada.",
                file=sys.stderr)
        except ValueError as e:
            print(f"Error en la plantilla '{origen}': {e}", file=sys.stderr)
        except OSError as e:
            print(f"Error al generar '{destino}': {e}", file=sys.stderr)


if __name__ == "__main__":
    process_template('./config.json')