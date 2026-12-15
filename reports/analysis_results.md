# CF-4: Analysis results

Clean CFPB data, Jan 2021 to Nov 2026. Year-over-year comparisons use Jan-Nov of each year.
Focal bank: Capital One; peers: JPMorgan Chase, Bank of America, Wells Fargo, Citibank.

## Q1a Market trend: complaints per year by segment (Jan-Nov of each year, so 2026 compares fairly)
_Source: `sql/analysis/01_market_trend.sql`_

| yr | credit_bureaus | peer_banks | other_companies | total | pct_credit_bureaus | peer_banks_yoy_pct |
|---|---|---|---|---|---|---|
| 2021 | 227,582 | 48,614 | 173,817 | 450,013 | 50.6 |  |
| 2022 | 487,257 | 52,519 | 175,323 | 715,099 | 68.1 | 8.0 |
| 2023 | 883,321 | 71,447 | 214,209 | 1,168,977 | 75.6 | 36.0 |
| 2024 | 2,038,027 | 76,231 | 316,012 | 2,430,270 | 83.9 | 6.7 |
| 2025 | 4,232,595 | 105,531 | 592,315 | 4,930,441 | 85.8 | 38.4 |
| 2026 | 6,131,689 | 127,905 | 678,449 | 6,938,043 | 88.4 | 21.2 |

## Q1b Product growth outside the credit bureaus: Jan-Nov 2026 vs Jan-Nov 2025, fastest growers first
_Source: `sql/analysis/02_product_growth.sql`_

| product_group | ytd_2025 | ytd_2026 | change | growth_pct | rank_by_added_complaints |
|---|---|---|---|---|---|
| Debt collection | 187,076 | 268,757 | 81,681 | 43.7 | 1 |
| Credit or prepaid card | 67,165 | 94,951 | 27,786 | 41.4 | 2 |
| Mortgage | 22,009 | 33,087 | 11,078 | 50.3 | 3 |
| Checking or savings account | 76,075 | 86,146 | 10,071 | 13.2 | 4 |
| Credit reporting | 215,284 | 223,935 | 8,651 | 4.0 | 5 |
| Personal or payday loan | 11,517 | 19,152 | 7,635 | 66.3 | 6 |
| Vehicle loan or lease | 17,959 | 24,077 | 6,118 | 34.1 | 7 |
| Student loan | 19,322 | 18,596 | -726 | -3.8 | 8 |
| Money transfer, virtual currency, or money service | 81,439 | 37,653 | -43,786 | -53.8 | 9 |

## Q1c Our bank (Capital One) by month: volume, 3-month moving average and change vs same month last year
_Source: `sql/analysis/03_our_bank_monthly.sql`_

| month | complaints | moving_avg_3m | same_month_last_year | yoy_pct |
|---|---|---|---|---|
| 2026-11 | 3,223 | 3,285.0 | 2,456 | 31.2 |
| 2026-10 | 3,397 | 3,251.0 | 2,374 | 43.1 |
| 2026-09 | 3,234 | 3,182.0 | 2,580 | 25.3 |
| 2026-08 | 3,121 | 3,118.0 | 2,446 | 27.6 |
| 2026-07 | 3,190 | 3,137.0 | 2,505 | 27.3 |
| 2026-06 | 3,044 | 3,159.0 | 2,291 | 32.9 |
| 2026-05 | 3,176 | 3,101.0 | 2,285 | 39.0 |
| 2026-04 | 3,256 | 2,845.0 | 2,201 | 47.9 |
| 2026-03 | 2,870 | 2,756.0 | 2,344 | 22.4 |
| 2026-02 | 2,410 | 2,715.0 | 2,271 | 6.1 |
| 2026-01 | 2,987 | 2,730.0 | 7,601 | -60.7 |
| 2025-12 | 2,748 | 2,526.0 | 1,887 | 45.6 |
| 2025-11 | 2,456 | 2,470.0 | 1,631 | 50.6 |
| 2025-10 | 2,374 | 2,467.0 | 1,871 | 26.9 |
| 2025-09 | 2,580 | 2,510.0 | 1,780 | 44.9 |
| 2025-08 | 2,446 | 2,414.0 | 1,772 | 38.0 |
| 2025-07 | 2,505 | 2,360.0 | 1,676 | 49.5 |
| 2025-06 | 2,291 | 2,259.0 | 1,469 | 56.0 |
| 2025-05 | 2,285 | 2,277.0 | 1,657 | 37.9 |
| 2025-04 | 2,201 | 2,272.0 | 1,699 | 29.5 |
| 2025-03 | 2,344 | 4,072.0 | 1,750 | 33.9 |
| 2025-02 | 2,271 | 3,920.0 | 1,617 | 40.4 |
| 2025-01 | 7,601 | 3,706.0 | 1,684 | 351.4 |
| 2024-12 | 1,887 | 1,796.0 | 1,530 | 23.3 |

## Q2a Root causes: our top 3 issues inside each of our 4 biggest products (Jan-Nov 2026)
_Source: `sql/analysis/04_our_top_issues.sql`_

| product_group | issue_rank | issue | complaints | pct_of_product |
|---|---|---|---|---|
| Credit or prepaid card | 1 | Problem with a purchase shown on your statement | 4,649 | 32.3 |
| Credit or prepaid card | 2 | Other features, terms, or problems | 1,980 | 13.8 |
| Credit or prepaid card | 3 | Getting a credit card | 1,359 | 9.4 |
| Credit reporting | 1 | Incorrect information on your report | 5,638 | 56.3 |
| Credit reporting | 2 | Problem with a company's investigation into an existing problem | 2,039 | 20.3 |
| Credit reporting | 3 | Improper use of your report | 1,983 | 19.8 |
| Checking or savings account | 1 | Managing an account | 2,675 | 62.6 |
| Checking or savings account | 2 | Closing an account | 629 | 14.7 |
| Checking or savings account | 3 | Problem with a lender or other company charging your account | 514 | 12.0 |
| Debt collection | 1 | Attempts to collect debt not owed | 1,325 | 37.0 |
| Debt collection | 2 | Took or threatened to take negative or legal action | 1,042 | 29.1 |
| Debt collection | 3 | False statements or representation | 544 | 15.2 |

## Q2b Our fastest-rising issues: biggest increase Jan-Nov 2026 vs Jan-Nov 2025 (Capital One)
_Source: `sql/analysis/05_our_rising_issues.sql`_

| product_group | issue | ytd_2025 | ytd_2026 | added | growth_pct |
|---|---|---|---|---|---|
| Credit or prepaid card | Problem with a purchase shown on your statement | 1,891 | 4,649 | 2,758 | 145.8 |
| Credit or prepaid card | Other features, terms, or problems | 1,112 | 1,980 | 868 | 78.1 |
| Credit reporting | Incorrect information on your report | 5,054 | 5,638 | 584 | 11.6 |
| Credit reporting | Problem with a company's investigation into an existing problem | 1,665 | 2,039 | 374 | 22.5 |
| Credit or prepaid card | Closing your account | 933 | 1,273 | 340 | 36.4 |
| Credit or prepaid card | Trouble using your card | 438 | 777 | 339 | 77.4 |
| Debt collection | Took or threatened to take negative or legal action | 725 | 1,042 | 317 | 43.7 |
| Credit or prepaid card | Incorrect information on your report | 615 | 923 | 308 | 50.1 |
| Credit or prepaid card | Advertising and marketing, including promotional offers | 352 | 647 | 295 | 83.8 |
| Credit or prepaid card | Problem with a company's investigation into an existing problem | 216 | 467 | 251 | 116.2 |

## Q3a Peer benchmark (Jan-Nov 2026): growth and outcome rates per bank, ranked on relief rate
_Source: `sql/analysis/06_peer_benchmark.sql`_

| bank | complaints_2026 | growth_pct | relief_rate_pct | monetary_relief_pct | timely_pct | relief_rank |
|---|---|---|---|---|---|---|
| Citibank | 23,348 | 32.0 | 43.8 | 20.4 | 100.0 | 1 |
| Bank of America | 23,538 | 37.8 | 30.4 | 25.6 | 99.3 | 2 |
| Wells Fargo | 21,626 | 24.6 | 20.4 | 8.9 | 100.0 | 3 |
| Capital One | 33,908 | 8.1 | 16.6 | 6.3 | 100.0 | 4 |
| JPMorgan Chase | 25,485 | 15.5 | 15.9 | 8.7 | 100.0 | 5 |

## Q3b Product mix per bank (Jan-Nov 2026): % of each bank's complaints by product
_Source: `sql/analysis/07_peer_product_mix.sql`_

| product_group | Bank of America | Capital One | Citibank | JPMorgan Chase | Wells Fargo |
|---|---|---|---|---|---|
| Checking or savings account | 37.3 | 12.6 | 16.0 | 36.0 | 44.5 |
| Credit or prepaid card | 27.4 | 42.5 | 53.6 | 28.4 | 16.7 |
| Credit reporting | 18.2 | 29.6 | 18.0 | 16.7 | 14.7 |
| Debt collection | 7.6 | 10.5 | 10.0 | 7.5 | 8.2 |
| Money transfer, virtual currency, or money service | 5.8 | 1.2 | 1.8 | 6.6 | 6.9 |
| Mortgage | 2.3 | 0.0 | 0.2 | 2.7 | 5.2 |
| Personal or payday loan | 0.2 | 0.2 | 0.3 | 0.1 | 0.6 |
| Student loan | 0.0 | 0.0 | 0.0 | 0.0 | 0.1 |
| Vehicle loan or lease | 1.1 | 3.5 | 0.0 | 2.0 | 3.1 |

## Q4a Florida (Jan-Nov 2026): each bank's Florida and Tampa Bay complaints, and Florida's share of its total
_Source: `sql/analysis/08_florida.sql`_

| bank | all_complaints | florida | tampa_bay | pct_florida | pct_of_florida_in_tampa_bay |
|---|---|---|---|---|---|
| Capital One | 33,908 | 3,628 | 475 | 10.7 | 13.1 |
| Bank of America | 23,538 | 3,098 | 373 | 13.2 | 12.0 |
| JPMorgan Chase | 25,485 | 2,743 | 318 | 10.8 | 11.6 |
| Wells Fargo | 21,626 | 2,633 | 279 | 12.2 | 10.6 |
| Citibank | 23,348 | 2,582 | 267 | 11.1 | 10.3 |

## Q4b Tampa Bay: our top 5 issues there (Jan-Nov 2026) vs the same issues' share for us nationally
_Source: `sql/analysis/09_tampa_bay_issues.sql`_

| product_group | issue | tampa_complaints | pct_of_tampa | pct_of_national |
|---|---|---|---|---|
| Credit or prepaid card | Problem with a purchase shown on your statement | 75 | 15.8 | 13.7 |
| Credit reporting | Incorrect information on your report | 66 | 13.9 | 16.6 |
| Credit reporting | Problem with a company's investigation into an existing problem | 35 | 7.4 | 6.0 |
| Credit or prepaid card | Other features, terms, or problems | 32 | 6.7 | 5.8 |
| Credit or prepaid card | Incorrect information on your report | 31 | 6.5 | 2.7 |

## Q5 Vulnerable customers: Older American and Servicemember complaints per year at the 5 banks (Jan-Nov)
_Source: `sql/analysis/10_vulnerable_customers.sql`_

| yr | peer_bank_complaints | older_american | servicemember | pct_servicemember | servicemember_capital_one | pct_servicemember_capital_one |
|---|---|---|---|---|---|---|
| 2021 | 48,614 | 3,931 | 3,318 | 6.83 | 732 | 6.34 |
| 2022 | 52,519 | 4,904 | 4,085 | 7.78 | 928 | 7.68 |
| 2023 | 71,447 | 7,320 | 6,403 | 8.96 | 1,264 | 8.16 |
| 2024 | 76,231 | 6,711 | 5,664 | 7.43 | 1,382 | 7.43 |
| 2025 | 105,531 | 7,002 | 7,393 | 7.01 | 2,126 | 6.78 |
| 2026 | 127,905 | 10,377 | 8,695 | 6.80 | 2,395 | 7.06 |
