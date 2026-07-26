from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "us_crowding_radar" / "web" / "index.html"
JS_PATH = ROOT / "us_crowding_radar" / "web" / "app.js"


def message_keys(block: str) -> set[str]:
    return set(re.findall(r'^\s+"([^"]+)":', block, flags=re.MULTILINE))


class WebI18nTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = HTML_PATH.read_text(encoding="utf-8")
        cls.javascript = JS_PATH.read_text(encoding="utf-8")
        after_zh = cls.javascript.split('"zh-CN": {', 1)[1]
        cls.zh_block, after_en = after_zh.split("\n  },\n  en: {", 1)
        cls.en_block = after_en.split("\n  },\n};", 1)[0]

    def test_static_translation_keys_exist_in_both_locales(self) -> None:
        static_keys = set(
            re.findall(
                r'data-i18n(?:-placeholder|-title|-aria)?="([^"]+)"',
                self.html,
            )
        )
        zh_keys = message_keys(self.zh_block)
        en_keys = message_keys(self.en_block)
        self.assertFalse(static_keys - zh_keys)
        self.assertFalse(static_keys - en_keys)

    def test_locale_catalogs_have_matching_keys(self) -> None:
        self.assertEqual(message_keys(self.zh_block), message_keys(self.en_block))

    def test_language_switch_and_dynamic_result_translation_are_present(self) -> None:
        self.assertIn('data-locale="zh-CN"', self.html)
        self.assertIn('data-locale="en"', self.html)
        self.assertIn("LOCALE_STORAGE_KEY", self.javascript)
        self.assertIn('"空头拥挤": "Short crowding"', self.javascript)
        self.assertIn('"FTD 压力": "FTD pressure"', self.javascript)
        self.assertIn('"做空持仓成本": "Short carrying cost"', self.javascript)
        self.assertIn('"detail.shortCostBoundary":', self.zh_block)
        self.assertIn('"detail.shortCostBoundary":', self.en_block)
        self.assertIn("costForDays", self.javascript)
        self.assertIn(
            '"拥挤度反映持仓与交易结构，不是涨跌预测或交易建议":',
            self.javascript,
        )


if __name__ == "__main__":
    unittest.main()
