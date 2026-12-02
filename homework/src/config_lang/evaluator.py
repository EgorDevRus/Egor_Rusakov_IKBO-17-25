"""Вычисление констант и постфиксных выражений во время трансляции."""

import math

from .ast import (
    Array,
    Declaration,
    Expression,
    ExprToken,
    JsonValue,
    Number,
    String,
    Value,
)
from .errors import EvaluationError

BINARY_ARITY = 2
RESULT_ARITY = 1
ZERO = 0.0


def evaluate(declarations: list[Declaration]) -> dict[str, JsonValue]:
    """Последовательно вычисляет объявления и возвращает их значения.

    :param declarations: объявления в порядке появления в программе.
    :raises EvaluationError: при повторном объявлении, обращении к
        неизвестной константе или ошибке в выражении.
    """
    values: dict[str, JsonValue] = {}
    for declaration in declarations:
        if declaration.name in values:
            raise EvaluationError(
                f"константа '{declaration.name}' уже объявлена",
                line=declaration.line,
                column=declaration.column,
            )
        values[declaration.name] = _evaluate_value(
            declaration.value,
            values,
        )
    return values


def _evaluate_value(
    value: Value,
    values: dict[str, JsonValue],
) -> JsonValue:
    """Вычисляет значение с учётом уже объявленных констант."""
    if isinstance(value, Number):
        if not math.isfinite(value.value):
            raise EvaluationError(
                "число вне допустимого диапазона",
                line=value.line,
                column=value.column,
            )
        return value.value
    if isinstance(value, String):
        return value.value
    if isinstance(value, Array):
        return [_evaluate_value(item, values) for item in value.items]
    if isinstance(value, Expression):
        return _evaluate_expression(value, values)
    raise EvaluationError("неизвестный вид значения")


def _evaluate_expression(
    expression: Expression,
    values: dict[str, JsonValue],
) -> float:
    """Вычисляет постфиксное выражение с помощью стека операндов."""
    stack: list[float] = []
    for token in expression.tokens:
        if token.kind == "number":
            stack.append(_read_number(token))
        elif token.kind == "name":
            stack.append(_read_constant(token, values))
        else:
            _apply_operator(token, stack)
    if len(stack) < RESULT_ARITY:
        raise EvaluationError(
            "пустое выражение",
            line=expression.line,
            column=expression.column,
        )
    if len(stack) > RESULT_ARITY:
        extra = len(stack) - RESULT_ARITY
        raise EvaluationError(
            f"лишние операнды в выражении: {extra}",
            line=expression.line,
            column=expression.column,
        )
    return stack[0]


def _read_number(token: ExprToken) -> float:
    """Преобразует числовой токен выражения в число."""
    value = float(token.value)
    if not math.isfinite(value):
        raise EvaluationError(
            "число вне допустимого диапазона",
            line=token.line,
            column=token.column,
        )
    return value


def _read_constant(
    token: ExprToken,
    values: dict[str, JsonValue],
) -> float:
    """Возвращает числовое значение константы из выражения."""
    if token.value not in values:
        raise EvaluationError(
            f"константа '{token.value}' не объявлена",
            line=token.line,
            column=token.column,
        )
    value = values[token.value]
    if not isinstance(value, float):
        raise EvaluationError(
            f"константа '{token.value}' не является числом",
            line=token.line,
            column=token.column,
        )
    return value


def _apply_operator(token: ExprToken, stack: list[float]) -> None:
    """Применяет операцию к двум верхним операндам стека."""
    if len(stack) < BINARY_ARITY:
        raise EvaluationError(
            f"для операции '{token.value}' не хватает операндов",
            line=token.line,
            column=token.column,
        )
    right = stack.pop()
    left = stack.pop()
    result = _calculate(token, left, right)
    if not math.isfinite(result):
        raise EvaluationError(
            "результат выражения вне допустимого диапазона",
            line=token.line,
            column=token.column,
        )
    stack.append(result)


def _calculate(token: ExprToken, left: float, right: float) -> float:
    """Вычисляет результат одной операции."""
    if token.kind == "plus":
        return left + right
    if token.kind == "minus":
        return left - right
    if token.kind == "mod":
        return _modulo(token, left, right)
    raise EvaluationError(
        f"неизвестная операция '{token.value}'",
        line=token.line,
        column=token.column,
    )


def _modulo(token: ExprToken, left: float, right: float) -> float:
    """Возвращает остаток от деления, проверяя делитель на ноль."""
    if right == ZERO:
        raise EvaluationError(
            "деление по модулю на ноль",
            line=token.line,
            column=token.column,
        )
    return math.fmod(left, right)
