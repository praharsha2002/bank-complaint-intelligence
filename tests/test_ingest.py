"""Extraction parameters. test_one_day_per_request guards the CF-8 bug: the API's
date_received_max is inclusive, so min must equal max for a one-day request."""
import datetime as dt
from pathlib import Path

from cfpb_pipeline.ingest import bronze_dir, day_params, lookback_days


def test_one_day_per_request():
    params = day_params(dt.date(2026, 12, 19))
    assert params["date_received_min"] == params["date_received_max"] == "2026-12-19"
    assert params["format"] == "csv"


def test_lookback_window_is_inclusive_and_ordered():
    days = lookback_days(dt.date(2026, 12, 20), 30)
    assert len(days) == 31
    assert days[0] == dt.date(2026, 11, 20)
    assert days[-1] == dt.date(2026, 12, 20)
    assert days == sorted(days)


def test_zero_lookback_is_just_the_run_date():
    assert lookback_days(dt.date(2026, 1, 1), 0) == [dt.date(2026, 1, 1)]


def test_bronze_folder_is_partitioned_by_run_date():
    assert bronze_dir(Path("data/bronze"), dt.date(2026, 12, 20)) == Path("data/bronze/run_date=2026-12-20")