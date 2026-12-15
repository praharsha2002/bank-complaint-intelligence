"""CF-4: run every analysis query in sql/analysis/ against the clean Parquet file
and write reports/analysis_results.md.

Each .sql file starts with a "-- title" line (used as the section heading) and reads
from a view called `complaints`, which points at data/clean/complaints_clean.parquet.

Usage:  python src/run_analysis.py
"""
import datetime as dt
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parent.parent
PARQUET = REPO / "data" / "clean" / "complaints_clean.parquet"
SQL_DIR = REPO / "sql" / "analysis"
REPORT = REPO / "reports" / "analysis_results.md"
MAX_ROWS = 40


def fmt(value, column: str = "") -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value) if column in ("yr", "year", "rank") or column.endswith("_rank") else f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.2f}" if column.startswith("pct_servicemember") else f"{value:,.1f}"
    if isinstance(value, (dt.date, dt.datetime)):
        return value.strftime("%Y-%m")
    return str(value).replace("|", "/").replace("\n", " ")


def to_markdown(columns: list[str], rows: list[tuple]) -> list[str]:
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(fmt(v, c) for v, c in zip(row, columns)) + " |" for row in rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        lines.append(f"\n_{len(rows) - MAX_ROWS} more rows not shown._")
    return lines


def main() -> None:
    con = duckdb.connect()   # in-memory: we only read the Parquet file
    con.execute(f"CREATE VIEW complaints AS SELECT * FROM read_parquet('{PARQUET.as_posix()}')")
    out = ["# CF-4: Analysis results",
           "",
           "Clean CFPB data, Jan 2021 to Nov 2026. Year-over-year comparisons use Jan-Nov of each year.",
           "Focal bank: Capital One; peers: JPMorgan Chase, Bank of America, Wells Fargo, Citibank.",
           ""]
    for path in sorted(SQL_DIR.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        title = sql.splitlines()[0].lstrip("- ").strip()
        print(f"Running {path.name} ...")
        result = con.execute(sql)
        columns = [d[0] for d in result.description]
        rows = result.fetchall()
        out += [f"## {title}", f"_Source: `sql/analysis/{path.name}`_", "", *to_markdown(columns, rows), ""]
    REPORT.write_text("\n".join(out), encoding="utf-8")
    print(f"\nWrote {REPORT.relative_to(REPO)}")


if __name__ == "__main__":
    main()