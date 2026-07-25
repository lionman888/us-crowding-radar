from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import unittest

from us_crowding_radar.normalize import (
    find_next_expiration,
    normalize_equity_payloads,
    records,
)


class NormalizeTests(unittest.TestCase):
    def test_records_unwraps_nested_data(self) -> None:
        payload = {"data": {"results": [{"value": 1}, {"value": 2}]}}
        self.assertEqual(records(payload), [{"value": 1}, {"value": 2}])

    def test_normalizes_representative_equity_fields(self) -> None:
        payloads = {
            "quote": {
                "data": {
                    "price": "123.45",
                    "change_pct": "-2.4",
                    "timestamp": "2026-07-24T20:00:00Z",
                }
            },
            "short": {
                "data": [
                    {
                        "short_percent_of_float": 0.18,
                        "days_to_cover": "5.5",
                        "date": "2026-07-23",
                    }
                ]
            },
            "borrow": {"data": [{"borrow_fee_rate_ib": "42.5%"}]},
            "ftd": {
                "data": [
                    {"fails": 1000, "noti": 125000},
                    {"fails": 2000, "noti": 250000},
                ]
            },
            "dark_pool": {
                "data": {
                    "total_premium": 12_000_000,
                    "bid_pct": 22,
                    "mid_pct": 40,
                    "ask_pct": 38,
                }
            },
            "options": {
                "data": {
                    "max_pain": 118,
                    "put_open_interest": 900,
                    "call_open_interest": 1000,
                }
            },
            "reddit": {
                "data": [
                    {"date": "2026-07-24", "mentions": 90},
                    {"date": "2026-07-23", "mentions": 30},
                ]
            },
        }
        result = normalize_equity_payloads("TEST", "Test Co", payloads)
        self.assertEqual(result.price, 123.45)
        self.assertEqual(result.change_pct, -2.4)
        self.assertEqual(result.short_percent, 18)
        self.assertEqual(result.borrow_fee, 42.5)
        self.assertEqual(result.ftd_notional, 375000)
        self.assertEqual(result.ftd_shares, 3000)
        self.assertEqual(result.put_call_ratio, 0.9)
        self.assertEqual(result.reddit_change_pct, 200)
        self.assertEqual(result.timestamps["quote"], "2026-07-24T20:00:00Z")

    def test_normalizes_fields_from_real_clawby_contract(self) -> None:
        fixture = (
            Path(__file__).parent
            / "fixtures"
            / "clawby_real_equity_contract.json"
        )
        payloads = json.loads(fixture.read_text(encoding="utf-8"))
        result = normalize_equity_payloads("GME", "GameStop", payloads)
        self.assertEqual(result.short_percent, 13.55)
        self.assertEqual(result.days_to_cover, 16.14)
        self.assertEqual(result.borrow_fee, 0.452)
        self.assertEqual(result.put_call_ratio, 0.18)
        self.assertEqual(result.max_pain, 21.5)
        self.assertFalse(
            any("contract mismatch" in error for error in result.errors)
        )

    def test_clawby_short_interest_below_one_is_already_percent(self) -> None:
        payloads = {
            "short": {
                "data": [
                    {
                        "short_interest": "0.72",
                        "days_to_cover": "3.43",
                        "date": "2026-07-24",
                    }
                ]
            }
        }
        result = normalize_equity_payloads("GOOGL", "Alphabet", payloads)
        self.assertEqual(result.short_percent, 0.72)
        self.assertEqual(result.days_to_cover, 3.43)

    def test_nonempty_unknown_contract_is_reported(self) -> None:
        payloads = {
            "short": {"data": [{"unknown_short_field": 9}]},
            "borrow": {"data": [{"unknown_fee_field": 3}]},
            "options": {"data": [{"max_pain": 10}]},
        }
        result = normalize_equity_payloads("TEST", "Test", payloads)
        self.assertEqual(
            sorted(error.split(":", 1)[0] for error in result.errors),
            ["borrow", "options", "short"],
        )

    def test_finds_nearest_future_option_expiration(self) -> None:
        payload = {
            "data": [
                {"expiration": "2026-08-21"},
                {"expiration": "2026-07-17"},
                {"expiration": "2026-07-31"},
            ]
        }
        self.assertEqual(
            find_next_expiration(payload, date(2026, 7, 25)),
            "2026-07-31",
        )

    def test_missing_values_remain_missing(self) -> None:
        result = normalize_equity_payloads("TEST", "Test", {}, ["quote: empty"])
        self.assertIsNone(result.price)
        self.assertIsNone(result.borrow_fee)
        self.assertEqual(result.errors, ["quote: empty"])


if __name__ == "__main__":
    unittest.main()
