from __future__ import annotations

from datetime import date, datetime
import math
import re
from typing import Any, Iterable

from .models import NormalizedEquityData


def _canonical(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _unwrap(payload: Any) -> Any:
    current = payload
    for _ in range(4):
        if not isinstance(current, dict):
            break
        for key in ("data", "results", "items", "result"):
            if key in current:
                current = current[key]
                break
        else:
            break
    return current


def records(payload: Any) -> list[dict[str, Any]]:
    value = _unwrap(payload)
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        return [value]
    return []


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(float(value)) else None
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("$", "").replace("%", "")
        multiplier = 1.0
        if cleaned[-1:].lower() in {"k", "m", "b"}:
            multiplier = {"k": 1e3, "m": 1e6, "b": 1e9}[cleaned[-1].lower()]
            cleaned = cleaned[:-1]
        try:
            result = float(cleaned) * multiplier
            return result if math.isfinite(result) else None
        except ValueError:
            return None
    return None


def find_number(payload: Any, aliases: Iterable[str]) -> float | None:
    wanted = {_canonical(alias) for alias in aliases}
    queue = [payload]
    while queue:
        current = queue.pop(0)
        if isinstance(current, dict):
            for key, value in current.items():
                if _canonical(str(key)) in wanted:
                    parsed = _number(value)
                    if parsed is not None:
                        return parsed
            queue.extend(current.values())
        elif isinstance(current, list):
            queue.extend(current)
    return None


def find_text(payload: Any, aliases: Iterable[str]) -> str:
    wanted = {_canonical(alias) for alias in aliases}
    queue = [payload]
    while queue:
        current = queue.pop(0)
        if isinstance(current, dict):
            for key, value in current.items():
                if _canonical(str(key)) in wanted and value is not None:
                    return str(value)
            queue.extend(current.values())
        elif isinstance(current, list):
            queue.extend(current)
    return ""


def _percent(value: float | None) -> float | None:
    if value is None:
        return None
    if 0 <= value <= 1:
        return value * 100
    return value


def _latest(payload: Any) -> dict[str, Any]:
    items = records(payload)
    return items[0] if items else {}


def _timestamp(payload: Any) -> str:
    return find_text(
        _latest(payload),
        ("timestamp", "datetime", "date", "updated_at", "updated", "time"),
    )


def normalize_equity_payloads(
    symbol: str,
    label: str,
    payloads: dict[str, Any],
    errors: list[str] | None = None,
    source_meta: dict[str, dict[str, Any]] | None = None,
) -> NormalizedEquityData:
    quote = payloads.get("quote", {})
    short = payloads.get("short", {})
    borrow = payloads.get("borrow", {})
    ftd = payloads.get("ftd", {})
    dark = payloads.get("dark_pool", {})
    options = payloads.get("options", {})
    reddit = payloads.get("reddit", {})

    short_record = _latest(short)
    # Clawby's short_interest is already expressed in percentage points:
    # 0.72 means 0.72%, while legacy ratio-style aliases may use 0.18 for 18%.
    short_pct = find_number(short_record, ("short_interest",))
    if short_pct is None:
        short_pct = _percent(
            find_number(
                short_record,
                (
                    "short_percent",
                    "short_percentage",
                    "short_interest_percent",
                    "short_percent_of_float",
                    "short_pct_float",
                    "percent_float_short",
                    "short_float",
                    "si_percent",
                ),
            )
        )
    days_to_cover = find_number(
        _latest(short),
        ("days_to_cover", "day_to_cover", "short_ratio", "dtc"),
    )
    borrow_fee = find_number(
        _latest(borrow),
        (
            "borrow_fee",
            "borrow_fee_rate",
            "borrow_fee_rate_ib",
            "fee",
            "fee_rate",
            "rate",
            "annualized_rate",
        ),
    )

    ftd_rows = records(ftd)[:20]
    ftd_notionals = [
        find_number(row, ("noti", "notional", "notional_value", "value"))
        for row in ftd_rows
    ]
    ftd_fails = [
        find_number(row, ("fails", "failures", "failed_shares", "quantity"))
        for row in ftd_rows
    ]

    dark_record = _latest(dark)
    bid_pct = _percent(
        find_number(dark_record, ("bid_pct", "bid_percent", "at_bid_pct", "bid"))
    )
    mid_pct = _percent(
        find_number(dark_record, ("mid_pct", "mid_percent", "at_mid_pct", "mid"))
    )
    ask_pct = _percent(
        find_number(dark_record, ("ask_pct", "ask_percent", "at_ask_pct", "ask"))
    )

    put_call = find_number(
        options,
        (
            "put_call_ratio",
            "putcallratio",
            "pc_ratio",
            "pcr",
            "put_call_oi_ratio",
        ),
    )
    if put_call is None:
        put_oi = find_number(options, ("put_open_interest", "put_oi", "puts_oi"))
        call_oi = find_number(options, ("call_open_interest", "call_oi", "calls_oi"))
        if put_oi is not None and call_oi and call_oi > 0:
            put_call = put_oi / call_oi

    reddit_rows = records(reddit)
    mentions = find_number(
        reddit_rows[0] if reddit_rows else reddit,
        ("mentions", "mention_count", "count", "total"),
    )
    reddit_change = None
    if len(reddit_rows) >= 2:
        previous = find_number(
            reddit_rows[1], ("mentions", "mention_count", "count", "total")
        )
        if mentions is not None and previous and previous > 0:
            reddit_change = (mentions - previous) / previous * 100

    timestamps = {
        key: timestamp
        for key, timestamp in {
            "quote": _timestamp(quote),
            "short": _timestamp(short),
            "borrow": _timestamp(borrow),
            "ftd": _timestamp(ftd),
            "dark_pool": _timestamp(dark),
            "options": _timestamp(options),
            "reddit": _timestamp(reddit),
        }.items()
        if timestamp
    }

    price = find_number(
        quote, ("price", "last", "last_price", "reg_price", "close", "c")
    )
    normalized_errors = list(errors or [])
    required_fields = {
        "quote": price,
        "short": short_pct,
        "borrow": borrow_fee,
        "options": put_call,
    }
    for key, value in required_fields.items():
        has_payload_records = any(
            bool(record) for record in records(payloads.get(key, {}))
        )
        if has_payload_records and value is None:
            normalized_errors.append(
                f"{key}: response contract mismatch; required field was not normalized"
            )

    return NormalizedEquityData(
        symbol=symbol,
        label=label,
        price=price,
        change_pct=find_number(
            quote,
            ("change_pct", "change_percent", "reg_change_pct", "percent_change"),
        ),
        short_percent=short_pct,
        days_to_cover=days_to_cover,
        borrow_fee=borrow_fee,
        ftd_notional=sum(value for value in ftd_notionals if value is not None)
        if any(value is not None for value in ftd_notionals)
        else None,
        ftd_shares=sum(value for value in ftd_fails if value is not None)
        if any(value is not None for value in ftd_fails)
        else None,
        dark_pool_notional=find_number(
            dark_record,
            (
                "premium",
                "total_premium",
                "notional",
                "notional_value",
                "total_amount",
                "amount",
            ),
        ),
        dark_pool_bid_pct=bid_pct,
        dark_pool_mid_pct=mid_pct,
        dark_pool_ask_pct=ask_pct,
        max_pain=find_number(options, ("max_pain", "maxpain", "max_pain_price")),
        put_call_ratio=put_call,
        reddit_mentions=mentions,
        reddit_change_pct=reddit_change,
        timestamps=timestamps,
        source_meta=dict(source_meta or {}),
        errors=normalized_errors,
    )


def find_next_expiration(payload: Any, today: date | None = None) -> str:
    today = today or datetime.now().date()
    values: list[date] = []
    for row in records(payload):
        raw = find_text(row, ("expiration", "expiration_date", "expiry", "date"))
        try:
            parsed = datetime.strptime(raw[:10], "%Y-%m-%d").date()
        except (ValueError, TypeError):
            continue
        if parsed >= today:
            values.append(parsed)
    return min(values).isoformat() if values else ""
