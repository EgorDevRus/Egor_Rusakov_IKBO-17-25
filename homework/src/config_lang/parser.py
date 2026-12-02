"""Построение AST по грамматике с помощью генератора парсеров Lark."""

from functools import lru_cache
from importlib.resources import files
from typing import Any

from lark import Lark, Token, Transformer
from lark.exceptions import (
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedInput,
    UnexpectedToken,
    VisitError,
)

from .ast import (
    Array,
    Declaration,
    Expression,
    ExprToken,
    Number,
    String,
)
from .errors import ConfigSyntaxError

GRAMMAR_FILE = "grammar.lark"

TOKEN_LABELS = {
    "$END": "конец файла",
    "SET": "set",
    "MOD": "mod",
    "NAME": "имя",
    "NUMBER": "число",
    "STRING": "строка",
    "ASSIGN": "=",
    "SEMICOLON": ";",
    "COMMA": ",",
    "ARRAY_OPEN": "<<",
    "ARRAY_CLOSE": ">>",
    "LBRACE": "{",
    "RBRACE": "}",
    "LPAREN": "(",
    "RPAREN": ")",
    "PLUS": "+",
    "MINUS": "-",
}

TOKEN_KINDS = {
    "NUMBER": "number",
    "NAME": "name",
    "PLUS": "plus",
    "MINUS": "minus",
    "MOD": "mod",
}

EXPECTED_LIMIT = 6


@lru_cache(maxsize=1)
def _parser() -> Lark:
    """Создаёт LALR-парсер и кэширует его между вызовами."""
    grammar = files(__package__).joinpath(GRAMMAR_FILE).read_text(
        encoding="utf-8"
    )
    return Lark(
        grammar,
        parser="lalr",
        start="start",
        maybe_placeholders=False,
    )


def parse(source: str) -> list[Declaration]:
    """Разбирает исходный текст и возвращает объявления констант.

    :param source: текст конфигурации на учебном языке.
    :raises ConfigSyntaxError: если текст не соответствует грамматике.
    """
    try:
        tree = _parser().parse(source)
    except UnexpectedInput as error:
        raise _syntax_error(error) from error
    try:
        return _AstBuilder().transform(tree)
    except VisitError as error:
        original = error.orig_exc
        if isinstance(original, ConfigSyntaxError):
            raise original from error
        raise


def _syntax_error(error: UnexpectedInput) -> ConfigSyntaxError:
    """Преобразует исключение Lark в понятное сообщение на русском."""
    if isinstance(error, UnexpectedCharacters):
        detail = f"недопустимый символ {error.char!r}"
    elif isinstance(error, UnexpectedEOF):
        detail = "неожиданный конец файла"
    elif isinstance(error, UnexpectedToken):
        if error.token.type == "$END":
            detail = "неожиданный конец файла"
        else:
            detail = f"неожиданный токен {str(error.token)!r}"
        expected = _expected_tokens(error.expected)
        if expected:
            detail = f"{detail}; ожидалось: {expected}"
    else:
        detail = "не удалось разобрать входные данные"
    return ConfigSyntaxError(
        f"Ошибка синтаксиса: {detail}",
        line=error.line,
        column=error.column,
    )


def _expected_tokens(expected: set[str] | None) -> str:
    """Форматирует список ожидаемых терминалов для сообщения об ошибке."""
    if not expected:
        return ""
    labels: list[str] = []
    for name in sorted(expected):
        labels.append(TOKEN_LABELS.get(name, name))
        if len(labels) == EXPECTED_LIMIT:
            labels.append("...")
            break
    return ", ".join(labels)


class _AstBuilder(Transformer):
    """Преобразует дерево разбора Lark в узлы из модуля :mod:`.ast`."""

    def start(self, items: list[Any]) -> list[Declaration]:
        """Возвращает список объявлений программы."""
        return list(items)

    def declaration(self, items: list[Any]) -> Declaration:
        """Собирает объявление константы из токенов и значения."""
        name = items[1]
        value = items[3]
        return Declaration(
            name=str(name),
            value=value,
            line=name.line,
            column=name.column,
        )

    def number(self, items: list[Token]) -> Number:
        """Преобразует числовой токен в узел :class:`.ast.Number`."""
        token = items[0]
        return Number(
            value=float(token),
            line=token.line,
            column=token.column,
        )

    def string(self, items: list[Token]) -> String:
        """Преобразует строковый токен, убирая обрамляющие кавычки."""
        token = items[0]
        return String(
            value=str(token)[1:-1],
            line=token.line,
            column=token.column,
        )

    def array(self, items: list[Any]) -> Array:
        """Собирает массив, отбрасывая токены-разделители."""
        opening = items[0]
        values = [item for item in items if _is_value(item)]
        return Array(
            items=tuple(values),
            line=opening.line,
            column=opening.column,
        )

    def expression(self, items: list[Any]) -> Expression:
        """Собирает постфиксное выражение из его элементов."""
        opening = items[0]
        tokens = [item for item in items if isinstance(item, ExprToken)]
        return Expression(
            tokens=tuple(tokens),
            line=opening.line,
            column=opening.column,
        )

    def expr_token(self, items: list[Token]) -> ExprToken:
        """Преобразует токен выражения в :class:`.ast.ExprToken`."""
        token = items[0]
        return ExprToken(
            kind=TOKEN_KINDS[token.type],
            value=str(token),
            line=token.line,
            column=token.column,
        )


def _is_value(item: Any) -> bool:
    """Проверяет, что элемент дерева является значением языка."""
    return isinstance(item, (Number, String, Array, Expression))
