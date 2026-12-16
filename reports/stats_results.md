# CF-5: Statistical tests

Significance level 5% (two-sided). Rates use Jan-Nov 2026 unless stated. Confidence intervals are 95% (Wilson for single rates).

## T1 Is January 2025 an outlier? (Capital One monthly complaints)

Method: robust z-score = (month - median of the surrounding 7 months) / MAD. Flagged when |z| > 3.5 (a standard outlier rule) AND the month is at least 30% away from expected.

| Month | Complaints | Expected (local median) | Robust z |
|---|---|---|---|
| 2025-01 | 7,601 | 2,201 | 52.8 |

**What drove January 2025** (vs the average of Dec 2024 and Feb 2025):

| Product | Issue | Jan 2025 | Typical month | Excess |
|---|---|---|---|---|
| Checking or savings account | Managing an account | 4,474 | 163 | 4,311 |
| Credit reporting | Incorrect information on your report | 525 | 362 | 163 |
| Credit reporting | Improper use of your report | 464 | 333 | 131 |
| Credit or prepaid card | Fees or interest | 194 | 85 | 109 |
| Credit reporting | Problem with a company's investigation into an existing problem | 226 | 133 | 93 |

**Underlying growth without January:** Feb-Nov 2025 = 23,753, Feb-Nov 2026 = 30,921 → **30.2%**.

## T2 Is our relief rate significantly lower than each peer's? (all products)

Capital One: 16.6% relief (95% CI 16.2% to 17.0%, n = 32,604 closed complaints).

| Peer | Peer relief rate (95% CI) | Difference: us - peer (95% CI) | p-value | Significant? |
|---|---|---|---|---|
| Citibank | 43.8% (43.2% to 44.5%) | -27.2 pts (-27.9 to -26.4) | < 0.001 | yes |
| Bank of America | 30.4% (29.8% to 31.0%) | -13.8 pts (-14.5 to -13.0) | < 0.001 | yes |
| Wells Fargo | 20.4% (19.8% to 20.9%) | -3.8 pts (-4.4 to -3.1) | < 0.001 | yes |
| JPMorgan Chase | 15.9% (15.5% to 16.4%) | +0.7 pts (+0.1 to +1.3) | 0.023 | yes |

## T3 Same test, card complaints only (mix-adjusted)

Capital One: 22.4% relief (95% CI 21.7% to 23.1%, n = 13,660 closed complaints).

| Peer | Peer relief rate (95% CI) | Difference: us - peer (95% CI) | p-value | Significant? |
|---|---|---|---|---|
| Citibank | 42.7% (41.8% to 43.6%) | -20.3 pts (-21.4 to -19.1) | < 0.001 | yes |
| Bank of America | 38.8% (37.5% to 40.0%) | -16.4 pts (-17.8 to -14.9) | < 0.001 | yes |
| Wells Fargo | 26.1% (24.6% to 27.6%) | -3.7 pts (-5.3 to -2.0) | < 0.001 | yes |
| JPMorgan Chase | 21.1% (20.2% to 22.1%) | +1.3 pts (+0.1 to +2.5) | 0.030 | yes |

## T4 Is Tampa Bay's issue mix really different from the rest of the country? (Capital One, 2026)

Fisher's exact test on each 2x2 table (issue vs other issues, Tampa Bay vs rest of US). Because we test 5 issues at once, we use the **Bonferroni** threshold 0.05 / 5 = 0.010, so chance alone does not create a 'finding'.

| Issue | Tampa Bay share | Rest-of-US share | Ratio | p-value | Significant after Bonferroni? |
|---|---|---|---|---|---|
| Credit or prepaid card: Problem with a purchase shown on your statement | 15.8% (75) | 13.7% | 1.15x | 0.180 | no |
| Credit reporting: Incorrect information on your report | 13.9% (66) | 16.7% | 0.83x | 0.120 | no |
| Credit reporting: Problem with a company's investigation into an existing problem | 7.4% (35) | 6.0% | 1.23x | 0.206 | no |
| Credit or prepaid card: Other features, terms, or problems | 6.7% (32) | 5.8% | 1.16x | 0.376 | no |
| Credit or prepaid card: Incorrect information on your report | 6.5% (31) | 2.7% | 2.45x | < 0.001 | yes |

## T5 Did the Older American share really rise? (5 banks, Jan-Nov)

- Volume: 7,002 → 10,377 complaints (48.2%).
- Share of all complaints: 6.64% (2025) → 8.11% (2026); change +1.48 pts (95% CI +1.27 to +1.69), p < 0.001.
- Conclusion: the share change is **statistically significant**.
