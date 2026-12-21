# Memo: Capital One complaint health vs. peer banks

**To:** Maria Alvarez, VP Customer Experience  
**From:** Praharsha Pinenty, Data Analyst  
**Data:** CFPB Consumer Complaint Database, Jan 2021 – Nov 2026 (complete months)

## Bottom line
Complaint growth is real and the main gap versus peers is how often we give relief on **credit card** complaints.
January 2025 was a one-off operational spike, not the trend, and should be excluded when we track growth.

## What we found
1. **Growth is underlying, not a blip.** Complaints are up **8.1% year to date**, but **30.2% when the January 2025
   spike is excluded**, because that one month inflated last year's base.
2. **January 2025 was a single event.** 7,601 complaints against roughly 2,201 expected, almost all checking-account
   "Managing an account" complaints (4,474 vs. 163 normally). The timing matches a widely reported third-party
   processing outage. It has not recurred.
3. **We give relief less often than most peers.** 16.6% of closed complaints end with relief: **4th of 5**
   (Citibank 43.8%, Bank of America 30.4%, Wells Fargo 20.4%, JPMorgan Chase 15.9%).
4. **The gap is in credit cards.** Card relief is 22.4% for us vs. 42.7% at Citibank and 38.8% at Bank of America.
5. **Statement disputes are rising fastest:** "Problem with a purchase shown on your statement" +146%
   (1,891 → 4,649).
6. **Older Americans** are a growing share of our complaints (6.64% → 8.11%, statistically significant).

## Recommendations
| # | Action | Owner | Measure of success |
|---|---|---|---|
| 1 | Review card dispute handling for "purchase shown on statement" complaints: sample 100 closed cases, compare with Citi/BofA outcomes | Card Operations | Card relief rate toward peer median within 2 quarters |
| 2 | Track complaint growth **excluding one-off incidents**; add an incident flag to the monthly report | CX Analytics | Report shows both numbers every month |
| 3 | Vendor-outage playbook: proactive customer communication within 24 hours of a processing incident | Deposits + Vendor Mgmt | Next incident's complaint spike < 2× normal |
| 4 | Older-customer review: check whether issues differ for customers tagged "Older American" | CX + Compliance | Findings memo next quarter |

## How to read these numbers
- Counts are not adjusted for customer numbers; compare **rates and trends**, not raw volume between banks.
- CFPB complaints are not verified, and relief categories are self-reported by each bank.
- The dashboard (Power BI, 3 pages) refreshes from the warehouse daily and shows complete months only.
