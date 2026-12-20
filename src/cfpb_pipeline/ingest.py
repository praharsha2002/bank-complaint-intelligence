"""Extract: download complaints from the CFPB API into the bronze layer, one CSV per received day."""
import datetime as dt
import logging
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)


def lookback_days(run_date: dt.date, lookback: int) -> list[dt.date]:
    """The days to (re)download, oldest first: run_date - lookback ... run_date."""
    return [run_date - dt.timedelta(days=offset) for offset in range(lookback, -1, -1)]


def day_params(day: dt.date) -> dict[str, str]:
    """API query for ONE received day. The API's date_received_max is INCLUSIVE (found in CF-8),
    so min = max = the same day."""
    return {"date_received_min": day.isoformat(), "date_received_max": day.isoformat(),
            "format": "csv", "no_aggs": "true"}


def bronze_dir(base: Path, run_date: dt.date) -> Path:
    return base / f"run_date={run_date.isoformat()}"


def http_session() -> requests.Session:
    """Retries temporary failures (429 / 5xx) with exponential backoff."""
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET"])
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "bank-complaint-intelligence portfolio pipeline (educational use)"
    return session


def download_day(session: requests.Session, api_url: str, day: dt.date, out_file: Path) -> None:
    response = session.get(api_url, params=day_params(day), timeout=300)
    response.raise_for_status()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_file.with_suffix(".part")
    tmp.write_bytes(response.content)            # write to .part, then rename: no half files
    tmp.replace(out_file)
    log.info("  %s: %s bytes", day, f"{len(response.content):,}")


def extract(api_url: str, base: Path, run_date: dt.date, lookback: int, pause_seconds: float = 1.0) -> Path:
    run_dir = bronze_dir(base, run_date)
    session = http_session()
    for day in lookback_days(run_date, lookback):
        download_day(session, api_url, day, run_dir / f"received_date={day.isoformat()}.csv")
        time.sleep(pause_seconds)                # be polite to a public government API
    return run_dir