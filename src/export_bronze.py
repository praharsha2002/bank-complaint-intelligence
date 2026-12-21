"""CF-10: export the raw complaints (CF-1 DuckDB table) to the bronze layer as Parquet.

Bronze = the data exactly as received: every column stays TEXT, nothing is cleaned or dropped.
Only two things change: column names become snake_case (Athena/Glue need simple names) and the
files are split into folders by received year, so later reads can skip years.

Usage:  python src/export_bronze.py        Output: data/lake/bronze/complaints/received_year=YYYY/*.parquet
"""
import shutil
import time
from pathlib import Path

import duckdb

from cfpb_pipeline.transform import TO_DATE_MACRO, normalise

REPO = Path(__file__).resolve().parent.parent
DB = REPO / "data" / "cfpb.duckdb"
OUT = REPO / "data" / "lake" / "bronze" / "complaints"


def export_bronze(con: duckdb.DuckDBPyConnection, raw_table: str, out_dir: Path) -> int:
    """Write `raw_table` to `out_dir` as zstd Parquet partitioned by received_year. Returns the row count."""
    columns = [r[0] for r in con.execute(f"DESCRIBE {raw_table}").fetchall()]
    select = ", ".join(f'"{c}" AS {normalise(c)}' for c in columns)
    con.execute(TO_DATE_MACRO)
    if out_dir.exists():
        shutil.rmtree(out_dir)                       # rerunnable: always a full, fresh export
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        COPY (SELECT {select},
                     coalesce(CAST(year(to_date("Date received")) AS VARCHAR), 'unknown') AS received_year
              FROM {raw_table})
        TO '{out_dir.as_posix()}' (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (received_year))""")
    return con.execute(f"SELECT count(*) FROM {raw_table}").fetchone()[0]


def main() -> None:
    started = time.time()
    con = duckdb.connect()
    con.execute(f"ATTACH '{DB.as_posix()}' AS src (READ_ONLY)")
    rows = export_bronze(con, "src.complaints", OUT)
    files = sorted(OUT.rglob("*.parquet"))
    size_mb = sum(f.stat().st_size for f in files) / 1e6
    print(f"Exported {rows:,} raw rows to {OUT.relative_to(REPO)} "
          f"({len(files)} files, {size_mb:,.1f} MB) in {time.time() - started:,.0f} s")
    for year_dir in sorted(OUT.iterdir()):
        year_mb = sum(f.stat().st_size for f in year_dir.glob("*.parquet")) / 1e6
        print(f"  {year_dir.name}: {year_mb:,.1f} MB")


if __name__ == "__main__":
    main()
