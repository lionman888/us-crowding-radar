from __future__ import annotations

from datetime import datetime, timezone
import math

from .models import Metric, NormalizedEquityData, RadarSnapshot


WEIGHTS = {
    "short": 25.0,
    "borrow": 20.0,
    "dark_pool": 25.0,
    "options": 20.0,
    "social": 10.0,
}


def _clamp(value: float, low: float = 0, high: float = 100) -> float:
    return max(low, min(high, value))


def _scale(value: float | None, low: float, high: float) -> float | None:
    if value is None:
        return None
    if high <= low:
        raise ValueError("high must exceed low")
    return _clamp((value - low) / (high - low) * 100)


def _money(value: float | None) -> str:
    if value is None:
        return "—"
    for threshold, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= threshold:
            return f"${value / threshold:.1f}{suffix}"
    return f"${value:,.0f}"


def _number(value: float | None, suffix: str = "", digits: int = 1) -> str:
    return "—" if value is None else f"{value:.{digits}f}{suffix}"


def _parse_time(value: str) -> datetime | None:
    if not value:
        return None
    candidate = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _age_hours(value: str, now: datetime) -> float | None:
    parsed = _parse_time(value)
    if parsed is None:
        return None
    return max(0.0, (now - parsed).total_seconds() / 3600)


def _options_score(data: NormalizedEquityData) -> tuple[float | None, str]:
    pieces: list[float] = []
    direction = "neutral"
    if data.put_call_ratio is not None and data.put_call_ratio > 0:
        distance = abs(math.log(data.put_call_ratio))
        pieces.append(_clamp(distance / math.log(3) * 100))
        if data.put_call_ratio >= 1.2:
            direction = "short"
        elif data.put_call_ratio <= 0.8:
            direction = "long"
    if data.price and data.max_pain:
        pieces.append(_clamp(abs(data.price - data.max_pain) / data.price * 500))
    return (sum(pieces) / len(pieces), direction) if pieces else (None, direction)


def score_equity(
    data: NormalizedEquityData, *, mode: str = "live", as_of: str = ""
) -> RadarSnapshot:
    short_score = _scale(data.short_percent, 2, 35)
    if short_score is not None and data.days_to_cover is not None:
        short_score = short_score * 0.75 + (_scale(data.days_to_cover, 1, 12) or 0) * 0.25
    borrow_score = _scale(data.borrow_fee, 1, 75)

    dark_imbalance = None
    dark_direction = "neutral"
    if data.dark_pool_bid_pct is not None or data.dark_pool_ask_pct is not None:
        bid = data.dark_pool_bid_pct or 0
        ask = data.dark_pool_ask_pct or 0
        dark_imbalance = _clamp(abs(ask - bid) * 3)
        if ask >= bid + 5:
            dark_direction = "long"
        elif bid >= ask + 5:
            dark_direction = "short"
    elif data.dark_pool_notional is not None:
        dark_imbalance = _scale(
            math.log10(max(data.dark_pool_notional, 1)),
            math.log10(1_000_000),
            math.log10(1_000_000_000),
        )

    options_score, options_direction = _options_score(data)
    contract_failures = {
        error.split(":", 1)[0]
        for error in data.errors
        if "contract mismatch" in error
    }
    if "short" in contract_failures:
        short_score = None
    if "borrow" in contract_failures:
        borrow_score = None
    if "options" in contract_failures:
        options_score = None
        options_direction = "neutral"

    social_score = None
    if data.reddit_change_pct is not None and data.reddit_change_pct > 0:
        social_score = _scale(data.reddit_change_pct, 10, 250)
    elif data.reddit_mentions is not None:
        if data.reddit_change_pct is None:
            social_score = _scale(
                math.log10(max(data.reddit_mentions, 1)),
                math.log10(2),
                math.log10(500),
            )

    values = {
        "short": short_score,
        "borrow": borrow_score,
        "dark_pool": dark_imbalance,
        "options": options_score,
        "social": social_score,
    }
    available_weight = sum(
        WEIGHTS[key] for key, value in values.items() if value is not None
    )
    weighted_total = sum(
        (value or 0) * WEIGHTS[key]
        for key, value in values.items()
        if value is not None
    )
    score = weighted_total / available_weight if available_weight else None
    coverage = available_weight / sum(WEIGHTS.values()) * 100

    short_side = sum(
        value
        for value, direction in (
            (short_score, "short"),
            (borrow_score, "short"),
            (dark_imbalance, dark_direction),
            (options_score, options_direction),
        )
        if value is not None and direction == "short"
    )
    long_side = sum(
        value
        for value, direction in (
            (dark_imbalance, dark_direction),
            (options_score, options_direction),
        )
        if value is not None and direction == "long"
    )
    direction = "双向拥挤"
    if short_side >= long_side + 20:
        direction = "空头拥挤"
    elif long_side >= short_side + 20:
        direction = "多头拥挤"

    now = _parse_time(as_of) or datetime.now(timezone.utc)

    def metric_trace(key: str, observed_at: str) -> tuple[bool, str, float | None]:
        meta = data.source_meta.get(key, {})
        retrieved_at = str(meta.get("retrieved_at") or "")
        age = _age_hours(observed_at or retrieved_at, now)
        return bool(meta.get("cached", False)), retrieved_at, age

    short_trace = metric_trace("short", data.timestamps.get("short", ""))
    borrow_trace = metric_trace("borrow", data.timestamps.get("borrow", ""))
    options_trace = metric_trace("options", data.timestamps.get("options", ""))
    core_scores = {
        "short": short_score,
        "borrow": borrow_score,
        "options": options_score,
    }
    core_ages = {
        "short": short_trace[2],
        "borrow": borrow_trace[2],
        "options": options_trace[2],
    }
    freshness_limits = {"short": 96.0, "borrow": 24.0, "options": 24.0}
    core_metrics_valid = sum(value is not None for value in core_scores.values())
    stale_core = [
        key
        for key, value in core_scores.items()
        if value is not None
        and core_ages[key] is not None
        and core_ages[key] > freshness_limits[key]
    ]
    confidence_ready = (
        coverage >= 70 and core_metrics_valid >= 2 and not stale_core
    )

    if score is None or coverage < 40:
        level = "数据不足"
    elif not confidence_ready:
        level = "待验证"
    elif score >= 80:
        level = "极端"
    elif score >= 65:
        level = "高"
    elif score >= 45:
        level = "升温"
    else:
        level = "正常"
    if score is None or score < 45 or not confidence_ready:
        direction = "结构平衡"

    ftd_trace = metric_trace("ftd", data.timestamps.get("ftd", ""))
    dark_trace = metric_trace("dark_pool", data.timestamps.get("dark_pool", ""))
    reddit_trace = metric_trace("reddit", data.timestamps.get("reddit", ""))
    social_note = f"日变动 {_number(data.reddit_change_pct, '%')}"
    if data.reddit_change_pct is not None and data.reddit_change_pct < 0:
        social_note = (
            f"热度回落 {_number(data.reddit_change_pct, '%')}；"
            "不计入拥挤分，不用于判断多空"
        )
    elif data.reddit_change_pct is not None:
        social_note += "；只反映讨论升温，不用于判断多空"

    metrics = [
        Metric(
            "short",
            "做空拥挤",
            data.short_percent,
            _number(data.short_percent, "%"),
            short_score,
            "short",
            "Clawby / Daily Short Interest",
            data.timestamps.get("short", ""),
            f"回补天数 {_number(data.days_to_cover, ' 天')}" if data.days_to_cover is not None else "",
            *short_trace,
        ),
        Metric(
            "borrow",
            "做空持仓成本",
            data.borrow_fee,
            _number(data.borrow_fee, "%"),
            borrow_score,
            "short",
            "Clawby / IB Cost-to-borrow",
            data.timestamps.get("borrow", ""),
            "IB 年化参考借券费率；实际成本因券商、账户与实时供需而异",
            *borrow_trace,
        ),
        Metric(
            "ftd",
            "FTD 压力",
            data.ftd_notional,
            _money(data.ftd_notional),
            None,
            "neutral",
            "Clawby / Failures-to-Deliver",
            data.timestamps.get("ftd", ""),
            "背景数据：未按 ADV 或流通股本归一化，暂不计入评分",
            *ftd_trace,
        ),
        Metric(
            "dark_pool",
            "暗池失衡",
            data.dark_pool_notional,
            _money(data.dark_pool_notional),
            dark_imbalance,
            dark_direction,
            "Clawby / Dark Pool Summary",
            data.timestamps.get("dark_pool", ""),
            (
                f"Bid {_number(data.dark_pool_bid_pct, '%')} · "
                f"Mid {_number(data.dark_pool_mid_pct, '%')} · "
                f"Ask {_number(data.dark_pool_ask_pct, '%')}"
            ),
            *dark_trace,
        ),
        Metric(
            "options",
            "期权张力",
            data.put_call_ratio,
            f"PCR {_number(data.put_call_ratio, '', 2)}",
            options_score,
            options_direction,
            "Clawby / Option Chain Summary",
            data.timestamps.get("options", ""),
            f"Max Pain {_money(data.max_pain)}",
            *options_trace,
        ),
        Metric(
            "social",
            "社区热度",
            data.reddit_mentions,
            _number(data.reddit_mentions, " 次", 0),
            social_score,
            "neutral",
            "Clawby / Reddit Daily Mentions",
            data.timestamps.get("reddit", ""),
            social_note,
            *reddit_trace,
        ),
    ]

    signals: list[str] = []
    risks: list[str] = []
    if short_score is not None and short_score >= 70:
        signals.append("做空比例与回补压力处于高位")
    if borrow_score is not None and borrow_score >= 70:
        signals.append("借券成本显著升高，空头承载成本偏紧")
    if dark_imbalance is not None and dark_imbalance >= 55:
        signals.append(f"暗池成交明显偏向{dark_direction.replace('long', '买侧').replace('short', '卖侧')}")
    if options_score is not None and options_score >= 60:
        signals.append("期权结构与现价存在明显张力")
    if social_score is not None and social_score >= 70:
        signals.append("社区讨论热度快速升温")
    if coverage < 70:
        risks.append(f"当前数据覆盖率仅 {coverage:.0f}%，结论需谨慎")
    if core_metrics_valid < 2:
        risks.append(
            f"做空、借券、期权三个核心维度仅 {core_metrics_valid} 项有效，结果待验证"
        )
    if stale_core:
        risks.append(f"核心数据已陈旧：{', '.join(stale_core)}")
    if data.ftd_notional is not None:
        risks.append("FTD 尚未按成交额或流通股本归一化，当前仅作背景展示")
    if data.errors:
        risks.append(f"{len(data.errors)} 个数据维度获取失败或为空")
    risks.append("拥挤度反映持仓与交易结构，不是涨跌预测或交易建议")

    return RadarSnapshot(
        symbol=data.symbol,
        label=data.label,
        price=data.price,
        change_pct=data.change_pct,
        crowding_score=round(score, 1) if score is not None else None,
        level=level,
        direction=direction,
        coverage=round(coverage, 1),
        metrics=metrics,
        signals=signals,
        risks=risks,
        as_of=as_of or datetime.now(timezone.utc).isoformat(),
        mode=mode,
        errors=data.errors,
        confidence="已验证" if confidence_ready else "待验证",
        core_metrics_valid=core_metrics_valid,
        alert_eligible=confidence_ready,
    )
