"""RFI log analysis for the Canyon View Medical Office Building (synthetic data).

What this script does:
  1. Average calendar days to answer, by discipline and by assigned_to (Void RFIs left out)
  2. Open RFIs that are past due as of the export date
  3. RFIs submitted per month
  4. Saves tables + a bar chart to outputs/ and writes REPORT.md

Run it with:  python rfi_analysis.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw charts straight to files (no pop-up window needed)
import matplotlib.pyplot as plt
import pandas as pd

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)  # create the outputs/ folder if it is not there yet

# ---------------------------------------------------------------------------
# Step 1: Load the data (read-only; rfi_log.csv is never modified)
# ---------------------------------------------------------------------------
# parse_dates turns the text dates into real dates so we can subtract them.
rfi = pd.read_csv(
    ROOT / "rfi_log.csv",
    parse_dates=["date_submitted", "date_required", "date_answered"],
)

# The "as of" date is the LATEST date that appears in the log (the newest date_submitted or
# date_answered), not today's date. That way the script works for every new export of the log.
# (For the current export this is 2026-10-30, the same date the README gives.)
EXPORT_DATE = max(rfi["date_submitted"].max(), rfi["date_answered"].max())

# ---------------------------------------------------------------------------
# Step 2: Average days to answer
# ---------------------------------------------------------------------------
# Judgment calls:
#  - CALENDAR days (every day counts, including weekends), per the README default.
#  - Void RFIs are excluded (they were withdrawn or duplicates, not real answers).
#  - Open RFIs have no answer date yet, so they cannot be averaged; only RFIs
#    with an answer date (the Closed ones) are included.
non_void = rfi[rfi["status"] != "Void"]
answered = non_void[non_void["date_answered"].notna()].copy()
answered["days_to_answer"] = (answered["date_answered"] - answered["date_submitted"]).dt.days


def summarize(group_col):
    """Count, average, median and max days to answer for each group."""
    table = (
        answered.groupby(group_col)["days_to_answer"]
        .agg(rfis_answered="count", avg_days="mean", median_days="median", max_days="max")
        .round(1)
        .sort_values("avg_days", ascending=False)
        .reset_index()
    )
    return table


by_discipline = summarize("discipline")
by_assigned = summarize("assigned_to")
overall_avg = answered["days_to_answer"].mean()

by_discipline.to_csv(OUT / "avg_days_by_discipline.csv", index=False)
by_assigned.to_csv(OUT / "avg_days_by_assigned_to.csv", index=False)

# ---------------------------------------------------------------------------
# Step 3: Open RFIs past due as of the export date
# ---------------------------------------------------------------------------
# Past due = still Open AND the required date is BEFORE the export date.
# (An RFI due exactly on 10/30 is due today, so it is not yet late.)
open_rfis = rfi[rfi["status"] == "Open"].copy()
past_due = open_rfis[open_rfis["date_required"] < EXPORT_DATE].copy()
past_due["days_past_due"] = (EXPORT_DATE - past_due["date_required"]).dt.days
past_due = past_due.sort_values("days_past_due", ascending=False)
past_due_cols = [
    "rfi_id", "date_submitted", "discipline", "subject", "priority",
    "assigned_to", "date_required", "days_past_due",
]
past_due[past_due_cols].to_csv(OUT / "open_rfis_past_due.csv", index=False)

# ---------------------------------------------------------------------------
# Step 4: RFIs submitted per month
# ---------------------------------------------------------------------------
# All 250 RFIs are counted (a Void RFI was still submitted); a separate column
# shows how many of each month's RFIs were later voided.
rfi["month"] = rfi["date_submitted"].dt.to_period("M").astype(str)  # e.g. "2025-11"
per_month = (
    rfi.groupby("month")
    .agg(rfis_submitted=("rfi_id", "count"), of_which_void=("status", lambda s: (s == "Void").sum()))
    .reset_index()
)
per_month.to_csv(OUT / "rfis_per_month.csv", index=False)

# ---------------------------------------------------------------------------
# Step 5: Bar chart of average days by discipline
# ---------------------------------------------------------------------------
chart_data = by_discipline.sort_values("avg_days")  # smallest at top of a horizontal chart
fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.barh(chart_data["discipline"], chart_data["avg_days"], color="#2a6f97")
ax.bar_label(bars, fmt="%.1f", padding=3)  # write the value at the end of each bar
ax.axvline(overall_avg, color="#c0392b", linestyle="--", linewidth=1)
# y=1.0 in axis coordinates puts the label at the very top of the plot, clear of the axis numbers
ax.text(overall_avg, 1.0, f" Overall avg {overall_avg:.1f}", color="#c0392b", fontsize=9,
        va="bottom", transform=ax.get_xaxis_transform())
ax.set_xlabel("Average calendar days from submittal to answer")
ax.set_title("Average Days to Answer RFIs, by Discipline\n(answered RFIs only; Void excluded)")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "avg_days_by_discipline.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Step 6: Write REPORT.md
# ---------------------------------------------------------------------------
slowest_d = by_discipline.iloc[0]
fastest_d = by_discipline.iloc[-1]
slowest_a = by_assigned.iloc[0]
fastest_a = by_assigned.iloc[-1]
busiest = per_month.loc[per_month["rfis_submitted"].idxmax()]


def md_table(df):
    """Turn a pandas table into a Markdown table (no extra packages needed)."""
    header = "| " + " | ".join(df.columns) + " |"
    divider = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([header, divider] + rows)


pd_show = past_due[["rfi_id", "discipline", "priority", "assigned_to", "date_required", "days_past_due"]].copy()
pd_show["date_required"] = pd_show["date_required"].dt.strftime("%Y-%m-%d")

report = f"""# RFI Analysis: Canyon View Medical Office Building

*Synthetic data. Data as of {EXPORT_DATE:%B %d, %Y} (the latest date in the log); all "as of" figures use that date.*

## Method and judgment calls

- **Calendar days** (weekends count) = `date_answered` minus `date_submitted`.
- **Void RFIs excluded** from average-days figures (they were withdrawn or duplicates).
- **Open RFIs excluded from averages** because they have no answer date yet. Averages are based on
  **{len(answered)} answered RFIs** out of {len(rfi)} total ({(rfi['status'] == 'Open').sum()} Open, {(rfi['status'] == 'Void').sum()} Void).
- **Past due** = status Open and `date_required` earlier than {EXPORT_DATE:%Y-%m-%d}.
- **Monthly counts** include every RFI submitted, Void or not.

## Key findings

- Overall, an RFI took **{overall_avg:.1f} calendar days** on average to be answered.
- **Slowest discipline:** {slowest_d['discipline']} ({slowest_d['avg_days']} days). **Fastest:** {fastest_d['discipline']} ({fastest_d['avg_days']} days).
- **Slowest responder:** {slowest_a['assigned_to']} ({slowest_a['avg_days']} days). **Fastest:** {fastest_a['assigned_to']} ({fastest_a['avg_days']} days).
- **{len(past_due)} of {len(open_rfis)} Open RFIs are past due** as of the export date; the most overdue is {past_due.iloc[0]['rfi_id'] if len(past_due) else 'n/a'} at {past_due.iloc[0]['days_past_due'] if len(past_due) else 0} days late.
- **Busiest month:** {busiest['month']} with {busiest['rfis_submitted']} RFIs submitted.

## Average days to answer, by discipline

![Average days to answer by discipline](outputs/avg_days_by_discipline.png)

{md_table(by_discipline)}

## Average days to answer, by assigned_to

{md_table(by_assigned)}

## Open RFIs past due (as of {EXPORT_DATE:%Y-%m-%d})

{md_table(pd_show) if len(pd_show) else "None."}

## RFIs submitted per month

{md_table(per_month)}

*Tables are also saved as CSV files in `outputs/`.*
"""
(ROOT / "REPORT.md").write_text(report)

# ---------------------------------------------------------------------------
# Step 7: Print the key numbers so you can check them
# ---------------------------------------------------------------------------
print(f"Answered RFIs used for averages: {len(answered)}  |  overall avg: {overall_avg:.2f} days")
print("\nAverage days by discipline:\n", by_discipline.to_string(index=False))
print("\nAverage days by assigned_to:\n", by_assigned.to_string(index=False))
print(f"\nOpen RFIs: {len(open_rfis)}  |  past due: {len(past_due)}")
print(past_due[past_due_cols].to_string(index=False))
print("\nRFIs per month:\n", per_month.to_string(index=False))
print("\nWrote REPORT.md and files in outputs/")
