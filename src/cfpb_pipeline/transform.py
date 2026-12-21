"""Raw CFPB rows -> clean, typed rows, using the SAME SQL as the CF-3 bulk load."""
import re

import duckdb
import pandas as pd

from cfpb_pipeline.config import CLEAN_SQL, REF_DIR

# The raw column names the cleaning SQL expects (the bulk-download CSV headers), keyed by
# their normalised form. The API may spell headers differently ("date_received", "timely").
CANONICAL = {
    "date_received": "Date received", "product": "Product", "sub_product": "Sub-product",
    "issue": "Issue", "sub_issue": "Sub-issue", "company_public_response": "Company public response",
    "company": "Company", "state": "State", "zip_code": "ZIP code", "tags": "Tags",
    "submitted_via": "Submitted via", "date_sent_to_company": "Date sent to company",
    "company_response_to_consumer": "Company response to consumer",
    "company_response": "Company response to consumer",
    "timely_response": "Timely response?", "timely": "Timely response?",
    "complaint_id": "Complaint ID",
}

TO_DATE_MACRO = """
CREATE OR REPLACE TEMP MACRO to_date(x) AS
    coalesce(try_cast(x AS DATE),
             CAST(try_strptime(x, '%m/%d/%Y') AS DATE),
             CAST(try_strptime(x, '%m/%d/%y') AS DATE),
             try_cast(left(x, 10) AS DATE));
"""


class MissingColumnsError(ValueError):
    """The source did not provide a column the cleaning step needs."""


def normalise(name: str) -> str:
    """'Timely response?' -> 'timely_response', 'Sub-product' -> 'sub_product'."""
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def map_columns(columns: list[str]) -> dict[str, str]:
    """Map whatever headers the source used onto the canonical names; fail loudly if any is missing."""
    renames = {c: CANONICAL[normalise(c)] for c in columns if normalise(c) in CANONICAL}
    missing = set(CANONICAL.values()) - set(renames.values())
    if missing:
        raise MissingColumnsError(f"Source is missing expected columns: {sorted(missing)}")
    return renames


def create_clean_view(con: duckdb.DuckDBPyConnection, raw_table: str, window_start: str, window_end: str) -> None:
    """Create the view `complaints_clean` over `raw_table` (all-text columns, any header style)
    using the CF-3 cleaning SQL. Nothing is materialised, so it also works on the full history."""
    columns = [r[0] for r in con.execute(f"DESCRIBE {raw_table}").fetchall()]
    select = ", ".join(f'"{src}" AS "{dst}"' for src, dst in map_columns(columns).items())
    con.execute(f"CREATE OR REPLACE VIEW complaints AS SELECT {select} FROM {raw_table}")
    con.execute(TO_DATE_MACRO)
    con.register("product_groups", pd.read_csv(REF_DIR / "product_groups.csv"))
    con.register("company_groups", pd.read_csv(REF_DIR / "company_groups.csv"))
    con.execute(f"SET VARIABLE window_start = DATE '{window_start}'")
    con.execute(f"SET VARIABLE window_end = DATE '{window_end}'")
    con.execute(CLEAN_SQL.read_text(encoding="utf-8"))


def clean(con: duckdb.DuckDBPyConnection, raw_table: str, window_start: str, window_end: str) -> int:
    """Clean `raw_table` into a de-duplicated table `delta`. Returns the number of clean rows."""
    create_clean_view(con, raw_table, window_start, window_end)
    # A complaint can appear more than once in one download: keep one row per ID.
    con.execute("""CREATE OR REPLACE TABLE delta AS
                   SELECT * FROM complaints_clean
                   QUALIFY row_number() OVER (PARTITION BY complaint_id ORDER BY received_date DESC) = 1""")
    return con.execute("SELECT count(*) FROM delta").fetchone()[0]
