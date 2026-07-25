from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import threading
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ALLOWED_INTERFACES = frozenset(
    {
        "Quote for a given stock",
        "Daily Short Interest for a given stock",
        "Short Interest for a given stock",
        "Cost-to-borrow from Interactive Brokers",
        "FTDs for a given stock",
        "Dark Pool Prints (trades) summary for a given stock",
        "List of option contracts",
        "Option chain summary (max pain, ITM/OTM)",
        "Daily Reddit mention counts for a given stock",
    }
)

_SECRET_PATTERN = re.compile(
    r"(?i)(x-api-key|authorization|api[_-]?key|token|secret)[\"'\s:=]+[^,\s\"']+"
)


class ProviderError(RuntimeError):
    pass


def scrub_error(value: str) -> str:
    return _SECRET_PATTERN.sub(r"\1=[redacted]", value)[:400]


def validate_api_key(
    base_url: str,
    api_key: str,
    *,
    timeout: float = 15,
) -> dict[str, Any]:
    key = api_key.strip()
    if not re.fullmatch(r"pk_[A-Za-z0-9_-]{20,}", key):
        raise ProviderError("Clawby Key 格式不正确")
    request = Request(
        f"{base_url.rstrip('/')}/api/account",
        headers={
            "Accept": "application/json",
            "X-API-Key": key,
            "User-Agent": "us-crowding-radar/0.1",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in {401, 403}:
            raise ProviderError("Clawby Key 无效或没有访问权限") from None
        error_body = exc.read(800).decode("utf-8", errors="replace")
        raise ProviderError(
            scrub_error(f"Clawby HTTP {exc.code}: {error_body}")
        ) from None
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ProviderError(
            scrub_error(f"Clawby Key 验证失败: {exc}")
        ) from None
    if not isinstance(payload, dict):
        raise ProviderError("Clawby 账户接口返回格式异常")
    try:
        rate_per_min = int(payload.get("rate_per_min") or 0)
    except (TypeError, ValueError):
        rate_per_min = 0
    return {
        "plan": str(payload.get("plan") or "unknown"),
        "rate_per_min": max(0, rate_per_min),
    }


class ClawbyClient:
    """Small read-only adapter around Clawby's relay endpoint."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        cache_dir: Path,
        timeout: float = 15,
        cache_ttl_seconds: int = 900,
        max_calls: int = 240,
        rate_per_min: int | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.cache_dir = cache_dir
        self.timeout = timeout
        self.cache_ttl_seconds = cache_ttl_seconds
        self.max_calls = max_calls
        self.rate_per_min = rate_per_min if rate_per_min and rate_per_min > 0 else None
        self.call_count = 0
        self.cache_hits = 0
        self._lock = threading.Lock()
        self._next_request_at = 0.0
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def relay(
        self,
        name: str,
        params: dict[str, Any],
        *,
        use_cache: bool = True,
        include_meta: bool = False,
    ) -> Any:
        if name not in ALLOWED_INTERFACES:
            raise ProviderError(f"Interface is not on the read-only whitelist: {name}")
        if not self.api_key:
            raise ProviderError("CLAWBY_API_KEY is not configured")

        cache_path = self._cache_path(name, params)
        if use_cache:
            cached = self._read_cache(cache_path)
            if cached is not None:
                with self._lock:
                    self.cache_hits += 1
                result = (
                    cached,
                    {
                        "cached": True,
                        "retrieved_at": datetime.fromtimestamp(
                            cache_path.stat().st_mtime,
                            tz=timezone.utc,
                        ).isoformat(),
                    },
                )
                return result if include_meta else cached

        with self._lock:
            if self.call_count >= self.max_calls:
                raise ProviderError(
                    f"Scan call limit reached ({self.max_calls}); remaining calls skipped"
                )
            self.call_count += 1
            now = time.monotonic()
            scheduled_at = max(now, self._next_request_at)
            if self.rate_per_min:
                self._next_request_at = scheduled_at + 60 / self.rate_per_min
            delay = scheduled_at - now
        if delay > 0:
            time.sleep(delay)

        body = json.dumps({"name": name, "params": params}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/relay",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-API-Key": self.api_key,
                "User-Agent": "us-crowding-radar/0.1",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            error_body = exc.read(800).decode("utf-8", errors="replace")
            raise ProviderError(
                scrub_error(f"Clawby HTTP {exc.code}: {error_body}")
            ) from None
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError(scrub_error(f"Clawby request failed: {exc}")) from None

        self._write_cache(cache_path, payload)
        result = (
            payload,
            {
                "cached": False,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        return result if include_meta else payload

    def _cache_path(self, name: str, params: dict[str, Any]) -> Path:
        canonical = json.dumps(
            {"name": name, "params": params},
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        )
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json"

    def _read_cache(self, path: Path) -> Any | None:
        if not path.exists() or time.time() - path.stat().st_mtime > self.cache_ttl_seconds:
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    @staticmethod
    def _write_cache(path: Path, payload: Any) -> None:
        temp_path = path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        temp_path.replace(path)
