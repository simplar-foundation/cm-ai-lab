# RFI Analysis: Canyon View Medical Office Building

*Synthetic data. Data as of November 06, 2026 (the latest date in the log); all "as of" figures use that date.*

## Method and judgment calls

- **Calendar days** (weekends count) = `date_answered` minus `date_submitted`.
- **Void RFIs excluded** from average-days figures (they were withdrawn or duplicates).
- **Open RFIs excluded from averages** because they have no answer date yet. Averages are based on
  **229 answered RFIs** out of 258 total (17 Open, 12 Void).
- **Past due** = status Open and `date_required` earlier than 2026-11-06.
- **Monthly counts** include every RFI submitted, Void or not.

## Key findings

- Overall, an RFI took **8.5 calendar days** on average to be answered.
- **Slowest discipline:** Fire Protection (11.1 days). **Fastest:** Structural (5.2 days).
- **Slowest responder:** Owner (17.2 days). **Fastest:** Structural Engineer (5.0 days).
- **11 of 17 Open RFIs are past due** as of the export date; the most overdue is RFI-079 at 218 days late.
- **Busiest month:** 2026-05 with 33 RFIs submitted.

## Average days to answer, by discipline

![Average days to answer by discipline](outputs/avg_days_by_discipline.png)

| discipline | rfis_answered | avg_days | median_days | max_days |
|---|---|---|---|---|
| Fire Protection | 21 | 11.1 | 9.0 | 26 |
| Mechanical | 37 | 10.7 | 10.0 | 25 |
| Electrical | 31 | 10.7 | 8.0 | 34 |
| Plumbing | 13 | 9.4 | 9.0 | 17 |
| Architectural | 71 | 7.7 | 5.0 | 42 |
| Civil | 21 | 6.6 | 5.0 | 22 |
| Structural | 35 | 5.2 | 4.0 | 11 |

## Average days to answer, by assigned_to

| assigned_to | rfis_answered | avg_days | median_days | max_days |
|---|---|---|---|---|
| Owner | 8 | 17.2 | 11.0 | 42 |
| MEP Engineer | 98 | 10.5 | 9.0 | 34 |
| Architect | 69 | 6.9 | 5.0 | 32 |
| Civil Engineer | 21 | 6.6 | 5.0 | 22 |
| Structural Engineer | 33 | 5.0 | 4.0 | 11 |

## Open RFIs past due (as of 2026-11-06)

| rfi_id | discipline | priority | assigned_to | date_required | days_past_due |
|---|---|---|---|---|---|
| RFI-079 | Electrical | Low | MEP Engineer | 2026-04-02 | 218 |
| RFI-093 | Mechanical | Low | MEP Engineer | 2026-04-23 | 197 |
| RFI-124 | Fire Protection | Medium | MEP Engineer | 2026-05-20 | 170 |
| RFI-122 | Mechanical | Low | MEP Engineer | 2026-05-22 | 168 |
| RFI-139 | Mechanical | Medium | MEP Engineer | 2026-06-03 | 156 |
| RFI-145 | Mechanical | Medium | MEP Engineer | 2026-06-11 | 148 |
| RFI-155 | Mechanical | Medium | MEP Engineer | 2026-06-22 | 137 |
| RFI-158 | Plumbing | Low | MEP Engineer | 2026-07-02 | 127 |
| RFI-176 | Mechanical | Medium | MEP Engineer | 2026-07-22 | 107 |
| RFI-224 | Electrical | Medium | MEP Engineer | 2026-09-24 | 43 |
| RFI-250 | Mechanical | Medium | MEP Engineer | 2026-11-04 | 2 |

## RFIs submitted per month

| month | rfis_submitted | of_which_void |
|---|---|---|
| 2025-11 | 5 | 0 |
| 2025-12 | 17 | 0 |
| 2026-01 | 20 | 2 |
| 2026-02 | 15 | 2 |
| 2026-03 | 25 | 1 |
| 2026-04 | 25 | 1 |
| 2026-05 | 33 | 1 |
| 2026-06 | 26 | 2 |
| 2026-07 | 20 | 1 |
| 2026-08 | 27 | 2 |
| 2026-09 | 18 | 0 |
| 2026-10 | 19 | 0 |
| 2026-11 | 8 | 0 |

*Tables are also saved as CSV files in `outputs/`.*
