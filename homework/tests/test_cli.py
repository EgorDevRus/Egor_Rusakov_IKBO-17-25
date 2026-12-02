"""Тесты командной строки и записи выходного файла."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.support import ROOT

from config_lang import __version__

MODULE = "config_lang"


class CliTest(unittest.TestCase):
    """Проверяет успешные и неуспешные запуски интерфейса."""

    def setUp(self) -> None:
        """Создаёт временный каталог для выходных файлов."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.directory = Path(self.temp_dir.name)

    def _environment(self) -> dict[str, str]:
        """Возвращает окружение с доступным пакетом config_lang."""
        environment = os.environ.copy()
        source = str(ROOT / "src")
        old_path = environment.get("PYTHONPATH", "")
        environment["PYTHONPATH"] = (
            f"{source}{os.pathsep}{old_path}" if old_path else source
        )
        return environment

    def _run(self, source: str, *arguments: str) -> subprocess.CompletedProcess:
        """Запускает CLI с текстовым стандартным вводом."""
        return subprocess.run(
            [sys.executable, "-m", MODULE, *arguments],
            input=source,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ROOT,
            env=self._environment(),
            check=False,
        )

    def _run_bytes(self, data: bytes, *arguments: str):
        """Запускает CLI с двоичным стандартным вводом."""
        return subprocess.run(
            [sys.executable, "-m", MODULE, *arguments],
            input=data,
            capture_output=True,
            cwd=ROOT,
            env=self._environment(),
            check=False,
        )

    def test_writes_json_file(self) -> None:
        """CLI читает stdin и записывает JSON в указанный файл."""
        output = self.directory / "config.json"
        source = "set greeting = 'Привет'; set ratio = .5;"
        result = self._run(source, "-o", str(output))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        text = output.read_text(encoding="utf-8")
        self.assertIn("Привет", text)
        self.assertNotIn("\\u", text)
        self.assertEqual(
            json.loads(text),
            {"greeting": "Привет", "ratio": 0.5},
        )
        self.assertTrue(text.endswith("\n"))

    def test_comments_and_nested_values(self) -> None:
        """CLI принимает комментарии и вложенные массивы."""
        output = self.directory / "out.json"
        source = (
            "--[[ пример ]]\n"
            "set x = <<1.0, <<2.0, 3.0>>>>;\n"
        )
        result = self._run(source, "-o", str(output))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            json.loads(output.read_text(encoding="utf-8")),
            {"x": [1.0, [2.0, 3.0]]},
        )

    def test_syntax_error_does_not_create_file(self) -> None:
        """При синтаксической ошибке выходной файл не создаётся."""
        output = self.directory / "bad.json"
        result = self._run("set x = 1;", "-o", str(output))
        self.assertEqual(result.returncode, 1)
        self.assertFalse(output.exists())
        self.assertIn("Ошибка синтаксиса", result.stderr)

    def test_error_keeps_existing_file(self) -> None:
        """При ошибке ранее созданный файл не перезаписывается."""
        output = self.directory / "existing.json"
        output.write_text("старое содержимое", encoding="utf-8")
        result = self._run("set x = {missing};", "-o", str(output))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            output.read_text(encoding="utf-8"),
            "старое содержимое",
        )

    def test_output_option_is_required(self) -> None:
        """Без ключа -o/--output запуск завершается ошибкой."""
        result = self._run("")
        self.assertEqual(result.returncode, 2)
        self.assertIn("required", result.stderr)

    def test_missing_output_directory(self) -> None:
        """Несуществующий каталог для файла даёт понятную ошибку."""
        output = self.directory / "missing" / "config.json"
        result = self._run("set x = 1.0;", "-o", str(output))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Ошибка записи файла", result.stderr)

    def test_output_path_is_directory(self) -> None:
        """Каталог нельзя использовать как выходной файл."""
        result = self._run("set x = 1.0;", "-o", str(self.directory))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Ошибка записи файла", result.stderr)

    def test_version_option(self) -> None:
        """Ключ --version выводит версию инструмента."""
        result = self._run("", "--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn(__version__, result.stdout)

    def test_invalid_utf8_input(self) -> None:
        """Входные данные обязаны быть корректным UTF-8."""
        output = self.directory / "utf8.json"
        result = self._run_bytes(b"\xff\xfe", "-o", str(output))
        self.assertEqual(result.returncode, 1)
        self.assertIn("UTF-8", result.stderr.decode("utf-8"))
        self.assertFalse(output.exists())

    def test_run_script(self) -> None:
        """Скрипт run.sh запускает инструмент из корня репозитория."""
        output = self.directory / "script.json"
        environment = self._environment()
        environment["PYTHON"] = sys.executable
        result = subprocess.run(
            [str(ROOT / "run.sh"), "-o", str(output)],
            input="set x = 2.0;\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ROOT,
            env=environment,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(output.read_text(encoding="utf-8")),
            {"x": 2.0},
        )
