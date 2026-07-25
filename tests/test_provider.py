from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from us_crowding_radar.provider import (
    ClawbyClient,
    ProviderError,
    scrub_error,
    validate_api_key,
)


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class ProviderTests(unittest.TestCase):
    def test_validates_key_with_official_account_endpoint(self) -> None:
        with patch(
            "us_crowding_radar.provider.urlopen",
            return_value=FakeResponse({"plan": "pro", "rate_per_min": 1200}),
        ) as mocked:
            result = validate_api_key(
                "https://api.openclawby.com",
                "pk_abcdefghijklmnopqrstuvwxyz",
            )
        self.assertEqual(result, {"plan": "pro", "rate_per_min": 1200})
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openclawby.com/api/account")

    def test_normalizes_string_rate_limit_from_account_endpoint(self) -> None:
        with patch(
            "us_crowding_radar.provider.urlopen",
            return_value=FakeResponse({"plan": "pro", "rate_per_min": "1200"}),
        ):
            result = validate_api_key(
                "https://api.openclawby.com",
                "pk_abcdefghijklmnopqrstuvwxyz",
            )
        self.assertEqual(result["rate_per_min"], 1200)

    def test_rejects_non_whitelisted_interface(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            client = ClawbyClient("https://example.test", "pk_test", Path(temp))
            with self.assertRaises(ProviderError):
                client.relay("Place a stock order", {})

    def test_requires_api_key(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            client = ClawbyClient("https://example.test", "", Path(temp))
            with self.assertRaisesRegex(ProviderError, "not configured"):
                client.relay("Quote for a given stock", {"symbol": "US:AAPL"})

    def test_successful_response_is_cached_without_key(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            client = ClawbyClient("https://example.test", "pk_private", Path(temp))
            with patch(
                "us_crowding_radar.provider.urlopen",
                return_value=FakeResponse({"data": {"price": 10}}),
            ) as mocked:
                first = client.relay(
                    "Quote for a given stock", {"symbol": "US:AAPL"}
                )
                second = client.relay(
                    "Quote for a given stock", {"symbol": "US:AAPL"}
                )
            self.assertEqual(first, second)
            self.assertEqual(mocked.call_count, 1)
            cache_text = "".join(
                path.read_text(encoding="utf-8")
                for path in Path(temp).glob("*.json")
            )
            self.assertNotIn("pk_private", cache_text)

    def test_force_refresh_bypasses_existing_cache(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            client = ClawbyClient("https://example.test", "pk_private", Path(temp))
            with patch(
                "us_crowding_radar.provider.urlopen",
                side_effect=[
                    FakeResponse({"data": {"price": 10}}),
                    FakeResponse({"data": {"price": 11}}),
                ],
            ) as mocked:
                first = client.relay(
                    "Quote for a given stock",
                    {"symbol": "US:AAPL"},
                )
                second = client.relay(
                    "Quote for a given stock",
                    {"symbol": "US:AAPL"},
                    use_cache=False,
                )
            self.assertEqual(first["data"]["price"], 10)
            self.assertEqual(second["data"]["price"], 11)
            self.assertEqual(mocked.call_count, 2)

    def test_relay_reports_cache_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            client = ClawbyClient(
                "https://example.test",
                "pk_private",
                Path(temp),
            )
            with patch(
                "us_crowding_radar.provider.urlopen",
                return_value=FakeResponse({"data": {"price": 10}}),
            ):
                _, live_meta = client.relay(
                    "Quote for a given stock",
                    {"symbol": "US:AAPL"},
                    include_meta=True,
                )
                _, cached_meta = client.relay(
                    "Quote for a given stock",
                    {"symbol": "US:AAPL"},
                    include_meta=True,
                )
            self.assertFalse(live_meta["cached"])
            self.assertTrue(cached_meta["cached"])
            self.assertEqual(client.call_count, 1)
            self.assertEqual(client.cache_hits, 1)

    def test_scrubs_secret_like_error_text(self) -> None:
        scrubbed = scrub_error("X-API-Key: pk_secret Authorization: Bearer_secret")
        self.assertNotIn("pk_secret", scrubbed)


if __name__ == "__main__":
    unittest.main()
