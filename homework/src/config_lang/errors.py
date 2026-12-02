"""Исключения инструмента с позицией во входном тексте."""


class ConfigError(Exception):
    """Базовая ошибка обработки конфигурации."""

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
    ) -> None:
        """Создаёт ошибку с необязательными номером строки и колонкой."""
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        """Возвращает сообщение вместе с позицией, если она известна."""
        if self.line is None or self.column is None:
            return self.message
        return (
            f"{self.message} "
            f"(строка {self.line}, колонка {self.column})"
        )


class ConfigSyntaxError(ConfigError):
    """Синтаксическая ошибка входного текста."""


class EvaluationError(ConfigError):
    """Ошибка вычисления константы или выражения."""
