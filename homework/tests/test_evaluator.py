"""Тесты вычисления констант и постфиксных выражений."""

import unittest

import tests.support  # noqa: F401

from config_lang import translate
from config_lang.errors import EvaluationError


class EvaluationTest(unittest.TestCase):
    """Проверяет допустимые вычисления."""

    def test_addition(self) -> None:
        """Операция сложения вычисляет сумму двух чисел."""
        self.assertEqual(translate("set x = {1.0 2.5 +};"), {"x": 3.5})

    def test_subtraction(self) -> None:
        """Операция вычитания вычисляет разность двух чисел."""
        self.assertEqual(translate("set x = {5.0 2.5 -};"), {"x": 2.5})

    def test_modulo(self) -> None:
        """Функция mod возвращает остаток от деления."""
        self.assertEqual(translate("set x = {5.5 2.0 mod};"), {"x": 1.5})

    def test_modulo_with_parentheses(self) -> None:
        """Функция mod допускает запись с пустыми скобками."""
        self.assertEqual(translate("set x = {5.5 2.0 mod()};"), {"x": 1.5})

    def test_modulo_with_negative_value(self) -> None:
        """Остаток сохраняет знак делимого, как math.fmod."""
        source = "set x = {0.0 5.0 - 2.0 mod};"
        self.assertEqual(translate(source), {"x": -1.0})

    def test_postfix_order(self) -> None:
        """Порядок операций определяется порядком постфиксной записи."""
        source = "set x = {10.0 3.0 2.0 - -};"
        self.assertEqual(translate(source), {"x": 9.0})

    def test_nested_expression(self) -> None:
        """Выражение может содержать цепочку операций."""
        source = "set x = {1.0 2.0 + 3.0 + 4.0 -};"
        self.assertEqual(translate(source), {"x": 2.0})

    def test_constant_in_expression(self) -> None:
        """Выражение использует ранее объявленные константы."""
        source = (
            "set base = 2.0;"
            "set step = 0.5;"
            "set result = {base step + base +};"
        )
        self.assertEqual(
            translate(source),
            {"base": 2.0, "step": 0.5, "result": 4.5},
        )

    def test_expression_inside_array(self) -> None:
        """Результат выражения может быть элементом массива."""
        source = "set base = 4.0; set x = <<1.0, {base 2.0 +}>>;"
        self.assertEqual(
            translate(source),
            {"base": 4.0, "x": [1.0, 6.0]},
        )

    def test_array_holds_different_values(self) -> None:
        """Массив может содержать числа, строки и другие массивы."""
        source = "set x = <<1.0, 'one', <<2.0>>>>;"
        self.assertEqual(
            translate(source),
            {"x": [1.0, "one", [2.0]]},
        )

    def test_names_are_case_sensitive(self) -> None:
        """Имена различаются регистром букв."""
        source = "set Value = 1.0; set value = 2.0;"
        self.assertEqual(
            translate(source),
            {"Value": 1.0, "value": 2.0},
        )

    def test_negative_result(self) -> None:
        """Результат вычитания может быть отрицательным."""
        self.assertEqual(translate("set x = {1.0 2.0 -};"), {"x": -1.0})

    def test_declaration_order_is_preserved(self) -> None:
        """Порядок ключей в результате совпадает с порядком объявлений."""
        source = "set z = 1.0; set a = 2.0; set m = 3.0;"
        self.assertEqual(
            list(translate(source)),
            ["z", "a", "m"],
        )


class EvaluationErrorTest(unittest.TestCase):
    """Проверяет ошибки этапа вычисления."""

    def assert_evaluation_error(self, source: str, fragment: str) -> None:
        """Проверяет тип ошибки и наличие фрагмента в сообщении."""
        with self.assertRaises(EvaluationError) as context:
            translate(source)
        self.assertIn(fragment, str(context.exception))

    def test_duplicate_declaration(self) -> None:
        """Повторное объявление константы запрещено."""
        self.assert_evaluation_error(
            "set x = 1.0; set x = 2.0;",
            "уже объявлена",
        )

    def test_undefined_constant(self) -> None:
        """Нельзя обращаться к неизвестной константе."""
        self.assert_evaluation_error(
            "set x = {missing 1.0 +};",
            "не объявлена",
        )

    def test_forward_reference(self) -> None:
        """Константа должна быть объявлена до использования."""
        self.assert_evaluation_error(
            "set x = {later}; set later = 1.0;",
            "не объявлена",
        )

    def test_non_numeric_constant(self) -> None:
        """Строковая константа не может быть операндом выражения."""
        self.assert_evaluation_error(
            "set text = 'abc'; set x = {text 1.0 +};",
            "не является числом",
        )

    def test_empty_expression(self) -> None:
        """Пустое выражение не даёт значения."""
        self.assert_evaluation_error("set x = {};", "пустое выражение")

    def test_extra_operands(self) -> None:
        """В выражении не должно оставаться лишних операндов."""
        self.assert_evaluation_error(
            "set x = {1.0 2.0};",
            "лишние операнды",
        )

    def test_missing_operand(self) -> None:
        """Операции требуется два операнда."""
        self.assert_evaluation_error(
            "set x = {1.0 +};",
            "не хватает операндов",
        )

    def test_modulo_by_zero(self) -> None:
        """Деление по модулю на ноль недопустимо."""
        self.assert_evaluation_error(
            "set x = {1.0 0.0 mod};",
            "деление по модулю на ноль",
        )

    def test_duplicate_after_expression(self) -> None:
        """Повторное объявление обнаруживается и после вычислений."""
        source = "set x = {1.0 1.0 +}; set x = 3.0;"
        self.assert_evaluation_error(source, "уже объявлена")

    def test_number_out_of_range(self) -> None:
        """Слишком большое число не попадает в JSON-представление."""
        source = "set x = " + "9" * 400 + ".0;"
        self.assert_evaluation_error(source, "вне допустимого диапазона")

    def test_error_position(self) -> None:
        """Сообщение об ошибке указывает строку и колонку."""
        with self.assertRaises(EvaluationError) as context:
            translate("set x = {\n  missing\n  +};\n")
        error = context.exception
        self.assertEqual((error.line, error.column), (2, 3))
