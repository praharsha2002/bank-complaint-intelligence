"""Settings come from environment variables (a local .env file, Docker Compose or CI):
no secrets or machine-specific values in code."""
import os
from dataclasses import dataclass
from pathlib import Path

import psycopg
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parents[2]
BRONZE_DIR = REPO / "data" / "bronze"
REF_DIR = REPO / "ref"
CLEAN_SQL = REPO / "sql" / "clean" / "complaints_clean.sql"

load_dotenv(REPO / ".env")          # does nothing if .env is absent (CI, Airflow)

DEFAULT_API_URL = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"


@dataclass(frozen=True)
class Settings:
    warehouse_host: str
    warehouse_port: int
    warehouse_db: str
    warehouse_user: str
    warehouse_password: str
    api_url: str
    lookback_days: int
    window_start: str = "2021-01-01"


def get_settings() -> Settings:
    return Settings(
        warehouse_host=os.getenv("WAREHOUSE_HOST", "localhost"),
        warehouse_port=int(os.getenv("WAREHOUSE_PORT", "5434")),
        warehouse_db=os.environ["WAREHOUSE_DB"],
        warehouse_user=os.environ["WAREHOUSE_USER"],
        warehouse_password=os.environ["WAREHOUSE_PASSWORD"],
        api_url=os.getenv("CFPB_API_URL", DEFAULT_API_URL),
        lookback_days=int(os.getenv("LOOKBACK_DAYS", "30")),
    )


def connect(settings: Settings | None = None, autocommit: bool = False) -> psycopg.Connection:
    s = settings or get_settings()
    return psycopg.connect(host=s.warehouse_host, port=s.warehouse_port, dbname=s.warehouse_db,
                           user=s.warehouse_user, password=s.warehouse_password,
                           autocommit=autocommit)