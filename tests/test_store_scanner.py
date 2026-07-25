from __future__ import annotations

import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from us_crowding_radar.config import Settings
from us_crowding_radar.scanner import Scanner, previous_trading_weekday
from us_crowding_radar.store import Store


def settings_for(path: Path) -> Settings:
    return Settings(
        home=path,
        data_dir=path / "data",
        cache_dir=path / "data" / "cache",
        clawby_base_url="https://api.openclawby.com",
        clawby_api_key="",
        request_timeout=5,
        cache_ttl_seconds=60,
        max_calls_per_scan=20,
        notify_provider="none",
        notify_base_url="",
        notify_key="",
        notify_target="test",
        alert_score_threshold=70,
        alert_cooldown_hours=6,
    )


class StoreScannerTests(unittest.TestCase):
    def test_fresh_install_starts_with_empty_watchlist(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            store.example_path.write_text(
                '{"symbols":[{"symbol":"AAPL","label":"Apple"}]}',
                encoding="utf-8",
            )
            self.assertEqual(store.load_watchlist(), [])

    def test_watchlist_normalizes_and_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            saved = store.save_watchlist(
                [
                    {"symbol": "aapl", "label": "Apple"},
                    {"symbol": "AAPL", "label": "Duplicate"},
                    "tsla",
                ]
            )
            self.assertEqual([item["symbol"] for item in saved], ["AAPL", "TSLA"])

    def test_watchlist_rejects_invalid_ticker(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            with self.assertRaises(ValueError):
                store.save_watchlist(["../../secret"])

    def test_watchlist_warning_threshold_is_not_a_hard_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            symbols = [f"S{index:02d}" for index in range(75)]
            self.assertEqual(len(store.save_watchlist(symbols)), 75)

    def test_default_cli_call_budget_is_240(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(
                os.environ,
                {"US_CROWDING_RADAR_HOME": temp},
                clear=True,
            ):
                self.assertEqual(Settings.load().max_calls_per_scan, 30 * 8)

    def test_preferences_default_to_auto_budget_and_soft_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            preferences = Store(Path(temp)).load_preferences()
            self.assertEqual(preferences["watchlist_warning_threshold"], 30)
            self.assertEqual(preferences["call_budget_mode"], "auto")
            self.assertEqual(preferences["custom_call_budget"], 240)

    def test_preferences_save_custom_capacity(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            saved = store.save_preferences(
                {
                    "watchlist_warning_threshold": 50,
                    "call_budget_mode": "custom",
                    "custom_call_budget": 200,
                },
                max_call_budget=240,
            )
            self.assertEqual(store.load_preferences(), saved)
            self.assertEqual(saved["watchlist_warning_threshold"], 50)
            self.assertEqual(saved["custom_call_budget"], 200)

    def test_preferences_respect_server_call_budget(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            with self.assertRaisesRegex(ValueError, "安全上限 240"):
                store.save_preferences(
                    {
                        "watchlist_warning_threshold": 30,
                        "call_budget_mode": "custom",
                        "custom_call_budget": 800,
                    },
                    max_call_budget=240,
                )

    def test_preferences_reject_non_positive_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            with self.assertRaisesRegex(ValueError, "提醒阈值"):
                store.save_preferences(
                    {
                        "watchlist_warning_threshold": 0,
                        "call_budget_mode": "auto",
                        "custom_call_budget": 240,
                    }
                )

    def test_provider_credentials_round_trip_with_private_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            store.save_provider_credentials(
                "pk_abcdefghijklmnopqrstuvwxyz",
                "pro",
                1200,
            )
            self.assertEqual(
                store.load_provider_credentials(),
                {
                    "key": "pk_abcdefghijklmnopqrstuvwxyz",
                    "plan": "pro",
                    "rate_per_min": 1200,
                },
            )
            mode = stat.S_IMODE(store.provider_credentials_path.stat().st_mode)
            self.assertEqual(mode, 0o600)

    def test_provider_credentials_can_be_cleared(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp))
            store.save_provider_credentials(
                "pk_abcdefghijklmnopqrstuvwxyz",
                "pro",
                1200,
            )
            store.clear_provider_credentials()
            self.assertEqual(store.load_provider_credentials(), {})
            self.assertFalse(store.provider_credentials_path.exists())

    def test_live_scan_refuses_missing_key(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            settings = settings_for(Path(temp))
            with self.assertRaisesRegex(ValueError, "Clawby Key"):
                Scanner(settings, Store(settings.data_dir)).scan()

    def test_live_scan_refuses_empty_watchlist(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            settings = settings_for(Path(temp))
            with self.assertRaisesRegex(ValueError, "至少一只股票"):
                Scanner(settings, Store(settings.data_dir)).scan(
                    api_key="pk_abcdefghijklmnopqrstuvwxyz",
                )

    def test_force_refresh_refuses_incomplete_budget_before_calls(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            settings = settings_for(Path(temp))
            store = Store(settings.data_dir)
            store.save_watchlist(["AAPL", "TSLA"])
            with self.assertRaisesRegex(ValueError, "最多需要 16 次请求"):
                Scanner(settings, store).scan(
                    force_refresh=True,
                    api_key="pk_abcdefghijklmnopqrstuvwxyz",
                    max_calls=15,
                )

    def test_previous_trading_weekday_skips_weekend(self) -> None:
        from datetime import date

        self.assertEqual(
            previous_trading_weekday(date(2026, 7, 27)).isoformat(),
            "2026-07-24",
        )


if __name__ == "__main__":
    unittest.main()
