from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import threading
from typing import Any

from .models import RadarSnapshot, SCORING_VERSION


TICKER_PATTERN = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")
DEFAULT_PREFERENCES = {
    "version": 1,
    "watchlist_warning_threshold": 30,
    "call_budget_mode": "auto",
    "custom_call_budget": 240,
}


def normalize_symbol(value: str) -> str:
    symbol = value.strip().upper()
    if not TICKER_PATTERN.fullmatch(symbol):
        raise ValueError(f"Invalid US equity ticker: {value}")
    return symbol


class Store:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.watchlist_path = data_dir / "watchlist.json"
        self.example_path = data_dir / "watchlist.example.json"
        self.latest_path = data_dir / "latest.json"
        self.history_path = data_dir / "history.jsonl"
        self.preferences_path = data_dir / "preferences.json"
        self.provider_credentials_path = data_dir / "provider_credentials.json"
        self.notification_state_path = data_dir / "notification_state.json"
        self._lock = threading.Lock()
        data_dir.mkdir(parents=True, exist_ok=True)

    def load_watchlist(self) -> list[dict[str, str]]:
        if not self.watchlist_path.exists():
            return []
        try:
            payload = json.loads(self.watchlist_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        result: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in payload.get("symbols", []):
            if isinstance(item, str):
                item = {"symbol": item}
            if not isinstance(item, dict):
                continue
            try:
                symbol = normalize_symbol(str(item.get("symbol", "")))
            except ValueError:
                continue
            if symbol in seen:
                continue
            seen.add(symbol)
            result.append(
                {
                    "symbol": symbol,
                    "label": str(item.get("label") or symbol).strip()[:80],
                }
            )
        return result

    def save_watchlist(self, items: list[Any]) -> list[dict[str, str]]:
        normalized: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in items:
            if isinstance(item, str):
                item = {"symbol": item, "label": item}
            if not isinstance(item, dict):
                raise ValueError("Each watchlist item must be a ticker or object")
            symbol = normalize_symbol(str(item.get("symbol", "")))
            if symbol in seen:
                continue
            seen.add(symbol)
            normalized.append(
                {
                    "symbol": symbol,
                    "label": str(item.get("label") or symbol).strip()[:80],
                }
            )
        self._write_json(
            self.watchlist_path,
            {"version": 1, "symbols": normalized},
        )
        return normalized

    def load_preferences(self) -> dict[str, Any]:
        try:
            payload = json.loads(
                self.preferences_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            payload = {}
        try:
            return self._normalize_preferences(payload)
        except ValueError:
            return dict(DEFAULT_PREFERENCES)

    def save_preferences(
        self,
        payload: dict[str, Any],
        *,
        max_call_budget: int | None = None,
    ) -> dict[str, Any]:
        preferences = self._normalize_preferences(payload)
        if (
            max_call_budget is not None
            and preferences["custom_call_budget"] > max_call_budget
        ):
            raise ValueError(
                f"自定义请求预算不能超过服务端安全上限 {max_call_budget}"
            )
        self._write_json(self.preferences_path, preferences)
        return preferences

    def save_scan(
        self,
        snapshots: list[RadarSnapshot],
        mode: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        generated_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "version": 1,
            "scoring_version": SCORING_VERSION,
            "generated_at": generated_at,
            "mode": mode,
            "metadata": dict(metadata or {}),
            "snapshots": [snapshot.to_dict() for snapshot in snapshots],
        }
        with self._lock:
            self._write_json(self.latest_path, payload)
            with self.history_path.open("a", encoding="utf-8") as handle:
                for snapshot in snapshots:
                    row = snapshot.to_dict()
                    row["scan_generated_at"] = generated_at
                    handle.write(
                        json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                        + "\n"
                    )
        return payload

    def load_latest(self) -> dict[str, Any] | None:
        try:
            return json.loads(self.latest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def load_notification_state(self) -> dict[str, Any]:
        try:
            payload = json.loads(
                self.notification_state_path.read_text(encoding="utf-8")
            )
            return payload if isinstance(payload, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def save_notification_state(self, payload: dict[str, Any]) -> None:
        self._write_json(self.notification_state_path, payload)

    def load_provider_credentials(self) -> dict[str, Any]:
        try:
            payload = json.loads(
                self.provider_credentials_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(payload, dict):
            return {}
        key = str(payload.get("key") or "").strip()
        if not re.fullmatch(r"pk_[A-Za-z0-9_-]{20,}", key):
            return {}
        try:
            rate_per_min = max(0, int(payload.get("rate_per_min") or 0))
        except (TypeError, ValueError):
            rate_per_min = 0
        return {
            "key": key,
            "plan": str(payload.get("plan") or "saved")[:40],
            "rate_per_min": rate_per_min,
        }

    def save_provider_credentials(
        self,
        key: str,
        plan: str,
        rate_per_min: int,
    ) -> None:
        normalized_key = key.strip()
        if not re.fullmatch(r"pk_[A-Za-z0-9_-]{20,}", normalized_key):
            raise ValueError("Invalid provider credential")
        self.provider_credentials_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.provider_credentials_path.with_suffix(".json.tmp")
        temp_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "key": normalized_key,
                    "plan": str(plan or "saved")[:40],
                    "rate_per_min": max(0, int(rate_per_min or 0)),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        temp_path.chmod(0o600)
        temp_path.replace(self.provider_credentials_path)
        self.provider_credentials_path.chmod(0o600)

    def clear_provider_credentials(self) -> None:
        try:
            self.provider_credentials_path.unlink()
        except FileNotFoundError:
            pass

    @staticmethod
    def _normalize_preferences(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            payload = {}
        try:
            warning_threshold = int(
                payload.get(
                    "watchlist_warning_threshold",
                    DEFAULT_PREFERENCES["watchlist_warning_threshold"],
                )
            )
        except (TypeError, ValueError):
            warning_threshold = DEFAULT_PREFERENCES["watchlist_warning_threshold"]
        if warning_threshold < 1:
            raise ValueError("观察名单提醒阈值必须大于 0")

        mode = str(
            payload.get(
                "call_budget_mode",
                DEFAULT_PREFERENCES["call_budget_mode"],
            )
        ).strip().lower()
        if mode not in {"auto", "custom"}:
            raise ValueError("请求预算模式必须是 auto 或 custom")

        try:
            custom_budget = int(
                payload.get(
                    "custom_call_budget",
                    DEFAULT_PREFERENCES["custom_call_budget"],
                )
            )
        except (TypeError, ValueError):
            custom_budget = DEFAULT_PREFERENCES["custom_call_budget"]
        if custom_budget < 1:
            raise ValueError("自定义请求预算必须大于 0")

        return {
            "version": 1,
            "watchlist_warning_threshold": warning_threshold,
            "call_budget_mode": mode,
            "custom_call_budget": custom_budget,
        }

    @staticmethod
    def _write_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_suffix(path.suffix + ".tmp")
        temp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp_path.replace(path)
