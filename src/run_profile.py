"""CF-2: run every profiling query in sql/profile/ and write reports/data_profile.md.

Each .sql file starts with a "-- title" comment line; the runner uses it as the
section heading. Queries run in file-name order against data/cfpb.duckdb (built in CF-1).

Usage:  python src/run_profile.py
"""
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parent.parent
DB = REPO / "data" / "cfpb.duckdb"
SQL_DIR = REPO / "sql" / "profile"
REPORT = REPO / "reports" / "data_profile.md"
MAX_ROWS = 60

# A macro is a reusable SQL function. Dates should be YYYY-MM-DD; MM/DD/YYYY is a fallback.
MACRO = """
CREATE OR REPLACE TEMP MACRO to_date(x) AS
    coalesce(try_cast(x AS DATE), CAST(try_strptime(x, '%m/%d/%Y') AS DATE));
"""


def fmt(value, column: str = "") -> str:
    if value is None:
        return ""
    if isinstance(value, int):
        return str(value) if column in ("yr", "year") else f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.1f}"
    return str(value).replace("|", "/").replace("\n", " ")


def to_markdown(columns: list[str], rows: list[tuple]) -> list[str]:
    # One very wide row (like the completeness query) reads better turned sideways.
    if len(rows) == 1 and len(columns) > 6:
        columns, rows = ["column", "value"], [(c, v) for c, v in zip(columns, rows[0])]
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(fmt(v, c) for v, c in zip(row, columns)) + " |" for row in rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        lines.append(f"\n_{len(rows) - MAX_ROWS} more rows not shown._")
    return lines


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    con.execute(MACRO)
    out = ["# CF-2: Data profile of the CFPB complaint data", ""]
    for path in sorted(SQL_DIR.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        title = sql.splitlines()[0].lstrip("- ").strip()
        print(f"Running {path.name} ...")
        try:
            result = con.execute(sql)
        except duckdb.BinderException as err:
            # A column this query needs is not in the current download: record it, keep going.
            missing = str(err).splitlines()[0]
            print(f"   skipped: {missing}")
            out += [f"## {title}", f"_Source: `sql/profile/{path.name}`_", "",
                    f"**Skipped:** {missing}", ""]
            continue
        columns = [d[0] for d in result.description]
        # strip the long COLUMNS(*) expression text DuckDB uses as a header
        columns = [c.split("trim(")[-1].split(")")[0].strip('"') if "trim(" in c else c for c in columns]
        rows = result.fetchall()
        out += [f"## {title}", f"_Source: `sql/profile/{path.name}`_", "", *to_markdown(columns, rows), ""]
    REPORT.write_text("\n".join(out), encoding="utf-8")
    print(f"\nWrote {REPORT.relative_to(REPO)}")


if __name__ == "__main__":
    main()