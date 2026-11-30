# RFI Analysis: Canyon View Medical Office Building

*Synthetic data. Data as of October 30, 2026 (the latest date in the log); all "as of" figures use that date.*

## Method and judgment calls

- **Calendar days** (weekends count) = `date_answered` minus `date_submitted`.
- **Void RFIs excluded** from average-days figures (they were withdrawn or duplicates).
- **Open RFIs excluded from averages** because they have no answer date yet. Averages are based on
  **221 answered RFIs** out of 250 total (17 Open, 12 Void).
- **Past due** = status Open and `date_required` earlier than 2026-10-30.
- **Monthly counts** include every RFI submitted, Void or not.

## Key findings

- Overall, an RFI took **8.4 calendar days** on average to be answered.
- **Slowest discipline:** Fire Protection (11.3 days). **Fastest:** Structural (5.2 days).
- **Slowest responder:** Owner (17.2 days). **Fastest:** Structural Engineer (5.0 days).
- **13 of 17 Open RFIs are past due** as of the export date; the most overdue is RFI-079 at 211 days late.
- **Busiest month:** 2026-05 with 33 RFIs submitted.

## Average days to answer, by discipline

![Average days to answer by discipline](outputs/avg_days_by_discipline.png)

| discipline | rfis_answered | avg_days | median_days | max_days |
|---|---|---|---|---|
| Fire Protection | 19 | 11.3 | 9.0 | 26 |
| Mechanical | 37 | 10.7 | 10.0 | 25 |
| Electrical | 29 | 9.6 | 8.0 | 27 |
| Plumbing | 12 | 9.4 | 9.5 | 17 |
| Architectural | 68 | 7.8 | 5.0 | 42 |
| Civil | 21 | 6.6 | 5.0 | 22 |
| Structural | 35 | 5.2 | 4.0 | 11 |

## Average days to answer, by assigned_to

| assigned_to | rfis_answered | avg_days | median_days | max_days |
|---|---|---|---|---|
| Owner | 8 | 17.2 | 11.0 | 42 |
| MEP Engineer | 93 | 10.2 | 9.0 | 26 |
| Architect | 66 | 7.0 | 5.0 | 32 |
| Civil Engineer | 21 | 6.6 | 5.0 | 22 |
| Structural Engineer | 33 | 5.0 | 4.0 | 11 |

## Open RFIs past due (as of 2026-10-30)

| rfi_id | discipline | priority | assigned_to | date_required | days_past_due |
|---|---|---|---|---|---|
| RFI-079 | Electrical | Low | MEP Engineer | 2026-04-02 | 211 |
| RFI-093 | Mechanical | Low | MEP Engineer | 2026-04-23 | 190 |
| RFI-124 | Fire Protection | Medium | MEP Engineer | 2026-05-20 | 163 |
| RFI-122 | Mechanical | Low | MEP Engineer | 2026-05-22 | 161 |
| RFI-139 | Mechanical | Medium | MEP Engineer | 2026-06-03 | 149 |
| RFI-145 | Mechanical | Medium | MEP Engineer | 2026-06-11 | 141 |
| RFI-155 | Mechanical | Medium | MEP Engineer | 2026-06-22 | 130 |
| RFI-158 | Plumbing | Low | MEP Engineer | 2026-07-02 | 120 |
| RFI-176 | Mechanical | Medium | MEP Engineer | 2026-07-22 | 100 |
| RFI-224 | Electrical | Medium | MEP Engineer | 2026-09-24 | 36 |
| RFI-233 | Electrical | Medium | MEP Engineer | 2026-10-09 | 21 |
| RFI-243 | Electrical | Low | MEP Engineer | 2026-10-29 | 1 |
| RFI-248 | Architectural | High | Architect | 2026-10-29 | 1 |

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

*Tables are also saved as CSV files in `outputs/`.*
