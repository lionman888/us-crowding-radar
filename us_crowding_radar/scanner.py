from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .config import Settings
from .normalize import find_next_expiration, normalize_equity_payloads, records
from .provider import ClawbyClient, ProviderError
from .scoring import score_equity
from .store import Store


def previous_trading_weekday(day: date | None = None) -> date:
    current = day or datetime.now().date()
    current -= timedelta(days=1)
    while current.weekday() >= 5:
        current -= timedelta(days=1)
    return current


class Scanner:
    def __init__(self, settings: Settings, store: Store) -> None:
        self.settings = settings
        self.store = store

    def scan(
        self,
        *,
        force_refresh: bool = False,
        api_key: str | None = None,
        max_calls: int | None = None,
        rate_per_min: int | None = None,
    ) -> dict[str, Any]:
        resolved_key = (
            self.settings.clawby_api_key
            if api_key is None
            else api_key.strip()
        )
        if not resolved_key:
            raise ValueError("请先配置 Clawby Key")
        watchlist = self.store.load_watchlist()
        if not watchlist:
            raise ValueError("请先在观察名单中配置至少一只股票")
        resolved_max_calls = max_calls or self.settings.max_calls_per_scan
        required_calls = len(watchlist) * 8
        if force_refresh and resolved_max_calls < required_calls:
            raise ValueError(
                f"本轮完整扫描最多需要 {required_calls} 次请求，"
                f"当前预算只有 {resolved_max_calls}；扫描尚未开始"
            )

        client = ClawbyClient(
            self.settings.clawby_base_url,
            resolved_key,
            self.settings.cache_dir,
            timeout=self.settings.request_timeout,
            cache_ttl_seconds=self.settings.cache_ttl_seconds,
            max_calls=resolved_max_calls,
            rate_per_min=rate_per_min,
        )
        snapshots = []
        workers = min(4, max(1, len(watchlist)))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(
                    self._scan_symbol, client, item, force_refresh
                ): item
                for item in watchlist
            }
            for future in as_completed(futures):
                item = futures[future]
                try:
                    snapshots.append(future.result())
                except Exception as exc:
                    fallback = normalize_equity_payloads(
                        item["symbol"],
                        item["label"],
                        {},
                        [f"scan: {str(exc)[:180]}"],
                    )
                    snapshots.append(score_equity(fallback))
        snapshots.sort(
            key=lambda item: item.crowding_score
            if item.crowding_score is not None
            else -1,
            reverse=True,
        )
        if client.call_count and client.cache_hits:
            mode = "mixed"
        elif client.cache_hits and not client.call_count:
            mode = "cached"
        else:
            mode = "live"
        for snapshot in snapshots:
            snapshot.mode = mode
        return self.store.save_scan(
            snapshots,
            mode,
            {
                "request_stats": {
                    "network_calls": client.call_count,
                    "cache_hits": client.cache_hits,
                    "max_calls": client.max_calls,
                    "rate_per_min": client.rate_per_min,
                }
            },
        )

    def _scan_symbol(
        self,
        client: ClawbyClient,
        item: dict[str, str],
        force_refresh: bool = False,
    ):
        symbol = item["symbol"]
        provider_symbol = f"US:{symbol}"
        payloads: dict[str, Any] = {}
        source_meta: dict[str, dict[str, Any]] = {}
        errors: list[str] = []

        def fetch(key: str, name: str, params: dict[str, Any]) -> Any:
            try:
                payloads[key], source_meta[key] = client.relay(
                    name,
                    params,
                    use_cache=not force_refresh,
                    include_meta=True,
                )
                if not records(payloads[key]):
                    errors.append(f"{key}: empty response")
                return payloads[key]
            except ProviderError as exc:
                errors.append(f"{key}: {exc}")
                payloads[key] = {}
                return {}

        fetch(
            "quote",
            "Quote for a given stock",
            {"symbol": provider_symbol},
        )
        fetch(
            "short",
            "Daily Short Interest for a given stock",
            {
                "symbol": provider_symbol,
                "ordering": "-date",
                "page_size": 5,
            },
        )
        fetch(
            "borrow",
            "Cost-to-borrow from Interactive Brokers",
            {
                "symbol": provider_symbol,
                "ordering": "-timestamp",
                "page_size": 5,
            },
        )
        fetch(
            "ftd",
            "FTDs for a given stock",
            {
                "symbol": provider_symbol,
                "ordering": "-date",
                "page_size": 20,
            },
        )
        trading_day = previous_trading_weekday().isoformat()
        fetch(
            "dark_pool",
            "Dark Pool Prints (trades) summary for a given stock",
            {
                "symbol": provider_symbol,
                "date": trading_day,
                "all_exchanges": True,
            },
        )
        today = datetime.now().date()
        fetch(
            "reddit",
            "Daily Reddit mention counts for a given stock",
            {
                "symbol": provider_symbol,
                "date_gte": (today - timedelta(days=7)).isoformat(),
                "ordering": "-date",
                "page_size": 7,
            },
        )
        contracts = fetch(
            "contracts",
            "List of option contracts",
            {
                "underlying": provider_symbol,
                "expiration_gte": today.isoformat(),
                "ordering": "expiration",
                "page_size": 50,
            },
        )
        expiration = find_next_expiration(contracts, today)
        if expiration:
            fetch(
                "options",
                "Option chain summary (max pain, ITM/OTM)",
                {"underlying": provider_symbol, "expiration": expiration},
            )
        else:
            errors.append("options: no future expiration found")
            payloads["options"] = {}

        normalized = normalize_equity_payloads(
            symbol,
            item["label"],
            payloads,
            errors,
            source_meta,
        )
        return score_equity(
            normalized,
            mode="live",
            as_of=datetime.now(timezone.utc).isoformat(),
        )
