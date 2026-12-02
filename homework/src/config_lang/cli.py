"""Командный интерфейс транслятора конфигураций."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__, translate
from .ast import JsonValue
from .errors import ConfigError

JSON_INDENT = 2
EXIT_OK = 0
EXIT_ERROR = 1


def build_arg_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="config-lang",
        description=(
            "Читает конфигурацию на учебном языке из стандартного ввода "
            "и записывает результат в JSON-файл."
        ),
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        metavar="PATH",
        help="путь к выходному JSON-файлу",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Выполняет трансляцию и возвращает код завершения процесса."""
    arguments = build_arg_parser().parse_args(argv)
    source = _read_source()
    if source is None:
        return EXIT_ERROR
    try:
        config = translate(source)
    except ConfigError as error:
        print(error, file=sys.stderr)
        return EXIT_ERROR
    try:
        _write_json(Path(arguments.output), config)
    except OSError as error:
        print(
            f"Ошибка записи файла '{arguments.output}': {error}",
            file=sys.stderr,
        )
        return EXIT_ERROR
    return EXIT_OK


def _read_source() -> str | None:
    """Читает стандартный ввод как текст UTF-8 или сообщает об ошибке."""
    try:
        return sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError:
        print(
            "Ошибка: входные данные должны быть в кодировке UTF-8",
            file=sys.stderr,
        )
        return None


def _write_json(path: Path, config: dict[str, JsonValue]) -> None:
    """Записывает словарь в файл в формате JSON с отступами."""
    text = json.dumps(
        config,
        ensure_ascii=False,
        indent=JSON_INDENT,
        allow_nan=False,
    )
    path.write_text(f"{text}\n", encoding="utf-8")
