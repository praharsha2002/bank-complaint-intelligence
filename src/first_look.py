"""CF-1: first look at the CFPB Consumer Complaint Database with DuckDB.

Loads data/raw/complaints.csv (several GB) once into a local DuckDB database file
(data/cfpb.duckdb), then prints: row count, columns, date range, complaints per year,
top products and top companies. Also writes reports/first_look.md.

Usage:  python src/first_look.py
"""
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parent.parent
CSV = REPO / "data" / "raw" / "complaints.csv"
REPORT = REPO / "reports" / "first_look.md"
DB = REPO / "data" / "cfpb.duckdb"   # local database file (git-ignored)

# all_varchar: read every column as text first (safest for a huge, messy file);
# we cast only the columns we need. Column names with spaces/"?" need double quotes.
SOURCE = (f"read_csv('{CSV.as_posix()}', header=true, all_varchar=true, "
          """delim=',', quote='"', escape='"', max_line_size=10000000)""")
# Dates should be YYYY-MM-DD; the fallback also accepts MM/DD/YYYY just in case.
RECEIVED = """coalesce(try_cast("Date received" AS DATE),
                       CAST(try_strptime("Date received", '%m/%d/%Y') AS DATE))"""


def main() -> None:
    # Load the CSV ONCE into a DuckDB database file. Later runs reuse it (fast).
    con = duckdb.connect(str(DB))
    tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
    if "complaints" not in tables:
        print("Loading the CSV into DuckDB (first run only, a few minutes)...")
        con.execute(f"CREATE TABLE complaints AS SELECT * FROM {SOURCE}")

    rows = con.execute("SELECT count(*) FROM complaints").fetchone()[0]
    columns = [r[0] for r in con.execute("DESCRIBE complaints").fetchall()]
    first, last, bad_dates = con.execute(
        f"SELECT min({RECEIVED}), max({RECEIVED}), count(*) FILTER (WHERE {RECEIVED} IS NULL) FROM complaints"
    ).fetchone()

    by_year = con.execute(f"""
        SELECT year({RECEIVED}) AS year, count(*) AS complaints
        FROM complaints GROUP BY 1 ORDER BY 1
    """).fetchall()

    top_products = con.execute("""
        SELECT "Product" AS product, count(*) AS complaints,
               round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
        FROM complaints GROUP BY 1 ORDER BY 2 DESC LIMIT 10
    """).fetchall()

    top_companies = con.execute("""
        SELECT "Company" AS company, count(*) AS complaints,
               round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
        FROM complaints GROUP BY 1 ORDER BY 2 DESC LIMIT 15
    """).fetchall()

    lines = [
        "# CF-1: First look at the CFPB complaint data",
        "",
        f"- **Rows:** {rows:,}",
        f"- **Columns ({len(columns)}):** " + ", ".join(columns),
        f"- **Date range:** {first} to {last} (unreadable dates: {bad_dates:,})",
        "",
        "## Complaints per year",
        "| Year | Complaints |",
        "|---|---|",
        *[f"| {y} | {c:,} |" for y, c in by_year],
        "",
        "## Top 10 products",
        "| Product | Complaints | % |",
        "|---|---|---|",
        *[f"| {p} | {c:,} | {pct} |" for p, c, pct in top_products],
        "",
        "## Top 15 companies",
        "| Company | Complaints | % |",
        "|---|---|---|",
        *[f"| {co} | {c:,} | {pct} |" for co, c, pct in top_companies],
        "",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    con.close()


if __name__ == "__main__":
    main()
