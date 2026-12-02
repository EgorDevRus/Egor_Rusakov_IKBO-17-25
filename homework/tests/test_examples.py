"""Тесты примеров конфигураций из разных предметных областей."""

import unittest

import tests.support  # noqa: F401

from config_lang import translate
from tests.support import ROOT

WEB_EXAMPLE = ROOT / "examples" / "web_service.cfg"
GAME_EXAMPLE = ROOT / "examples" / "game_balance.cfg"
MIN_EXAMPLES = 2


class ExamplesTest(unittest.TestCase):
    """Проверяет, что примеры разбираются и дают ожидаемые значения."""

    def test_web_service_example(self) -> None:
        """Пример конфигурации веб-сервиса транслируется в JSON."""
        result = translate(WEB_EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(
            result,
            {
                "serviceName": "billing-api",
                "listenPort": 8080.0,
                "requestTimeout": 2.5,
                "retryCount": 3.0,
                "totalTimeout": 5.5,
                "allowedHosts": [
                    "api.example.com",
                    "localhost",
                ],
                "routes": [
                    "/health",
                    "/v1/invoices",
                    ["/v1/invoices/new", "/v1/invoices/export"],
                ],
            },
        )

    def test_game_balance_example(self) -> None:
        """Пример игрового баланса транслируется в JSON."""
        result = translate(GAME_EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(
            result,
            {
                "baseDamage": 12.5,
                "criticalBonus": 4.5,
                "armor": 3.0,
                "damage": 14.0,
                "hitPoints": 100.0,
                "damagePerHit": 7.0,
                "leftoverHp": 2.0,
                "spells": [
                    "fireball",
                    "ice lance",
                    ["meteor", "blizzard"],
                ],
                "boss": ["ancient dragon", 14.5],
            },
        )

    def test_examples_use_different_domains(self) -> None:
        """В репозитории есть не менее двух разных примеров."""
        examples = sorted((ROOT / "examples").glob("*.cfg"))
        self.assertGreaterEqual(len(examples), MIN_EXAMPLES)
