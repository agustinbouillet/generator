import argparse
from generator.main import process_template


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="generator",
        description="Genera plantillas a partir de un config.json.",
    )
    parser.add_argument(
        "-c",
        "--config",
        default="./config.json",
        help="Ruta al archivo de configuración JSON (por defecto: ./config.json).",
    )
    args = parser.parse_args(argv)

    try:
        process_template(args.config)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1
    return 0