# Business Questions: Bank Complaint Intelligence

## Stakeholder (role-play)
Maria Alvarez, VP of Customer Experience at a large US retail bank (fictional person).
Focal bank: **Capital One**, benchmarked against **JPMorgan Chase, Bank of America,
Wells Fargo and Citibank**. **Discover** is reported separately and also combined with
Capital One from May 2025 (merger). Independent analysis of public CFPB data; not
affiliated with any bank.

> "Where are our complaints coming from, are they getting worse, how do we compare
> with our peers, and what should we fix first?"

## Questions
1. **Trends:** Which products and issues are growing fastest, market-wide and for us?
2. **Root causes:** For each of our products, which issues drive most complaints?
3. **Peer benchmark:** How do we compare with peers on complaint mix, timely
   response rate and relief rate?
4. **Florida focus:** Where are our complaints concentrated in Florida and Tampa Bay?
5. **Vulnerable customers:** Are complaints tagged Older American or Servicemember rising?
6. **Action:** What should we fix first, and what is the expected impact?

## Definitions
| Metric | Definition |
|---|---|
| Complaint | One row (one Complaint ID), dated by **Date received** |
| Timely response rate | "Timely response?" = Yes ÷ complaints with a company response |
| Closed complaint | Any "Company response to consumer" except `In progress` |
| Relief rate | (Closed with monetary relief + Closed with non-monetary relief) ÷ closed complaints |
| Mix | Share of a company's complaints by product or issue |

## Rules
- **Compare rates and shares, not raw counts.** Bigger banks have more customers,
  so raw volume alone is misleading.
- **Credit bureaus** (Equifax, Experian, TransUnion) are excluded from the bank
  benchmark but included in the market overview.
- **Window:** Jan 2021 – Dec 2025 for trends. 2026 YTD is reported separately and
  flagged: the CFPB added filing friction for credit-reporting complaints (Feb 2026)
  and stopped publishing narratives (Aug 2026), so 2026 changes may reflect policy,
  not customers. "Last complete month" is based on the latest date in the file.
- **Relief rates** fell market-wide in late 2025. Compare us with peers in the same
  period, not with our own history alone.
- **Data snapshot:** downloaded 2026-12-15; latest Date received in file: 2026-12-15 (last complete month: Nov 2026). 19,870,247 rows, 15 columns, CSV 6.0 GB.
- **Caveat:** complaints are not a representative sample of all customer experiences,
  and complaints about banks under $10B in assets are not in the database.