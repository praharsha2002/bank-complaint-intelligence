# Data Dictionary: CFPB Consumer Complaint Database

Snapshot downloaded: **2026-12-15** · Rows: **19,870,247** · Columns: **15** · Source: consumerfinance.gov

| Column | Meaning | Used for | Profile notes |
|---|---|---|---|
| Date received | Date the CFPB received the complaint | Trends, window | 2011-12-01 to 2026-12-15; 0 unreadable |
| Product / Sub-product | Type of financial product | Mix, trends | Renamed in 2023 (see decisions); Sub-product 1.2% empty |
| Issue / Sub-issue | What the problem was | Root causes | Sub-issue 4.8% empty |
| Company public response | Company's optional public statement | Not used | 44.5% empty |
| Company | Company the complaint is about | Peer benchmark | One spelling per bank (below) |
| State / ZIP code | Consumer's mailing state and ZIP | Florida and Tampa view | ~150K territory, military or blank states; 6.4% of ZIPs masked (999XX / XXXXX) |
| Tags | Older American / Servicemember | Vulnerable customers | 95.7% empty; Servicemember 600,638, Older American 311,974 (incl. 61,411 with both) |
| Submitted via | Web, referral, phone, postal mail, fax, email | Channel mix | Web 96.8% |
| Date sent to company | When the CFPB forwarded it | Timing check | Median 0 days, p95 1 day, max 1,962; 7,050 negative |
| Company response to consumer | How the company closed it | Relief rate | Explanation 12.3M; non-monetary relief 6.6M; monetary relief 229K; in progress 627K; plus legacy values (Closed, Closed with/without relief) and Untimely response |
| Timely response? | Did the company respond on time | Timely rate | 99.4% Yes overall (weak differentiator) |
| Complaint ID | Unique ID | Key | 0 duplicates |
| Consumer complaint narrative | The consumer's own story | Not used | Removed from the current CFPB download |
| Consumer consent provided? | Whether the story may be published | Not used | Removed from the current CFPB download |
| Consumer disputed? | Old field (consumer could dispute the response) | Not used | Removed from the current CFPB download |

## Exact company names
| Group | Name in the data | All-time complaints |
|---|---|---|
| Bank of America | BANK OF AMERICA, NATIONAL ASSOCIATION | 194,008 |
| JPMorgan Chase | JPMORGAN CHASE & CO. | 182,683 |
| Capital One | CAPITAL ONE FINANCIAL CORPORATION | 181,339 |
| Wells Fargo | WELLS FARGO & COMPANY | 180,314 |
| Citibank | CITIBANK, N.A. | 148,285 |
| Credit bureaus | TRANSUNION INTERMEDIATE HOLDINGS, INC.; EQUIFAX, INC.; Experian Information Solutions Inc. | 15,774,614 |

## Decisions for cleaning (CF-3)
1. **Analysis window:** Jan 2021 to Nov 2026 (Dec 2026 is partial: 15 days).
2. **Product mapping** (2023 renames) into consistent groups:
   - Credit reporting, credit repair services, or other personal consumer reports + Credit reporting or other personal consumer reports + Debt or credit management → **Credit reporting**
   - Credit card or prepaid card + Credit card + Prepaid card → **Credit or prepaid card**
   - Payday loan, title loan, or personal loan + Payday loan, title loan, personal loan, or advance loan → **Personal or payday loan**
   - All other products keep their names.
3. **Credit bureaus** are excluded from the bank benchmark. They were 88.6% of complaints in 2026 and 51.5% in 2021.
4. **Tampa Bay** = Florida complaints with ZIP prefixes 335, 336, 337, 346.
5. **Timing metrics** exclude the 7,050 complaints with negative receipt-to-company days.
6. **Relief rate** = monetary + non-monetary relief (+ legacy "Closed with relief") ÷ closed complaints. "In progress" and "Untimely response" are excluded from the denominator.
7. **Timely rate** is reported but not used as a main benchmark (about 99% everywhere).
8. **Discover** stays separate from Capital One (acquired in 2025); noted as a caveat.