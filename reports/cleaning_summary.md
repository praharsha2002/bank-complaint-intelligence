# CF-3: Cleaning summary

- **Window:** 2021-01-01 to 2026-11-30
- **Raw rows:** 19,870,247 → **clean rows in window:** 17,703,430
- **Output:** `data/clean/complaints_clean.parquet` (126.8 MB, 27 columns)
- **Columns:** complaint_id, received_date, received_month, received_year, sent_date, days_to_company, product, product_group, sub_product, issue, sub_issue, company, company_group, is_peer_bank, is_credit_bureau, state, is_us_state, zip3, is_tampa_bay, submitted_via, company_response, is_closed, got_relief, got_monetary_relief, is_timely, is_older_american, is_servicemember

## Quality checks
| Check | Result | Detail |
|---|---|---|
| Rows in window kept (raw = clean) | PASS | 17,703,430 = 17,703,430 |
| Complaint IDs unique | PASS | 0 duplicates expected |
| No missing received dates | PASS | 0 expected |
| All 5 peer banks present | PASS | Capital One: 131,544, JPMorgan Chase: 107,671, Bank of America: 95,828, Wells Fargo: 96,885, Citibank: 85,683 |
| Old product names all mapped | PASS | 0 unmapped rows |

## Complaints by company group
| Company group | Complaints | % |
|---|---|---|
| Credit bureau | 14,884,609 | 84.1 |
| Other | 2,301,210 | 13.0 |
| Capital One | 131,544 | 0.7 |
| JPMorgan Chase | 107,671 | 0.6 |
| Wells Fargo | 96,885 | 0.5 |
| Bank of America | 95,828 | 0.5 |
| Citibank | 85,683 | 0.5 |

## Complaints by product group (excluding credit bureaus)
| Product group | Complaints |
|---|---|
| Credit reporting | 803,636 |
| Debt collection | 772,466 |
| Credit or prepaid card | 351,007 |
| Checking or savings account | 339,420 |
| Money transfer, virtual currency, or money service | 180,021 |
| Mortgage | 151,582 |
| Vehicle loan or lease | 85,977 |
| Student loan | 76,607 |
| Personal or payday loan | 58,105 |

## Flags
| Flag | Complaints |
|---|---|
| Timing blank (negative or missing days to company) | 0 |
| Tampa Bay (FL, ZIP 335/336/337/346) | 326,817 |
| Older American | 193,388 |
| Servicemember | 447,444 |
| Outside the 50 states + DC, or blank state | 110,991 |
