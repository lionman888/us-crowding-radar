from __future__ import annotations

import argparse
import json
import sys

from .config import Settings
from .notifications import notify_alerts
from .scanner import Scanner
from .server import serve
from .store import Store


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="us-crowding-radar",
        description="Explainable US equity crowding-risk monitor.",
    )
    subparsers = parser.add_subparsers(dest="command")

    serve_parser = subparsers.add_parser("serve", help="Start the local dashboard")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8786)

    scan_parser = subparsers.add_parser("scan", help="Run one scan")
    scan_parser.add_argument("--notify", action="store_true")
    scan_parser.add_argument(
        "--refresh",
        action="store_true",
        help="Bypass the local cache and request fresh provider data",
    )

    subparsers.add_parser("doctor", help="Check local configuration")

    watchlist = subparsers.add_parser("watchlist", help="Manage the watchlist")
    watch_sub = watchlist.add_subparsers(dest="watch_command", required=True)
    watch_sub.add_parser("list")
    add_parser = watch_sub.add_parser("add")
    add_parser.add_argument("symbol")
    add_parser.add_argument("--label", default="")
    remove_parser = watch_sub.add_parser("remove")
    remove_parser.add_argument("symbol")

    return parser


def _print_scan(payload: dict) -> None:
    print(
        f"mode={payload.get('mode')} generated_at={payload.get('generated_at')} "
        f"symbols={len(payload.get('snapshots', []))}"
    )
    for item in payload.get("snapshots", []):
        print(
            f"{item['symbol']:6} score={str(item['crowding_score']):>5} "
            f"level={item['level']} direction={item['direction']} "
            f"coverage={item['coverage']:.0f}%"
        )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "serve"
    settings = Settings.load()
    store = Store(settings.data_dir)

    try:
        if command == "serve":
            serve(args.host if args.command else "127.0.0.1", args.port if args.command else 8786, settings)
            return 0
        if command == "scan":
            payload = Scanner(settings, store).scan(
                force_refresh=args.refresh,
            )
            if args.notify:
                payload["notifications_sent"] = notify_alerts(
                    payload, settings, store
                )
            _print_scan(payload)
            return 0
        if command == "doctor":
            checks = {
                "home": str(settings.home),
                "data_dir": str(settings.data_dir),
                "clawby_key": "configured" if settings.clawby_api_key else "missing",
                "provider": settings.clawby_base_url,
                "watchlist_count": len(store.load_watchlist()),
                "notification_provider": settings.notify_provider,
                "call_limit": settings.max_calls_per_scan,
            }
            print(json.dumps(checks, ensure_ascii=False, indent=2))
            return 0 if settings.clawby_api_key else 2
        if command == "watchlist":
            items = store.load_watchlist()
            if args.watch_command == "list":
                print(json.dumps({"symbols": items}, ensure_ascii=False, indent=2))
                return 0
            symbol = args.symbol.strip().upper()
            if args.watch_command == "add":
                if not any(item["symbol"] == symbol for item in items):
                    items.append(
                        {"symbol": symbol, "label": args.label.strip() or symbol}
                    )
                saved = store.save_watchlist(items)
                print(json.dumps({"symbols": saved}, ensure_ascii=False, indent=2))
                return 0
            if args.watch_command == "remove":
                saved = store.save_watchlist(
                    [item for item in items if item["symbol"] != symbol]
                )
                print(json.dumps({"symbols": saved}, ensure_ascii=False, indent=2))
                return 0
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    parser.print_help()
    return 1
