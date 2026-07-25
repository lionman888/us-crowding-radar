from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from us_crowding_radar.config import Settings
from us_crowding_radar.notifications import notify_alerts
from us_crowding_radar.store import Store


def settings_for(home: Path, provider: str, key: str = "") -> Settings:
    return Settings(
        home=home,
        data_dir=home / "data",
        cache_dir=home / "data" / "cache",
        clawby_base_url="https://api.openclawby.com",
        clawby_api_key="",
        request_timeout=15,
        cache_ttl_seconds=900,
        max_calls_per_scan=60,
        notify_provider=provider,
        notify_base_url=(
            "https://api.day.app"
            if provider == "bark"
            else "https://example.test/hook"
        ),
        notify_key=key,
        notify_target="radar-test",
        alert_score_threshold=70,
        alert_cooldown_hours=6,
    )


def alert_payload(score: float = 82) -> dict:
    return {
        "snapshots": [
            {
                "symbol": "GME",
                "direction": "空头拥挤",
                "crowding_score": score,
                "level": "极端",
                "coverage": 100,
                "confidence": "已验证",
                "core_metrics_valid": 3,
                "alert_eligible": True,
                "signals": ["借券费率显著升高"],
            }
        ]
    }


class NotificationTests(unittest.TestCase):
    def test_none_provider_sends_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            result = notify_alerts(
                alert_payload(), settings_for(home, "none"), Store(home / "data")
            )
            self.assertEqual(result, [])

    @patch("us_crowding_radar.notifications._post_json")
    def test_low_confidence_result_is_not_sent(self, post_json) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            payload = alert_payload()
            payload["snapshots"][0]["coverage"] = 55
            payload["snapshots"][0]["alert_eligible"] = False
            result = notify_alerts(
                payload,
                settings_for(home, "bark", "test-device"),
                Store(home / "data"),
            )
            self.assertEqual(result, [])
            post_json.assert_not_called()

    @patch("us_crowding_radar.notifications._post_json")
    def test_bark_payload_and_cooldown(self, post_json) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            store = Store(home / "data")
            settings = settings_for(home, "bark", "test-device")

            self.assertEqual(notify_alerts(alert_payload(), settings, store), ["GME"])
            self.assertEqual(notify_alerts(alert_payload(), settings, store), [])

            post_json.assert_called_once()
            url, payload, headers = post_json.call_args.args
            self.assertEqual(url, "https://api.day.app/push")
            self.assertEqual(payload["device_key"], "test-device")
            self.assertIn("GME", payload["title"])
            self.assertEqual(headers, {})

    @patch("us_crowding_radar.notifications._post_json")
    def test_webhook_bearer_header(self, post_json) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            settings = settings_for(home, "webhook", "test-token")
            result = notify_alerts(alert_payload(), settings, Store(home / "data"))

            self.assertEqual(result, ["GME"])
            _, payload, headers = post_json.call_args.args
            self.assertEqual(payload["source"], "us-crowding-radar")
            self.assertEqual(headers, {"Authorization": "Bearer test-token"})


if __name__ == "__main__":
    unittest.main()
