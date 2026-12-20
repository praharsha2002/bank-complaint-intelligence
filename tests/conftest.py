"""Shared test helpers: build a tiny raw-complaints table in an in-memory DuckDB."""
import duckdb
import pytest

RAW_COLUMNS = ["Date received", "Product", "Sub-product", "Issue", "Sub-issue", "Company public response",
               "Company", "State", "ZIP code", "Tags", "Submitted via", "Date sent to company",
               "Company response to consumer", "Timely response?", "Complaint ID"]


def raw_row(**overrides) -> dict:
    """One valid raw complaint (all text, like the CSV); override any column by its snake name."""
    row = {"Date received": "2026-03-10", "Product": "Credit card", "Sub-product": "General-purpose credit card",
           "Issue": "Problem with a purchase shown on your statement", "Sub-issue": "",
           "Company public response": "", "Company": "CAPITAL ONE FINANCIAL CORPORATION", "State": "FL",
           "ZIP code": "33612", "Tags": "", "Submitted via": "Web", "Date sent to company": "2026-03-10",
           "Company response to consumer": "Closed with explanation", "Timely response?": "Yes",
           "Complaint ID": "1"}
    for key, value in overrides.items():
        column = next(c for c in RAW_COLUMNS if c.lower().replace(" ", "_").replace("-", "_").rstrip("?") == key)
        row[column] = value
    return row


@pytest.fixture
def duck():
    con = duckdb.connect()
    yield con
    con.close()


def load_raw(con, rows: list[dict], table: str = "raw") -> None:
    """Create an all-VARCHAR table from row dicts (column names kept exactly as given)."""
    columns = list(rows[0].keys())
    col_ddl = ", ".join(f'"{c}" VARCHAR' for c in columns)
    con.execute(f"CREATE OR REPLACE TABLE {table} ({col_ddl})")
    placeholders = ", ".join("?" for _ in columns)
    con.executemany(f"INSERT INTO {table} VALUES ({placeholders})", [[r[c] for c in columns] for r in rows])