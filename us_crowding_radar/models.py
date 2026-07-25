from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


SCORING_VERSION = "0.2.1"


@dataclass
class Metric:
    key: str
    label: str
    value: float | None
    display: str
    score: float | None
    direction: str
    source: str
    observed_at: str = ""
    note: str = ""
    cached: bool = False
    retrieved_at: str = ""
    age_hours: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RadarSnapshot:
    symbol: str
    label: str
    price: float | None
    change_pct: float | None
    crowding_score: float | None
    level: str
    direction: str
    coverage: float
    metrics: list[Metric] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    as_of: str = ""
    mode: str = "live"
    errors: list[str] = field(default_factory=list)
    confidence: str = "待验证"
    core_metrics_valid: int = 0
    alert_eligible: bool = False
    scoring_version: str = SCORING_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["metrics"] = [metric.to_dict() for metric in self.metrics]
        return payload


@dataclass
class NormalizedEquityData:
    symbol: str
    label: str
    price: float | None = None
    change_pct: float | None = None
    short_percent: float | None = None
    days_to_cover: float | None = None
    borrow_fee: float | None = None
    ftd_notional: float | None = None
    ftd_shares: float | None = None
    dark_pool_notional: float | None = None
    dark_pool_bid_pct: float | None = None
    dark_pool_mid_pct: float | None = None
    dark_pool_ask_pct: float | None = None
    max_pain: float | None = None
    put_call_ratio: float | None = None
    reddit_mentions: float | None = None
    reddit_change_pct: float | None = None
    timestamps: dict[str, str] = field(default_factory=dict)
    source_meta: dict[str, dict[str, Any]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
