"""CF-9: create a small, reproducible sample of REAL raw complaints for CI (public CFPB data).

Takes 250 complaints per peer bank, 250 credit-bureau and 500 other complaints from 2021
onwards (fixed seed = the same sample every time) from the raw table built in CF-1.

Usage:  python src/make_ci_sample.py      Output: tests/fixtures/raw_sample.csv (commit it)
"""
from pathlib import Path

import duckdb
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
DB = REPO / "data" / "cfpb.duckdb"
OUT = REPO / "tests" / "fixtures" / "raw_sample.csv"
PER_GROUP = {"Capital One": 250, "JPMorgan Chase": 250, "Bank of America": 250, "Wells Fargo": 250,
             "Citibank": 250, "Credit bureau": 250, "Other": 500}


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    con.register("company_groups", pd.read_csv(REPO / "ref" / "company_groups.csv"))
    parts = []
    for group, n in PER_GROUP.items():
        # Filter in a subquery first: DuckDB applies USING SAMPLE before an outer WHERE.
        parts.append(con.execute(f"""
            SELECT * FROM (
                SELECT r.* FROM complaints AS r
                LEFT JOIN company_groups AS g ON r."Company" = g.company
                WHERE coalesce(g.company_group, 'Other') = ?
                  AND coalesce(try_cast(r."Date received" AS DATE),
                               CAST(try_strptime(r."Date received", '%m/%d/%Y') AS DATE)) >= DATE '2021-01-01'
            ) USING SAMPLE reservoir({n} ROWS) REPEATABLE (42)""", [group]).df())
    sample = pd.concat(parts, ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(OUT, index=False)
    print(f"Wrote {OUT.relative_to(REPO)}: {len(sample):,} rows")
    print(sample.groupby(sample["Company"].map(
        dict(pd.read_csv(REPO / 'ref' / 'company_groups.csv').values)).fillna("Other")).size().to_string())


if __name__ == "__main__":
    main()