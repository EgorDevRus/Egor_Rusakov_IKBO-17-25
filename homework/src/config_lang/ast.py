"""Узлы абстрактного синтаксического дерева конфигурации."""

from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True)
class Number:
    """Числовой литерал языка."""

    value: float
    line: int
    column: int


@dataclass(frozen=True)
class String:
    """Строковый литерал языка без обрамляющих кавычек."""

    value: str
    line: int
    column: int


@dataclass(frozen=True)
class Array:
    """Массив значений, в том числе вложенный."""

    items: tuple["Value", ...]
    line: int
    column: int


@dataclass(frozen=True)
class ExprToken:
    """Один элемент постфиксного выражения."""

    kind: str
    value: str
    line: int
    column: int


@dataclass(frozen=True)
class Expression:
    """Постфиксное константное выражение."""

    tokens: tuple[ExprToken, ...]
    line: int
    column: int


Value: TypeAlias = Number | String | Array | Expression
JsonValue: TypeAlias = float | str | list["JsonValue"]


@dataclass(frozen=True)
class Declaration:
    """Объявление константы на этапе трансляции."""

    name: str
    value: Value
    line: int
    column: int
