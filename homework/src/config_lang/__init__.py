"""Инструмент трансляции учебного конфигурационного языка в JSON."""

from .ast import JsonValue
from .errors import ConfigError, ConfigSyntaxError, EvaluationError
from .evaluator import evaluate
from .parser import parse

__version__ = "1.0.0"

__all__ = [
    "ConfigError",
    "ConfigSyntaxError",
    "EvaluationError",
    "JsonValue",
    "__version__",
    "evaluate",
    "parse",
    "translate",
]


def translate(source: str) -> dict[str, JsonValue]:
    """Преобразует текст конфигурации в JSON-совместимый словарь.

    :param source: исходный текст на учебном конфигурационном языке.
    :raises ConfigError: при синтаксической или вычислительной ошибке.
    """
    return evaluate(parse(source))
