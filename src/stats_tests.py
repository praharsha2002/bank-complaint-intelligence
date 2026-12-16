"""CF-5: statistical tests behind the CF-4 findings.

T1  Is January 2025 an outlier for Capital One, what drove it, and what is the
    underlying growth without it?
T2  Is Capital One's relief rate significantly lower than each peer's? (all products)
T3  Same test, card complaints only (mix-adjusted: removes the "product mix" excuse)
T4  Is Tampa Bay's issue mix really different from the rest of the country?
T5  Did the share of Older American complaints at the 5 banks really rise?

Data: data/clean/complaints_clean.parquet (CF-3). DuckDB aggregates the 17.7M rows;
SciPy runs the tests on the small summary tables.

Writes: reports/stats_results.md
Usage:  python src/stats_tests.py
"""
from math import sqrt
from pathlib import Path

import duckdb
import numpy as np
from scipy import stats

REPO = Path(__file__).resolve().parent.parent
PARQUET = REPO / "data" / "clean" / "complaints_clean.parquet"
REPORT = REPO / "reports" / "stats_results.md"
FOCAL = "Capital One"
PEERS = ["Citibank", "Bank of America", "Wells Fargo", "JPMorgan Chase"]
ALPHA = 0.05
Z95 = stats.norm.ppf(0.975)          # 1.96


# ---------- small statistics helpers ----------

def wilson_ci(successes: int, n: int) -> tuple[float, float]:
    """95% Wilson confidence interval for a proportion (better than p +/- 1.96*SE)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = successes / n
    denom = 1 + Z95**2 / n
    centre = (p + Z95**2 / (2 * n)) / denom
    half = Z95 * sqrt(p * (1 - p) / n + Z95**2 / (4 * n**2)) / denom
    return centre - half, centre + half


def two_proportion_test(x1: int, n1: int, x2: int, n2: int) -> dict:
    """Two-sided z-test for p1 = p2, plus a 95% CI for the difference p1 - p2."""
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se_pooled = sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se_pooled
    p_value = 2 * stats.norm.sf(abs(z))
    se_diff = sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p1 - p2
    return {"p1": p1, "p2": p2, "diff": diff, "ci": (diff - Z95 * se_diff, diff + Z95 * se_diff),
            "z": z, "p_value": p_value}


def pct(x: float, digits: int = 1) -> str:
    return f"{100 * x:.{digits}f}%"


def p_fmt(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def p_text(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


# ---------- the five tests ----------

def t1_january_outlier(con) -> list[str]:
    monthly = con.execute(f"""
        SELECT received_month, count(*) AS n
        FROM complaints WHERE company_group = '{FOCAL}'
        GROUP BY 1 ORDER BY 1""").fetchall()
    months = [m for m, _ in monthly]
    counts = np.array([n for _, n in monthly], dtype=float)

    # Robust z-score: compare each month with the MEDIAN of its 7-month neighbourhood
    # (3 before, 3 after), scaled by the MAD (median absolute deviation) of those gaps.
    # Medians ignore the spike itself, so one huge month cannot hide its own anomaly.
    baseline = np.array([np.median(counts[max(0, i - 3): i + 4]) for i in range(len(counts))])
    resid = counts - baseline
    mad = np.median(np.abs(resid - np.median(resid))) * 1.4826
    robust_z = resid / mad
    # An outlier must be unusual (|z| > 3.5) AND material (at least 30% away from expected),
    # so normal month-to-month noise in large counts is not flagged.
    flagged = [(months[i], int(counts[i]), int(baseline[i]), robust_z[i])
               for i in range(len(counts))
               if abs(robust_z[i]) > 3.5 and abs(resid[i]) >= 0.30 * baseline[i]]

    lines = ["## T1 Is January 2025 an outlier? (Capital One monthly complaints)",
             "",
             "Method: robust z-score = (month - median of the surrounding 7 months) / MAD. "
             "Flagged when |z| > 3.5 (a standard outlier rule) AND the month is at least 30% away from expected.",
             "",
             "| Month | Complaints | Expected (local median) | Robust z |",
             "|---|---|---|---|",
             *[f"| {m:%Y-%m} | {n:,} | {b:,} | {z:.1f} |" for m, n, b, z in flagged],
             ""]
    if not flagged:
        lines.append("No month passed the outlier rule.\n")

    # What drove January 2025? Compare its issues with the average of Dec 2024 and Feb 2025.
    drivers = con.execute(f"""
        WITH jan AS (
            SELECT product_group, issue, count(*) AS jan_2025
            FROM complaints
            WHERE company_group = '{FOCAL}' AND received_month = DATE '2025-01-01'
            GROUP BY 1, 2),
        around AS (
            SELECT product_group, issue, count(*) / 2.0 AS typical
            FROM complaints
            WHERE company_group = '{FOCAL}'
              AND received_month IN (DATE '2024-12-01', DATE '2025-02-01')
            GROUP BY 1, 2)
        SELECT j.product_group, j.issue, j.jan_2025, round(coalesce(a.typical, 0)) AS typical,
               j.jan_2025 - coalesce(a.typical, 0) AS excess
        FROM jan AS j LEFT JOIN around AS a USING (product_group, issue)
        ORDER BY excess DESC LIMIT 5""").fetchall()
    lines += ["**What drove January 2025** (vs the average of Dec 2024 and Feb 2025):", "",
              "| Product | Issue | Jan 2025 | Typical month | Excess |",
              "|---|---|---|---|---|",
              *[f"| {p} | {i} | {j:,} | {int(t):,} | {int(e):,} |" for p, i, j, t, e in drivers], ""]

    # Underlying growth: Feb-Nov 2026 vs Feb-Nov 2025 (January excluded).
    g = con.execute(f"""
        SELECT count(*) FILTER (WHERE received_year = 2025), count(*) FILTER (WHERE received_year = 2026)
        FROM complaints
        WHERE company_group = '{FOCAL}' AND month(received_date) BETWEEN 2 AND 11
          AND received_year IN (2025, 2026)""").fetchone()
    lines += [f"**Underlying growth without January:** Feb-Nov 2025 = {g[0]:,}, Feb-Nov 2026 = {g[1]:,} "
              f"→ **{pct(g[1] / g[0] - 1)}**.", ""]
    return lines


def relief_rows(con, product_filter: str) -> dict:
    rows = con.execute(f"""
        SELECT company_group,
               count(*) FILTER (WHERE got_relief) AS relief,
               count(*) FILTER (WHERE is_closed)  AS closed
        FROM complaints
        WHERE is_peer_bank AND received_year = 2026 AND month(received_date) <= 11 {product_filter}
        GROUP BY 1""").fetchall()
    return {bank: (relief, closed) for bank, relief, closed in rows}


def relief_section(title: str, data: dict) -> list[str]:
    fx, fn = data[FOCAL]
    lo, hi = wilson_ci(fx, fn)
    lines = [title, "",
             f"{FOCAL}: {pct(fx / fn)} relief (95% CI {pct(lo)} to {pct(hi)}, n = {fn:,} closed complaints).",
             "",
             "| Peer | Peer relief rate (95% CI) | Difference: us - peer (95% CI) | p-value | Significant? |",
             "|---|---|---|---|---|"]
    for peer in PEERS:
        if peer not in data:
            continue
        px, pn = data[peer]
        t = two_proportion_test(fx, fn, px, pn)
        plo, phi = wilson_ci(px, pn)
        sig = "yes" if t["p_value"] < ALPHA else "no"
        lines.append(f"| {peer} | {pct(t['p2'])} ({pct(plo)} to {pct(phi)}) | "
                     f"{100 * t['diff']:+.1f} pts ({100 * t['ci'][0]:+.1f} to {100 * t['ci'][1]:+.1f}) | "
                     f"{p_fmt(t['p_value'])} | {sig} |")
    return lines + [""]


def t4_tampa(con) -> list[str]:
    rows = con.execute(f"""
        WITH ours AS (
            SELECT product_group || ': ' || issue AS issue, is_tampa_bay
            FROM complaints
            WHERE company_group = '{FOCAL}' AND received_year = 2026),
        totals AS (
            SELECT count(*) FILTER (WHERE is_tampa_bay) AS tampa_total,
                   count(*) FILTER (WHERE NOT is_tampa_bay) AS rest_total
            FROM ours)
        SELECT o.issue,
               count(*) FILTER (WHERE o.is_tampa_bay)     AS tampa,
               count(*) FILTER (WHERE NOT o.is_tampa_bay) AS rest,
               any_value(t.tampa_total), any_value(t.rest_total)
        FROM ours AS o, totals AS t
        GROUP BY 1
        ORDER BY 2 DESC
        LIMIT 5""").fetchall()
    k = len(rows)
    bonferroni = ALPHA / k
    lines = ["## T4 Is Tampa Bay's issue mix really different from the rest of the country? (Capital One, 2026)",
             "",
             f"Fisher's exact test on each 2x2 table (issue vs other issues, Tampa Bay vs rest of US). "
             f"Because we test {k} issues at once, we use the **Bonferroni** threshold "
             f"{ALPHA} / {k} = {bonferroni:.3f}, so chance alone does not create a 'finding'.",
             "",
             "| Issue | Tampa Bay share | Rest-of-US share | Ratio | p-value | Significant after Bonferroni? |",
             "|---|---|---|---|---|---|"]
    for issue, tampa, rest, tampa_total, rest_total in rows:
        table = [[tampa, tampa_total - tampa], [rest, rest_total - rest]]
        _, p = stats.fisher_exact(table)
        s_t, s_r = tampa / tampa_total, rest / rest_total
        lines.append(f"| {issue} | {pct(s_t)} ({tampa:,}) | {pct(s_r)} | {s_t / s_r:.2f}x | {p_fmt(p)} | "
                     f"{'yes' if p < bonferroni else 'no'} |")
    return lines + [""]


def t5_older_americans(con) -> list[str]:
    (x25, n25, x26, n26) = con.execute("""
        SELECT count(*) FILTER (WHERE received_year = 2025 AND is_older_american),
               count(*) FILTER (WHERE received_year = 2025),
               count(*) FILTER (WHERE received_year = 2026 AND is_older_american),
               count(*) FILTER (WHERE received_year = 2026)
        FROM complaints
        WHERE is_peer_bank AND month(received_date) <= 11 AND received_year IN (2025, 2026)""").fetchone()
    t = two_proportion_test(x26, n26, x25, n25)
    return ["## T5 Did the Older American share really rise? (5 banks, Jan-Nov)",
            "",
            f"- Volume: {x25:,} → {x26:,} complaints ({pct(x26 / x25 - 1)}).",
            f"- Share of all complaints: {pct(t['p2'], 2)} (2025) → {pct(t['p1'], 2)} (2026); "
            f"change {100 * t['diff']:+.2f} pts (95% CI {100 * t['ci'][0]:+.2f} to {100 * t['ci'][1]:+.2f}), "
            f"{p_text(t['p_value'])}.",
            f"- Conclusion: the share change is **{'statistically significant' if t['p_value'] < ALPHA else 'not statistically significant'}**.",
            ""]


def main() -> None:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW complaints AS SELECT * FROM read_parquet('{PARQUET.as_posix()}')")
    out = ["# CF-5: Statistical tests",
           "",
           "Significance level 5% (two-sided). Rates use Jan-Nov 2026 unless stated. "
           "Confidence intervals are 95% (Wilson for single rates).",
           ""]
    print("T1 January 2025 outlier ...")
    out += t1_january_outlier(con)
    print("T2 Relief rate, all products ...")
    out += relief_section("## T2 Is our relief rate significantly lower than each peer's? (all products)",
                          relief_rows(con, ""))
    print("T3 Relief rate, cards only ...")
    out += relief_section("## T3 Same test, card complaints only (mix-adjusted)",
                          relief_rows(con, "AND product_group = 'Credit or prepaid card'"))
    print("T4 Tampa Bay vs rest of US ...")
    out += t4_tampa(con)
    print("T5 Older American share ...")
    out += t5_older_americans(con)
    REPORT.write_text("\n".join(out), encoding="utf-8")
    print(f"\nWrote {REPORT.relative_to(REPO)}")


if __name__ == "__main__":
    main()