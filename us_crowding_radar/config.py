from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = PACKAGE_ROOT.parent


def project_home() -> Path:
    override = os.environ.get("US_CROWDING_RADAR_HOME", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if (SOURCE_ROOT / "pyproject.toml").exists():
        return SOURCE_ROOT
    return Path.home() / ".us-crowding-radar"


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key and key not in os.environ:
            os.environ[key] = value.strip().strip("\"'")


@dataclass(frozen=True)
class Settings:
    home: Path
    data_dir: Path
    cache_dir: Path
    clawby_base_url: str
    clawby_api_key: str
    request_timeout: float
    cache_ttl_seconds: int
    max_calls_per_scan: int
    notify_provider: str
    notify_base_url: str
    notify_key: str
    notify_target: str
    alert_score_threshold: float
    alert_cooldown_hours: float

    @classmethod
    def load(cls) -> "Settings":
        home = project_home()
        load_env_file(home / ".env")
        data_dir = home / "data"
        cache_dir = data_dir / "cache"
        data_dir.mkdir(parents=True, exist_ok=True)
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cls(
            home=home,
            data_dir=data_dir,
            cache_dir=cache_dir,
            clawby_base_url=os.environ.get(
                "CLAWBY_BASE_URL", "https://api.openclawby.com"
            ).rstrip("/"),
            clawby_api_key=os.environ.get("CLAWBY_API_KEY", "").strip(),
            request_timeout=float(os.environ.get("CLAWBY_TIMEOUT", "15")),
            cache_ttl_seconds=int(os.environ.get("CLAWBY_CACHE_TTL", "900")),
            max_calls_per_scan=int(os.environ.get("CLAWBY_MAX_CALLS_PER_SCAN", "240")),
            notify_provider=os.environ.get("NOTIFY_PROVIDER", "none").strip().lower(),
            notify_base_url=os.environ.get("NOTIFY_BASE_URL", "").strip(),
            notify_key=os.environ.get("NOTIFY_KEY", "").strip(),
            notify_target=os.environ.get(
                "NOTIFY_TARGET", "us-crowding-radar"
            ).strip(),
            alert_score_threshold=float(
                os.environ.get("ALERT_SCORE_THRESHOLD", "70")
            ),
            alert_cooldown_hours=float(
                os.environ.get("ALERT_COOLDOWN_HOURS", "6")
            ),
        )
