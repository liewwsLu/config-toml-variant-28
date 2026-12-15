"""Командная строка конвертера."""

import argparse
from pathlib import Path
import sys

from .translator import ConfigError, translate


def main(argv=None):
    """Читает входной файл и сохраняет результат перевода."""
    parser = argparse.ArgumentParser(description="Конвертер в TOML")
    parser.add_argument("-i", "--input", type=Path, required=True,
                        help="входной файл на учебном языке")
    parser.add_argument("-o", "--output", type=Path, required=True,
                        help="выходной файл TOML")
    args = parser.parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        result = translate(source)
        args.output.write_text(result, encoding="utf-8")
    except ConfigError as error:
        print(f"{args.input}:{error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as error:
        print(f"Ошибка файла: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
