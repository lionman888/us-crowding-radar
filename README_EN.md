# US Crowding Radar

[简体中文](README.md) | [English](README_EN.md)

[![CI](https://github.com/lionman888/us-crowding-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/lionman888/us-crowding-radar/actions/workflows/ci.yml)

A local-first, read-only, and explainable crowding-risk monitor for US equities.

It does not predict price direction or execute trades. It organizes short interest, borrow fees, dark-pool activity, options structure, and Reddit attention into an inspectable crowding score. Fails-to-deliver data remains background context until a reliable volume or float denominator is available. Every component retains its raw value, source timestamp, cache status, data age, coverage, and missing-data reason.

![US Crowding Radar dashboard](docs/assets/dashboard.png)

This project is currently a public beta. Scores organize market data and highlight crowding risk; they are not investment advice.

## Features

- A US equity watchlist with no product-level hard cap. The default 30-symbol threshold is a configurable capacity warning and does not block saving.
- Quick-add popular symbols and four convenience templates: Magnificent Seven, AI / Semiconductors, Crypto-related, and High-volatility. Templates are configuration shortcuts, not investment recommendations.
- Manually entered symbols are checked through the quote interface for a matching symbol, company name, and usable quote response before they can be saved.
- A read-only Clawby adapter with an explicit interface allowlist. After the first successful dashboard validation, the Key is stored locally in `data/provider_credentials.json` with file mode `600`. CLI automation can read it from the environment instead.
- A configuration center for the watchlist warning threshold and either automatic per-scan budgeting, calculated at up to eight calls per symbol, or a custom request budget. The UI cannot bypass the server safety limit.
- A default CLI safety ceiling of 240 remote calls per scan, configurable through the environment, with a 15-minute default cache.
- Five scoring dimensions: short interest, borrow cost, dark-pool imbalance, options structure, and community attention. FTD is shown as a sixth background dimension but is not currently scored.
- The detail view expands the IB borrow rate into a short carrying-cost card with 1-day, 7-day, and 30-day estimates per $10,000 short, alongside explicit broker, dividend, commission, and rate-change limitations.
- Separate short-side, long-side, and two-sided crowding directions.
- Results below 40% coverage are marked `Insufficient data`. Results below 70% coverage, or with fewer than two valid core dimensions among short interest, borrow cost, and options, are marked `Pending verification`.
- A local HTML dashboard with filters, search, details, onboarding, and watchlist management. It supports one-click Simplified Chinese / fully English switching and remembers the preference in the current browser.
- Scanning is unavailable until a Clawby Key passes the official `/api/account` check.
- Bark and generic Webhook alert adapters with score thresholds and cooldown deduplication.
- A platform-neutral CLI and `SKILL.md` entry points for Codex, Claude Code, OpenClaw, and Hermes.

## Quick Start

Only Python 3.10 or newer is required. There are no third-party runtime dependencies.

```bash
git clone https://github.com/lionman888/us-crowding-radar.git
cd us-crowding-radar
python3 -m us_crowding_radar serve
```

Open `http://127.0.0.1:8786`. Existing results and the watchlist remain visible without a Key; only a new scan requires a Key for the currently supported data provider. After the first successful validation, the dashboard stores the Key in a dedicated local credential file and restores it after upgrades, service restarts, and computer restarts. `Disconnect data source` removes that file.

Use the `ZH / EN` control in the header, or the same control in the first-run guide, to switch between Simplified Chinese and a fully English interface. The preference stays in the current browser and is not uploaded to the server.

Users without a Key can follow the links in the dashboard to [Clawby on X](https://x.com/openclawby) or the [Clawby website](https://www.openclawby.com/).

A fresh installation starts with an empty watchlist. The first visit opens a three-step guide: connect a data source, add at least one stock, and run the first scan. Once the Key and watchlist are ready, the page automatically starts the first live scan. Clearing the watchlist causes the setup prompt to return on the next visit.

Popular tags and templates use a built-in list and do not make remote calls when clicked. An unfamiliar manually entered symbol requires a connected data source and one `Quote for a given stock` request for validation. Template additions must still be saved before the first live scan starts.

For CLI and automation, use environment variables:

```bash
cp .env.example .env
# Set CLAWBY_API_KEY in .env. The file is ignored by Git.
python3 -m us_crowding_radar doctor
python3 -m us_crowding_radar scan
python3 -m us_crowding_radar scan --refresh
```

You can also install the command:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
us-crowding-radar serve
```

See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for workstation, Linux service, and SSH tunnel deployment.

## CLI

```bash
python3 -m us_crowding_radar doctor
python3 -m us_crowding_radar watchlist list
python3 -m us_crowding_radar watchlist add GME --label GameStop
python3 -m us_crowding_radar watchlist remove GME
python3 -m us_crowding_radar scan
python3 -m us_crowding_radar scan --refresh
python3 -m us_crowding_radar scan --notify
python3 -m us_crowding_radar serve --port 8786
```

## Data Interfaces

Live scans may call only the following Clawby relay interfaces:

- `Quote for a given stock`
- `Daily Short Interest for a given stock`
- `Cost-to-borrow from Interactive Brokers`
- `FTDs for a given stock`
- `Dark Pool Prints (trades) summary for a given stock`
- `List of option contracts`
- `Option chain summary (max pain, ITM/OTM)`
- `Daily Reddit mention counts for a given stock`

Symbols are converted to `US:TICKER` for Clawby requests. Dark-pool queries use the latest weekday. Options queries first request valid contracts and then select the nearest future expiration. Provider documentation states that standard quotes may be delayed by 30 minutes, so the UI does not label them as real-time prices.

The web watchlist has no fixed symbol limit. Larger lists take longer and consume more provider calls. Automatic budgeting uses `number of symbols × up to eight requests`; users who need tighter control can select a custom budget. The warning threshold does not truncate the list. Every scan remains subject to the server-side `CLAWBY_MAX_CALLS_PER_SCAN` limit. If a complete forced refresh cannot fit within the budget, it stops before making any remote request.

Provider parameters and response structures can drift. Redacted fixtures capture the observed Clawby response contracts. A non-empty response that lacks required fields produces an explicit `contract mismatch` instead of silently contributing to a score. API Keys are never written to the cache.

Clawby's `short_interest` uses percentage points: for example, `0.72` means `0.72%` and is not multiplied by 100. Only legacy ratio-style aliases are converted from `0-1` ratios to percentages. Old results are invalidated when the scoring version changes.

Manual web scans bypass the local cache and request fresh remote data. CLI scans use the 15-minute cache by default; `--refresh` explicitly forces remote refresh.

## Scoring Boundary

The crowding score is an internal, explainable rule set. It is not an official Clawby metric or a model prediction. Current weights:

| Dimension | Weight |
| --- | ---: |
| Short interest and days to cover | 25% |
| Short carrying cost (IB borrow fee) | 20% |
| Dark-pool bid/mid/ask imbalance | 25% |
| Put/Call and Max Pain tension | 20% |
| Reddit mention volume and daily change | 10% |

FTD is not currently weighted. Only dimensions that return data and pass their field contracts enter the weighted score; coverage is displayed separately. Declining Reddit attention is shown as `attention cooling`, adds no score, and does not determine long/short direction. See [`docs/SCORING.md`](docs/SCORING.md) for thresholds, direction rules, and limitations.

## Notifications

```bash
NOTIFY_PROVIDER=bark
NOTIFY_BASE_URL=https://api.day.app
NOTIFY_KEY=
NOTIFY_TARGET=us-crowding-radar
ALERT_SCORE_THRESHOLD=70
ALERT_COOLDOWN_HOURS=6
```

`NOTIFY_PROVIDER=webhook` is also supported. In addition to the score threshold, alerts require at least 70% coverage, at least two valid core dimensions, a passing confidence state, and non-stale core data. Real Bark and Webhook delivery requires the user's own configuration; default tests do not send external notifications.

## Agent Compatibility

The core remains the same Python CLI and local HTTP service. Agent Skills do not reimplement collection or scoring:

- `skills/us-crowding-radar/`: Hermes tap and OpenClaw workspace.
- `.agents/skills/us-crowding-radar/`: Codex and OpenClaw project discovery.
- `.claude/skills/us-crowding-radar/`: Claude Code project Skill.

The four platforms do not share identical permission systems. These Skills describe a common workflow and do not claim full plugin-system equivalence.

## Tests

```bash
python3 -m unittest discover -s tests -v
node --check us_crowding_radar/web/app.js
python3 -m compileall -q us_crowding_radar
python3 scripts/release_check.py
```

Default tests use local fixtures or mocks and do not call Clawby, Bark, or Webhook. Live integration tests must be recorded separately.

## Security

- The service binds to the loopback interface by default and only permits loopback hosts.
- The browser uses a password-style Key field and never echoes the Key. After validation through the official account endpoint, it is written only to the Git-ignored `data/provider_credentials.json` with mode `600`; it is not included in cache files, scan history, or API responses.
- Without a validated Key, the scan button is disabled and scan requests are rejected, while existing results and the watchlist remain readable.
- Empty-watchlist scans are rejected. A fresh installation does not write sample stocks.
- The status endpoint returns only connection state and plan name, never the Key itself.
- All provider calls pass through an explicit read-only allowlist.
- The project contains no brokerage, order, wallet, private-key, or trade-execution connector.
- `.env`, cache files, scan history, notification state, and local credentials are ignored by Git.

## Known Limitations

- Scoring thresholds are first-version research rules and have not been validated by historical backtesting or returns analysis.
- A formal US market holiday calendar is not yet integrated; the dark-pool date currently skips weekends only.
- Provider response fields can drift and may require additional mappings after a live scan.
- Manual symbol validation confirms that the current provider returns a matching symbol and quote record; it does not confirm real-time tradability. Provider documentation states that standard quotes may be delayed by 30 minutes.
- Built-in popular tags and templates are not individually validated when clicked. They are local configuration shortcuts, not stock selections or investment recommendations.
- FTD currently lacks a reliable ADV or float denominator. Raw FTD context is displayed but does not enter the total score, direction, or alerts.
- Options coverage depends on an available contract list. Missing future expirations lower coverage.
- Reddit attention measures discussion crowding, not sentiment direction or information quality.
- Large watchlists have not undergone sustained load testing. Practical scale depends on provider plan limits, response times, and local network conditions.
- The local credential file relies on operating-system account access and mode `600`; it is not an encrypted system keychain. Shared accounts, ephemeral containers, and high-security deployments should use environment variables or an external secret manager.

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md) before opening an Issue or Pull Request. Never publish a real Key, cache, scan history, or unredacted provider response.

## License

This project is licensed under the [MIT License](LICENSE).
