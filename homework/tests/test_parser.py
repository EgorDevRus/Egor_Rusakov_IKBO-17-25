"""Тесты синтаксического анализа и построения AST."""

import unittest

import tests.support  # noqa: F401

from config_lang import translate
from config_lang.ast import Array, Expression, Number, String
from config_lang.errors import ConfigSyntaxError
from config_lang.parser import parse


class ParserTest(unittest.TestCase):
    """Проверяет допустимые конструкции языка."""

    def test_empty_program(self) -> None:
        """Пустая программа и программа из комментариев дают пустой JSON."""
        self.assertEqual(translate(""), {})
        self.assertEqual(translate(" \n--[[ комментарий ]] \n"), {})

    def test_number_forms(self) -> None:
        """Числа могут начинаться с точки и иметь ведущие нули."""
        source = "set a = .5; set b = 0.5; set c = 007.25;"
        self.assertEqual(
            translate(source),
            {"a": 0.5, "b": 0.5, "c": 7.25},
        )

    def test_string_literals(self) -> None:
        """Строки сохраняют регистр, пробелы и кириллицу."""
        source = "set a = ''; set b = 'Привет, мир';"
        self.assertEqual(
            translate(source),
            {"a": "", "b": "Привет, мир"},
        )

    def test_arrays_and_nesting(self) -> None:
        """Поддерживаются пустые, простые и вложенные массивы."""
        source = "set a = <<>>; set b = <<1.0, 'x', <<2.0>>>>;"
        self.assertEqual(
            translate(source),
            {"a": [], "b": [1.0, "x", [2.0]]},
        )

    def test_multiline_comments(self) -> None:
        """Многострочный комментарий игнорируется в любом месте."""
        source = (
            "--[[\n"
            "  описание конфигурации\n"
            "]]\n"
            "set x = --[[ перед значением ]] 1.5;\n"
            "set y = <<1.0, --[[ в массиве ]] 2.0>>;\n"
            "set z = {1.0 --[[ в выражении ]] 2.0 +};\n"
        )
        self.assertEqual(
            translate(source),
            {"x": 1.5, "y": [1.0, 2.0], "z": 3.0},
        )

    def test_comment_marker_inside_string(self) -> None:
        """Маркер комментария внутри строки остаётся частью строки."""
        source = "set x = '--[[ это не комментарий ]]';"
        self.assertEqual(translate(source), {"x": "--[[ это не комментарий ]]"})

    def test_parse_builds_ast(self) -> None:
        """Парсер возвращает типизированные узлы с позициями."""
        declarations = parse("set x = {1.0 2.0 +};")
        self.assertEqual(len(declarations), 1)
        declaration = declarations[0]
        self.assertEqual(declaration.name, "x")
        self.assertEqual((declaration.line, declaration.column), (1, 5))
        self.assertIsInstance(declaration.value, Expression)

    def test_parse_nested_values(self) -> None:
        """AST сохраняет структуру массива и типы элементов."""
        declaration = parse("set x = <<1.0, 's', <<2.0>>>>;")[0]
        self.assertIsInstance(declaration.value, Array)
        array = declaration.value
        self.assertEqual(len(array.items), 3)
        self.assertIsInstance(array.items[0], Number)
        self.assertIsInstance(array.items[1], String)
        self.assertIsInstance(array.items[2], Array)


class SyntaxErrorTest(unittest.TestCase):
    """Проверяет сообщения о синтаксических ошибках."""

    def assert_syntax_error(self, source: str, fragment: str) -> None:
        """Проверяет тип ошибки и наличие фрагмента в сообщении."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate(source)
        self.assertIn(fragment, str(context.exception))

    def test_number_without_fraction(self) -> None:
        """Целое число не соответствует правилу чисел языка."""
        self.assert_syntax_error("set x = 1;", "недопустимый символ '1'")

    def test_missing_semicolon(self) -> None:
        """Пропущенная точка с запятой обнаруживается в конце файла."""
        self.assert_syntax_error("set x = 1.0", "неожиданный конец файла")

    def test_trailing_comma(self) -> None:
        """Висячая запятая в массиве запрещена."""
        self.assert_syntax_error(
            "set x = <<1.0,>>;",
            "неожиданный токен '>>'",
        )

    def test_missing_comma(self) -> None:
        """Элементы массива разделяются запятыми."""
        self.assert_syntax_error(
            "set x = <<1.0 2.0>>;",
            "неожиданный токен '2.0'",
        )

    def test_unclosed_string(self) -> None:
        """Незакрытая строка приводит к синтаксической ошибке."""
        self.assert_syntax_error("set x = 'abc;", "недопустимый символ")

    def test_unclosed_array(self) -> None:
        """Незакрытый массив обнаруживается по концу файла."""
        self.assert_syntax_error("set x = <<1.0;", "неожиданный токен")

    def test_unclosed_expression(self) -> None:
        """Незакрытое выражение не принимается парсером."""
        self.assert_syntax_error("set x = {1.0 +;", "неожиданный токен ';'")

    def test_bare_name_as_value(self) -> None:
        """Имя нельзя использовать как значение без выражения."""
        self.assert_syntax_error("set x = y;", "неожиданный токен 'y'")

    def test_underscore_in_name(self) -> None:
        """Имя может состоять только из латинских букв."""
        self.assert_syntax_error(
            "set service_name = 1.0;",
            "недопустимый символ '_'",
        )

    def test_empty_value(self) -> None:
        """Значение обязательно должно присутствовать."""
        self.assert_syntax_error("set x = ;", "неожиданный токен ';'")

    def test_unclosed_comment(self) -> None:
        """Незакрытый многострочный комментарий не принимается."""
        self.assert_syntax_error(
            "set x = 1.0;\n--[[ без конца",
            "Ошибка синтаксиса",
        )

    def test_error_position(self) -> None:
        """Сообщение содержит номер строки и колонку ошибки."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate("\n\nset x = 1;")
        error = context.exception
        self.assertEqual((error.line, error.column), (3, 9))
