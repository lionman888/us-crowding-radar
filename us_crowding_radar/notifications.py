from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .config import Settings
from .store import Store


def _validate_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Notification URL must be HTTP(S)")
    return value.rstrip("/")


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str]) -> None:
    request = Request(
        _validate_url(url),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urlopen(request, timeout=15) as response:
        if response.status >= 300:
            raise RuntimeError(f"Notification returned HTTP {response.status}")


def _message(snapshot: dict[str, Any]) -> str:
    lines = [
        f"{snapshot['symbol']} · {snapshot['direction']}",
        f"拥挤度 {snapshot['crowding_score']} / 100 · {snapshot['level']}",
    ]
    lines.extend(snapshot.get("signals", [])[:3])
    lines.append(f"数据覆盖 {snapshot.get('coverage', 0):.0f}%")
    lines.append("仅供风险观察，不构成交易建议。")
    return "\n".join(lines)


def notify_alerts(
    payload: dict[str, Any], settings: Settings, store: Store
) -> list[str]:
    provider = settings.notify_provider
    if provider in {"", "none", "browser"}:
        return []
    now = datetime.now(timezone.utc)
    cooldown = timedelta(hours=settings.alert_cooldown_hours)
    state = store.load_notification_state()
    sent: list[str] = []

    for snapshot in payload.get("snapshots", []):
        score = snapshot.get("crowding_score")
        if score is None or float(score) < settings.alert_score_threshold:
            continue
        if not snapshot.get("alert_eligible", False):
            continue
        if float(snapshot.get("coverage") or 0) < 70:
            continue
        if int(snapshot.get("core_metrics_valid") or 0) < 2:
            continue
        if snapshot.get("level") in {"数据不足", "待验证", "待重算"}:
            continue
        symbol = str(snapshot.get("symbol") or "")
        previous = state.get(symbol, {})
        try:
            previous_at = datetime.fromisoformat(previous.get("sent_at", ""))
        except (ValueError, TypeError):
            previous_at = datetime.min.replace(tzinfo=timezone.utc)
        previous_score = float(previous.get("score") or 0)
        if now - previous_at < cooldown and float(score) < previous_score + 8:
            continue

        title = f"US Crowding Radar · {symbol}"
        body = _message(snapshot)
        if provider == "bark":
            if not settings.notify_key:
                raise ValueError("NOTIFY_KEY is required for Bark")
            base = settings.notify_base_url or "https://api.day.app"
            _post_json(
                f"{base.rstrip('/')}/push",
                {
                    "device_key": settings.notify_key,
                    "title": title,
                    "body": body,
                    "group": settings.notify_target or "us-crowding-radar",
                    "level": "active",
                },
                {},
            )
        elif provider == "webhook":
            if not settings.notify_base_url:
                raise ValueError("NOTIFY_BASE_URL is required for webhook")
            headers = (
                {"Authorization": f"Bearer {settings.notify_key}"}
                if settings.notify_key
                else {}
            )
            _post_json(
                settings.notify_base_url,
                {
                    "title": title,
                    "body": body,
                    "source": "us-crowding-radar",
                    "snapshot": snapshot,
                },
                headers,
            )
        else:
            raise ValueError(f"Unsupported notification provider: {provider}")
        state[symbol] = {"sent_at": now.isoformat(), "score": score}
        sent.append(symbol)

    if sent:
        store.save_notification_state(state)
    return sent
