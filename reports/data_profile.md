# CF-2: Data profile of the CFPB complaint data

## 01 Overview: size, duplicate IDs and date range
_Source: `sql/profile/01_overview.sql`_

| total_rows | distinct_complaint_ids | duplicate_id_rows | first_received | last_received | unreadable_dates |
|---|---|---|---|---|---|
| 19,870,247 | 19,870,247 | 0 | 2011-12-01 | 2026-12-15 | 0 |

## 02 Completeness: % of rows that are empty (NULL or blank) in each column
_Source: `sql/profile/02_completeness.sql`_

| column | value |
|---|---|
| Date received | 0.0 |
| Product | 0.0 |
| Sub-product | 1.2 |
| Issue | 0.0 |
| Sub-issue | 4.8 |
| Company public response | 44.5 |
| Company | 0.0 |
| State | 0.3 |
| ZIP code | 0.0 |
| Tags | 95.7 |
| Submitted via | 0.0 |
| Date sent to company | 0.0 |
| Company response to consumer | 0.0 |
| Timely response? | 0.0 |
| Complaint ID | 0.0 |

## 03 Recent months: is the latest month complete? (complaints are published with a delay)
_Source: `sql/profile/03_recent_months.sql`_

| month | complaints | days_with_data |
|---|---|---|
| 2026-12-01 | 249,901 | 15 |
| 2026-11-01 | 735,404 | 30 |
| 2026-10-01 | 723,647 | 31 |
| 2026-09-01 | 658,653 | 30 |
| 2026-08-01 | 637,709 | 31 |
| 2026-07-01 | 670,132 | 31 |
| 2026-06-01 | 620,899 | 30 |
| 2026-05-01 | 619,978 | 31 |

## 04 Products by year: have product names changed over time? (complaints per product per year, 2017+)
_Source: `sql/profile/04_products_by_year.sql`_

| product | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Bank account or service | 6,955 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Checking or savings account | 12,763 | 21,207 | 21,734 | 24,238 | 29,556 | 37,582 | 49,873 | 52,821 | 84,195 | 87,614 |
| Consumer Loan | 3,543 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Credit card | 7,133 | 0 | 0 | 0 | 0 | 0 | 21,872 | 75,989 | 89,978 | 95,377 |
| Credit card or prepaid card | 15,401 | 24,242 | 25,823 | 33,879 | 31,822 | 39,879 | 35,310 | 0 | 0 | 0 |
| Credit reporting | 16,585 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Credit reporting or other personal consumer reports | 0 | 0 | 0 | 0 | 0 | 0 | 402,053 | 2,365,584 | 4,810,280 | 6,564,669 |
| Credit reporting, credit repair services, or other personal consumer reports | 73,369 | 111,596 | 138,556 | 283,715 | 307,538 | 604,181 | 644,813 | 0 | 0 | 0 |
| Debt collection | 47,835 | 51,078 | 46,333 | 53,868 | 70,300 | 59,438 | 68,106 | 155,894 | 283,192 | 294,902 |
| Debt or credit management | 0 | 0 | 0 | 0 | 0 | 0 | 484 | 2,413 | 4,266 | 4,150 |
| Money transfer, virtual currency, or money service | 3,265 | 5,430 | 5,082 | 8,306 | 13,896 | 13,534 | 13,749 | 16,751 | 84,619 | 38,163 |
| Money transfers | 440 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Mortgage | 30,555 | 24,563 | 22,700 | 24,652 | 26,527 | 23,278 | 22,853 | 21,438 | 24,697 | 33,361 |
| Other financial service | 165 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Payday loan | 493 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Payday loan, title loan, or personal loan | 2,938 | 4,361 | 4,318 | 4,199 | 4,352 | 5,762 | 4,684 | 0 | 0 | 0 |
| Payday loan, title loan, personal loan, or advance loan | 0 | 0 | 0 | 0 | 0 | 0 | 2,559 | 9,036 | 13,137 | 19,588 |
| Prepaid card | 449 | 0 | 0 | 0 | 0 | 0 | 2,262 | 6,323 | 6,502 | 6,122 |
| Student loan | 17,161 | 8,769 | 7,208 | 4,385 | 4,126 | 7,952 | 10,629 | 14,643 | 21,275 | 19,140 |
| Vehicle loan or lease | 3,692 | 5,884 | 5,485 | 6,970 | 7,823 | 8,639 | 12,794 | 13,360 | 20,768 | 24,858 |
| Virtual currency | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## 05 Company names: exact spellings for our 5 banks and the 3 credit bureaus
_Source: `sql/profile/05_company_names.sql`_

| company | complaints |
|---|---|
| TRANSUNION INTERMEDIATE HOLDINGS, INC. | 5,498,260 |
| EQUIFAX, INC. | 5,284,059 |
| Experian Information Solutions Inc. | 4,992,295 |
| BANK OF AMERICA, NATIONAL ASSOCIATION | 194,008 |
| JPMORGAN CHASE & CO. | 182,683 |
| CAPITAL ONE FINANCIAL CORPORATION | 181,339 |
| WELLS FARGO & COMPANY | 180,314 |
| CITIBANK, N.A. | 148,285 |

## 06 Category values: every value of the small "choice" columns, with counts
_Source: `sql/profile/06_categories.sql`_

| field | value | rows |
|---|---|---|
| Company response to consumer | Closed with explanation | 12,337,166 |
| Company response to consumer | Closed with non-monetary relief | 6,599,077 |
| Company response to consumer | In progress | 626,762 |
| Company response to consumer | Closed with monetary relief | 229,061 |
| Company response to consumer | Untimely response | 37,378 |
| Company response to consumer | Closed without relief | 17,867 |
| Company response to consumer | Closed | 17,611 |
| Company response to consumer | Closed with relief | 5,304 |
| Company response to consumer | (blank) | 21 |
| Submitted via | Web | 19,226,564 |
| Submitted via | Referral | 282,070 |
| Submitted via | Phone | 223,548 |
| Submitted via | Postal mail | 111,998 |
| Submitted via | Fax | 25,644 |
| Submitted via | Email | 423 |
| Tags | (blank) | 19,019,046 |
| Tags | Servicemember | 539,227 |
| Tags | Older American | 250,563 |
| Tags | Older American, Servicemember | 61,411 |
| Timely response? | Yes | 19,753,677 |
| Timely response? | No | 116,570 |

## 07 States: values that are not one of the 50 states + DC (territories, military, blanks)
_Source: `sql/profile/07_states.sql`_

| state | complaints |
|---|---|
| PR | 73,643 |
| (blank) | 64,464 |
| VI | 5,328 |
| AE | 2,856 |
| UNITED STATES MINOR OUTLYING ISLANDS | 1,683 |
| AP | 1,535 |
| GU | 662 |
| AS | 402 |
| AA | 167 |
| MP | 127 |
| FM | 116 |
| PW | 53 |
| MH | 33 |

## 08 ZIP code patterns: 9 = any digit (shows masked ZIPs like 336XX and bad values)
_Source: `sql/profile/08_zip_patterns.sql`_

| pattern | complaints |
|---|---|
| 99999 | 18,596,684 |
| 999XX | 1,129,753 |
| XXXXX | 139,332 |
| (blank) | 4,404 |
| 9999- | 39 |
| 999-9 | 9 |
| 9-999 | 4 |
| *9999 | 2 |
| 9999` | 2 |
| 9999+ | 2 |

## 09 Narratives by year: share of complaints with published consumer text
_Source: `sql/profile/09_narratives_by_year.sql`_

**Skipped:** Binder Error: Referenced column "Consumer complaint narrative" not found in FROM clause!

## 10 Days from CFPB receipt to the company: typical, slow and impossible (negative) cases
_Source: `sql/profile/10_response_lag.sql`_

| median_days | p95_days | max_days | negative_days | missing |
|---|---|---|---|---|
| 0.0 | 1.0 | 1,962 | 7,050 | 0 |

## 11 Credit bureau share by year: why the bank benchmark excludes Equifax, Experian and TransUnion
_Source: `sql/profile/11_credit_bureau_share.sql`_

| yr | complaints | pct_credit_bureaus |
|---|---|---|
| 2011 | 2,536 | 0.0 |
| 2012 | 72,368 | 2.5 |
| 2013 | 108,214 | 12.6 |
| 2014 | 152,908 | 18.5 |
| 2015 | 168,272 | 19.6 |
| 2016 | 191,292 | 22.4 |
| 2017 | 242,745 | 30.7 |
| 2018 | 257,130 | 34.4 |
| 2019 | 277,239 | 42.1 |
| 2020 | 444,212 | 56.9 |
| 2021 | 495,940 | 51.5 |
| 2022 | 800,245 | 68.6 |
| 2023 | 1,292,041 | 75.8 |
| 2024 | 2,734,252 | 84.1 |
| 2025 | 5,442,909 | 85.8 |
| 2026 | 7,187,944 | 88.6 |
