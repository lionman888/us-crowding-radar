from __future__ import annotations

from types import SimpleNamespace
import unittest

from us_crowding_radar import __version__
from us_crowding_radar.server import status_payload, validated_quote


class ServerTests(unittest.TestCase):
    def test_status_uses_package_version(self) -> None:
        server = SimpleNamespace(
            runtime_api_key="",
            runtime_key_persisted=False,
            runtime_plan="",
            runtime_rate_per_min=0,
            store=SimpleNamespace(load_watchlist=lambda: []),
            settings=SimpleNamespace(
                max_calls_per_scan=240,
                notify_provider="none",
            ),
        )
        self.assertEqual(status_payload(server)["version"], __version__)

    def test_validated_quote_extracts_real_response_shape(self) -> None:
        result = validated_quote(
            {
                "data": [
                    {
                        "symbol": "AAPL",
                        "name": "Apple Inc",
                        "price": "215.40",
                        "exchange": "NASDAQ",
                        "as_of": "2026-07-24T20:00:00Z",
                    }
                ]
            },
            "AAPL",
        )
        self.assertEqual(result["symbol"], "AAPL")
        self.assertEqual(result["label"], "Apple Inc")
        self.assertEqual(result["price"], 215.4)

    def test_validated_quote_rejects_empty_response(self) -> None:
        with self.assertRaisesRegex(ValueError, "未找到"):
            validated_quote({"data": []}, "FAKE")

    def test_validated_quote_rejects_symbol_mismatch(self) -> None:
        with self.assertRaisesRegex(ValueError, "不匹配"):
            validated_quote(
                {"data": [{"symbol": "MSFT", "name": "Microsoft"}]},
                "AAPL",
            )


if __name__ == "__main__":
    unittest.main()
