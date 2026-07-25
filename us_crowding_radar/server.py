from __future__ import annotations

from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import threading
from typing import Any
from urllib.parse import urlparse

from .config import Settings
from .models import SCORING_VERSION
from .normalize import find_number, records
from .notifications import notify_alerts
from .provider import ClawbyClient, ProviderError, validate_api_key
from .scanner import Scanner
from .store import Store, normalize_symbol


WEB_ROOT = Path(__file__).resolve().parent / "web"


def validated_quote(payload: Any, requested_symbol: str) -> dict[str, Any]:
    rows = records(payload)
    if not rows:
        raise ValueError("未找到这只美股，请检查股票代码")
    row = rows[0]
    raw_symbol = str(row.get("symbol") or requested_symbol).strip().upper()
    if raw_symbol.startswith("US:"):
        raw_symbol = raw_symbol[3:]
    symbol = normalize_symbol(raw_symbol)
    if symbol != requested_symbol:
        raise ValueError("数据源返回的股票代码不匹配，请检查后重试")
    name = str(
        row.get("name")
        or row.get("company_name")
        or row.get("description")
        or symbol
    ).strip()[:80]
    return {
        "symbol": symbol,
        "label": name or symbol,
        "price": find_number(row, ("price", "last", "last_price", "close")),
        "exchange": str(row.get("exchange") or "").strip()[:40],
        "as_of": str(
            row.get("as_of")
            or row.get("timestamp")
            or row.get("date")
            or ""
        )[:80],
    }


class RadarHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        settings: Settings,
        store: Store,
        scanner: Scanner,
    ) -> None:
        super().__init__(server_address, RadarHandler)
        self.settings = settings
        self.store = store
        self.scanner = scanner
        self.scan_lock = threading.Lock()
        self.key_lock = threading.Lock()
        saved = store.load_provider_credentials()
        self.runtime_api_key = settings.clawby_api_key or str(saved.get("key") or "")
        self.runtime_plan = (
            "environment"
            if settings.clawby_api_key
            else str(saved.get("plan") or "")
        )
        self.runtime_rate_per_min = (
            0
            if settings.clawby_api_key
            else int(saved.get("rate_per_min") or 0)
        )
        self.runtime_key_persisted = bool(saved.get("key"))


class RadarHandler(SimpleHTTPRequestHandler):
    server: RadarHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[web] {self.address_string()} {format % args}")

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/status":
            self._json(
                {
                    "ok": True,
                    "version": "0.1.0",
                    "has_api_key": bool(self.server.runtime_api_key),
                    "key_persisted": self.server.runtime_key_persisted,
                    "plan": self.server.runtime_plan,
                    "provider": "read-only market data",
                    "watchlist_count": len(self.server.store.load_watchlist()),
                    "default_call_budget": self.server.settings.max_calls_per_scan,
                    "hard_call_budget": self.server.settings.max_calls_per_scan,
                    "rate_per_min": self.server.runtime_rate_per_min,
                    "notification_provider": self.server.settings.notify_provider,
                }
            )
            return
        if path == "/api/watchlist":
            self._json({"symbols": self.server.store.load_watchlist()})
            return
        if path == "/api/preferences":
            self._json(self.server.store.load_preferences())
            return
        if path == "/api/latest":
            payload = self.server.store.load_latest()
            if payload is None:
                payload = {
                    "version": 1,
                    "scoring_version": SCORING_VERSION,
                    "generated_at": "",
                    "mode": "live",
                    "snapshots": [],
                }
            elif payload.get("scoring_version") != SCORING_VERSION:
                payload["legacy"] = True
                for snapshot in payload.get("snapshots", []):
                    snapshot["crowding_score"] = None
                    snapshot["level"] = "待重算"
                    snapshot["direction"] = "待验证"
                    snapshot["confidence"] = "待验证"
                    snapshot["alert_eligible"] = False
                    snapshot["signals"] = []
                    for metric in snapshot.get("metrics", []):
                        metric["score"] = None
                        metric["direction"] = "neutral"
                        metric["note"] = (
                            "旧版分项评分已失效；重新扫描后按新版字段契约计算"
                        )
                    snapshot["risks"] = [
                        "该结果由旧版字段映射生成，评分已失效，请重新扫描",
                        *snapshot.get("risks", []),
                    ]
            self._json(payload)
            return
        self._serve_static(path)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/key":
            try:
                self._require_local_json()
                payload = self._read_json()
                key = payload.get("key")
                if not isinstance(key, str):
                    raise ValueError("key must be a string")
                account = validate_api_key(
                    self.server.settings.clawby_base_url,
                    key,
                    timeout=self.server.settings.request_timeout,
                )
                with self.server.key_lock:
                    self.server.store.save_provider_credentials(
                        key.strip(),
                        account["plan"],
                        account["rate_per_min"],
                    )
                    self.server.runtime_api_key = key.strip()
                    self.server.runtime_plan = account["plan"]
                    self.server.runtime_rate_per_min = account["rate_per_min"]
                    self.server.runtime_key_persisted = True
                self._json(
                    {
                        "ok": True,
                        "has_api_key": True,
                        "key_persisted": True,
                        "plan": account["plan"],
                        "rate_per_min": account["rate_per_min"],
                    }
                )
            except (ValueError, ProviderError) as exc:
                self._json(
                    {"error": str(exc)},
                    HTTPStatus.BAD_REQUEST,
                )
            except OSError:
                self._json(
                    {"error": "本机 Key 保存失败，请检查数据目录权限"},
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                )
            return
        if path == "/api/ticker/validate":
            try:
                self._require_local_json()
                payload = self._read_json()
                symbol = normalize_symbol(str(payload.get("symbol") or ""))
                with self.server.key_lock:
                    api_key = self.server.runtime_api_key
                    rate_per_min = self.server.runtime_rate_per_min
                if not api_key:
                    raise ValueError("请先连接数据源，再验证手动输入的股票")
                client = ClawbyClient(
                    self.server.settings.clawby_base_url,
                    api_key,
                    self.server.settings.cache_dir,
                    timeout=self.server.settings.request_timeout,
                    cache_ttl_seconds=self.server.settings.cache_ttl_seconds,
                    max_calls=1,
                    rate_per_min=rate_per_min or None,
                )
                quote_payload, meta = client.relay(
                    "Quote for a given stock",
                    {"symbol": f"US:{symbol}"},
                    include_meta=True,
                )
                result = validated_quote(quote_payload, symbol)
                result["cached"] = bool(meta.get("cached"))
                self._json(result)
            except (ValueError, ProviderError) as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return
        if path != "/api/scan":
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            self._require_local_json()
            payload = self._read_json()
            notify = bool(payload.get("notify", False))
            refresh = bool(payload.get("refresh", False))
            with self.server.key_lock:
                api_key = self.server.runtime_api_key
            if not api_key:
                raise ValueError("请先在页面输入并验证 Clawby Key")
            preferences = self.server.store.load_preferences()
            watchlist_count = len(self.server.store.load_watchlist())
            request_budget = (
                max(1, watchlist_count * 8)
                if preferences["call_budget_mode"] == "auto"
                else preferences["custom_call_budget"]
            )
            hard_budget = self.server.settings.max_calls_per_scan
            if request_budget > hard_budget:
                raise ValueError(
                    f"本轮预计 {request_budget} 次请求，超过服务端安全上限 "
                    f"{hard_budget}；请缩小本轮名单或由管理员调整 "
                    "CLAWBY_MAX_CALLS_PER_SCAN"
                )
            if not self.server.scan_lock.acquire(blocking=False):
                self._json(
                    {"error": "A scan is already running"},
                    HTTPStatus.CONFLICT,
                )
                return
            try:
                result = self.server.scanner.scan(
                    force_refresh=refresh,
                    api_key=api_key,
                    max_calls=request_budget,
                    rate_per_min=self.server.runtime_rate_per_min or None,
                )
                sent = (
                    notify_alerts(
                        result,
                        self.server.settings,
                        self.server.store,
                    )
                    if notify
                    else []
                )
                result["notifications_sent"] = sent
                result["request_budget"] = request_budget
                self._json(result)
            finally:
                self.server.scan_lock.release()
        except ValueError as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            self._json(
                {"error": f"Scan failed: {str(exc)[:300]}"},
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if path != "/api/key":
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            self._require_local_json()
            self._read_json()
            with self.server.key_lock:
                self.server.store.clear_provider_credentials()
                self.server.runtime_api_key = ""
                self.server.runtime_plan = ""
                self.server.runtime_rate_per_min = 0
                self.server.runtime_key_persisted = False
            self._json(
                {"ok": True, "has_api_key": False, "key_persisted": False}
            )
        except ValueError as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def do_PUT(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/preferences":
            try:
                self._require_local_json()
                payload = self._read_json()
                self._json(
                    self.server.store.save_preferences(
                        payload,
                        max_call_budget=self.server.settings.max_calls_per_scan,
                    )
                )
            except ValueError as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return
        if path != "/api/watchlist":
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            self._require_local_json()
            payload = self._read_json()
            symbols = payload.get("symbols")
            if not isinstance(symbols, list):
                raise ValueError("symbols must be a list")
            saved = self.server.store.save_watchlist(symbols)
            self._json({"symbols": saved})
        except ValueError as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 64_000:
            raise ValueError("Invalid JSON request size")
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Request body must be valid JSON") from None
        if not isinstance(payload, dict):
            raise ValueError("Request JSON must be an object")
        return payload

    def _require_local_json(self) -> None:
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0]
        if content_type != "application/json":
            raise ValueError("Content-Type must be application/json")
        origin = self.headers.get("Origin", "")
        if origin:
            parsed = urlparse(origin)
            host = self.headers.get("Host", "")
            if parsed.netloc != host or parsed.scheme not in {"http", "https"}:
                raise ValueError("Cross-origin writes are not allowed")

    def _serve_static(self, request_path: str) -> None:
        relative = request_path.lstrip("/") or "index.html"
        if ".." in Path(relative).parts:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        file_path = (WEB_ROOT / relative).resolve()
        try:
            file_path.relative_to(WEB_ROOT.resolve())
        except ValueError:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if not file_path.exists() or not file_path.is_file():
            file_path = WEB_ROOT / "index.html"
        content = file_path.read_bytes()
        content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def _json(self, payload: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)


def serve(host: str, port: int, settings: Settings | None = None) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("v0.1 only supports loopback binding")
    settings = settings or Settings.load()
    store = Store(settings.data_dir)
    scanner = Scanner(settings, store)
    server = RadarHTTPServer((host, port), settings, store, scanner)
    print(f"US Crowding Radar: http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
