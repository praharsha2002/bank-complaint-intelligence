"""CF-3: turn the raw CFPB table into one clean, typed Parquet file for analysis.

Applies the 8 cleaning decisions from docs/data_dictionary.md:
  window Jan 2021 - Nov 2026, product renames mapped, bank groups, Tampa Bay flag,
  negative timing blanked, relief / timely / tag flags.

Reads:   data/cfpb.duckdb (CF-1), ref/product_groups.csv, ref/company_groups.csv,
         sql/clean/complaints_clean.sql
Writes:  data/clean/complaints_clean.parquet (git-ignored), reports/cleaning_summary.md

Usage:  python src/clean_complaints.py
"""
from pathlib import Path

import duckdb
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
DB = REPO / "data" / "cfpb.duckdb"
CLEAN_SQL = REPO / "sql" / "clean" / "complaints_clean.sql"
OUT = REPO / "data" / "clean" / "complaints_clean.parquet"
REPORT = REPO / "reports" / "cleaning_summary.md"

WINDOW_START = "2021-01-01"
WINDOW_END = "2026-11-30"      # last complete month (Dec 2026 was partial in CF-2)
# Every product name renamed in 2023 (CF-2): none may survive un-mapped.
RENAMED_PRODUCTS = [
    "Credit reporting, credit repair services, or other personal consumer reports",
    "Credit reporting or other personal consumer reports",
    "Debt or credit management",
    "Credit card or prepaid card",
    "Credit card",
    "Prepaid card",
    "Payday loan, title loan, or personal loan",
    "Payday loan, title loan, personal loan, or advance loan",
]
PEER_BANKS = ["Capital One", "JPMorgan Chase", "Bank of America", "Wells Fargo", "Citibank"]

MACRO = """
CREATE OR REPLACE TEMP MACRO to_date(x) AS
    coalesce(try_cast(x AS DATE), CAST(try_strptime(x, '%m/%d/%Y') AS DATE));
"""


def one(con, sql: str):
    """Run a query that returns a single value."""
    return con.execute(sql).fetchone()[0]


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    (REPO / "data" / "tmp").mkdir(exist_ok=True)
    con.execute(f"SET temp_directory = '{(REPO / 'data' / 'tmp').as_posix()}'")  # spill space for big jobs
    con.execute(MACRO)

    # 1. Mapping tables: small CSVs read with pandas, then registered so SQL can JOIN them.
    products = pd.read_csv(REPO / "ref" / "product_groups.csv")
    companies = pd.read_csv(REPO / "ref" / "company_groups.csv")
    con.register("product_groups", products)
    con.register("company_groups", companies)

    # 2. The cleaning logic lives in SQL; Python sets the window and runs it.
    con.execute(f"SET VARIABLE window_start = DATE '{WINDOW_START}'")
    con.execute(f"SET VARIABLE window_end = DATE '{WINDOW_END}'")
    con.execute(CLEAN_SQL.read_text(encoding="utf-8"))

    # 3. Quality checks: stop if any fails, so bad data never reaches the dashboards.
    raw_total = one(con, "SELECT count(*) FROM complaints")
    expected = one(con, f"""SELECT count(*) FROM complaints
                            WHERE to_date("Date received") BETWEEN DATE '{WINDOW_START}' AND DATE '{WINDOW_END}'""")
    clean = one(con, "SELECT count(*) FROM complaints_clean")
    bank_rows = dict(con.execute("""SELECT company_group, count(*) FROM complaints_clean
                                    GROUP BY 1""").fetchall())
    old_names_left = con.execute(
        "SELECT count(*) FROM complaints_clean WHERE list_contains($names, product_group)",
        {"names": RENAMED_PRODUCTS}).fetchone()[0]
    checks = [
        ("Rows in window kept (raw = clean)", expected == clean, f"{expected:,} = {clean:,}"),
        ("Complaint IDs unique", one(con, "SELECT count(*) - count(DISTINCT complaint_id) FROM complaints_clean") == 0, "0 duplicates expected"),
        ("No missing received dates", one(con, "SELECT count(*) FROM complaints_clean WHERE received_date IS NULL") == 0, "0 expected"),
        ("All 5 peer banks present", all(bank_rows.get(b, 0) > 0 for b in PEER_BANKS),
         ", ".join(f"{b}: {bank_rows.get(b, 0):,}" for b in PEER_BANKS)),
        ("Old product names all mapped", old_names_left == 0, f"{old_names_left:,} unmapped rows"),
    ]
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  ({detail})")
    if not all(ok for _, ok, _ in checks):
        raise SystemExit("A quality check failed: fix it before writing the clean file.")

    # 4. Write the clean file (Parquet: typed, compressed, fast for every later tool).
    OUT.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY (SELECT * FROM complaints_clean) TO '{OUT.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    written = one(con, f"SELECT count(*) FROM read_parquet('{OUT.as_posix()}')")
    size_mb = OUT.stat().st_size / 1_000_000
    print(f"Wrote {OUT.relative_to(REPO)}: {written:,} rows, {size_mb:,.1f} MB")
    if written != clean:
        raise SystemExit("Row count in the Parquet file does not match: investigate before continuing.")

    # 5. Summary report for GitHub.
    pq = f"read_parquet('{OUT.as_posix()}')"
    groups = con.execute(f"""SELECT company_group, count(*) AS complaints,
                                    round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
                             FROM {pq} GROUP BY 1 ORDER BY 2 DESC""").fetchall()
    product_groups = con.execute(f"""SELECT product_group, count(*) AS complaints
                                     FROM {pq} WHERE NOT is_credit_bureau
                                     GROUP BY 1 ORDER BY 2 DESC""").fetchall()
    flags = con.execute(f"""SELECT count(*) FILTER (WHERE days_to_company IS NULL),
                                   count(*) FILTER (WHERE is_tampa_bay),
                                   count(*) FILTER (WHERE is_older_american),
                                   count(*) FILTER (WHERE is_servicemember),
                                   count(*) FILTER (WHERE NOT is_us_state OR state IS NULL)
                            FROM {pq}""").fetchone()
    columns = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {pq}").fetchall()]

    lines = [
        "# CF-3: Cleaning summary",
        "",
        f"- **Window:** {WINDOW_START} to {WINDOW_END}",
        f"- **Raw rows:** {raw_total:,} → **clean rows in window:** {clean:,}",
        f"- **Output:** `data/clean/complaints_clean.parquet` ({size_mb:,.1f} MB, {len(columns)} columns)",
        f"- **Columns:** {', '.join(columns)}",
        "",
        "## Quality checks",
        "| Check | Result | Detail |",
        "|---|---|---|",
        *[f"| {n} | {'PASS' if ok else 'FAIL'} | {d} |" for n, ok, d in checks],
        "",
        "## Complaints by company group",
        "| Company group | Complaints | % |",
        "|---|---|---|",
        *[f"| {g} | {c:,} | {p} |" for g, c, p in groups],
        "",
        "## Complaints by product group (excluding credit bureaus)",
        "| Product group | Complaints |",
        "|---|---|",
        *[f"| {g} | {c:,} |" for g, c in product_groups],
        "",
        "## Flags",
        "| Flag | Complaints |",
        "|---|---|",
        f"| Timing blank (negative or missing days to company) | {flags[0]:,} |",
        f"| Tampa Bay (FL, ZIP 335/336/337/346) | {flags[1]:,} |",
        f"| Older American | {flags[2]:,} |",
        f"| Servicemember | {flags[3]:,} |",
        f"| Outside the 50 states + DC, or blank state | {flags[4]:,} |",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {REPORT.relative_to(REPO)}")


if __name__ == "__main__":
    main()