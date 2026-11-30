"""Weekly RFI dashboard for the OAC meeting (Canyon View Medical Office Building, synthetic data).

What this script does:
  1. Reads rfi_log.csv (read-only) and works out every number shown on the dashboard
  2. Draws a 1920 x 1080 one-page dashboard (KPI cards, two charts, oldest-open table)
  3. Saves it as outputs/rfi_dashboard.png AND as index.html (a self-contained web page
     that matches the design, with the IBM Plex fonts from fonts/ embedded in the file)

Run it with:  python dashboard.py

Judgment calls (same as rfi_analysis.py):
  - CALENDAR days, not working days.
  - Void RFIs are excluded from every figure (withdrawn or duplicates).
  - Past due = still Open and date_required is BEFORE the export date (due today is not late).
  - "As of" date is the LATEST date in the log (newest date_submitted or date_answered), not
    today's date, so the dashboard works for every new export of rfi_log.csv.
"""

import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw straight to a file (no pop-up window needed)
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import pandas as pd

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

# Colors taken from the design
ACCENT = "#1D4ED8"        # blue used for "above average" bars and the header label
INK = "#111827"           # main text
GREY = "#4B5563"          # secondary text
BG = "#F4F6F9"            # page background
CARD = "#FFFFFF"
BORDER = "#DDE2E8"
TRACK = "#EEF1F5"         # empty part of a bar
MUTED_BAR = "#A9B8CC"     # bars at or below the project average
ALERT = "#C2410C"         # past due (orange-red)
ALERT_DARK = "#9A3412"
ALERT_BG = "#FFF4EC"
NOT_DUE = "#BFD0EA"

# ---------------------------------------------------------------------------
# Step 1: Load the data and work out every number
# ---------------------------------------------------------------------------
rfi = pd.read_csv(
    ROOT / "rfi_log.csv",
    parse_dates=["date_submitted", "date_required", "date_answered"],
)
# "As of" date = the latest date in the log (not today's date), so new exports just work.
EXPORT_DATE = max(rfi["date_submitted"].max(), rfi["date_answered"].max())
WEEK_START = EXPORT_DATE - pd.Timedelta(days=6)     # "this week" = the 7 days ending on the as-of date
LAST_WEEK_END = WEEK_START - pd.Timedelta(days=1)   # the day before, used to compare open counts

real = rfi[rfi["status"] != "Void"].copy()   # drop Void RFIs everywhere
n_void = (rfi["status"] == "Void").sum()

open_rfis = real[real["status"] == "Open"].copy()
open_rfis["past_due"] = open_rfis["date_required"] < EXPORT_DATE
open_rfis["days_open"] = (EXPORT_DATE - open_rfis["date_submitted"]).dt.days
open_rfis["days_late"] = (EXPORT_DATE - open_rfis["date_required"]).dt.days

closed = real[real["date_answered"].notna()].copy()
closed["days_to_answer"] = (closed["date_answered"] - closed["date_submitted"]).dt.days
closed["late"] = closed["date_answered"] > closed["date_required"]  # answered after it was due
overall_avg = closed["days_to_answer"].mean()

# KPI card 1: open RFIs by priority
n_open = len(open_rfis)
prio = open_rfis["priority"].value_counts()
prio_text = " · ".join(f"{prio.get(p, 0)} {p}" for p in ["High", "Medium", "Low"])

# KPI card 2: past due
n_past = int(open_rfis["past_due"].sum())
n_100 = int((open_rfis["days_late"] >= 100).sum())

# KPI card 3: this week. Open count last week = RFIs submitted by the day before this week and not yet answered then.
new_week = int(real["date_submitted"].between(WEEK_START, EXPORT_DATE).sum())
answered_week = int(real["date_answered"].between(WEEK_START, EXPORT_DATE).sum())
open_last_week = int(
    ((real["date_submitted"] <= LAST_WEEK_END)
     & (real["date_answered"].isna() | (real["date_answered"] > LAST_WEEK_END))).sum()
)
week_label = (f"{WEEK_START:%b} {WEEK_START.day}–{EXPORT_DATE.day}" if WEEK_START.month == EXPORT_DATE.month
              else f"{WEEK_START:%b} {WEEK_START.day} – {EXPORT_DATE:%b} {EXPORT_DATE.day}")
delta = n_open - open_last_week
delta_text = (f"Open count up {delta} from last week" if delta > 0
              else f"Open count down {-delta} from last week" if delta < 0
              else "Open count unchanged from last week")

# KPI card 5: open RFIs with cost impact (Yes = confirmed, TBD = not known yet)
cost = open_rfis["cost_impact"].value_counts()
n_cost_yes, n_cost_tbd = int(cost.get("Yes", 0)), int(cost.get("TBD", 0))

# Chart 1: average days to answer by discipline + % answered late
disc = (
    closed.groupby("discipline")
    .agg(avg=("days_to_answer", "mean"), late=("late", "mean"))
    .sort_values("avg", ascending=False)
)

# Chart 2: who is holding the open RFIs (past due vs not yet due)
holders = (
    open_rfis.groupby("assigned_to")["past_due"]
    .agg(total="count", past="sum")
    .sort_values("total", ascending=False)
)
mep = open_rfis[open_rfis["assigned_to"] == "MEP Engineer"]
mep_by_trade = (
    mep.groupby("discipline")["past_due"].agg(total="count", past="sum")
    .sort_values("total", ascending=False)
)
mep_note = " · ".join(f"{d} {int(r.total)} ({int(r.past)} past due)" for d, r in mep_by_trade.iterrows())
all_holders = ["Architect", "Structural Engineer", "MEP Engineer", "Civil Engineer", "Owner"]
nobody = [h.replace(" Engineer", "") for h in all_holders if h not in holders.index]

# Table: oldest open RFIs (longest time since submitted)
N_TABLE = 8
oldest = open_rfis.sort_values("days_open", ascending=False).head(N_TABLE)
oldest_holders = oldest["assigned_to"].unique()
oldest_note = (f"{len(oldest)} of {n_open} · all held by {oldest_holders[0]}"
               if len(oldest_holders) == 1 else f"{len(oldest)} of {n_open}")

# ---------------------------------------------------------------------------
# Step 2: Drawing helpers
# ---------------------------------------------------------------------------
# The figure is 1920 x 1080 pixels (19.2 x 10.8 inches at 100 dpi). We draw on one big
# axes whose coordinates are pixels, with y=0 at the TOP, so positions match the design.
fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1920)
ax.set_ylim(1080, 0)
ax.axis("off")
FONT = "DejaVu Sans"  # the design uses IBM Plex Sans; DejaVu is the font matplotlib ships with
# DejaVu letters are wider than IBM Plex, so smaller text (not the big KPI numbers) is shrunk a bit
# to keep the layout from colliding.
TEXT_SCALE = 0.88


def text(x, y, s, px, weight="normal", color=INK, ha="left", va="baseline", **kw):
    """Write text at pixel position (x, y). Font size is given in pixels like the design."""
    size = px if px >= 60 else px * TEXT_SCALE
    return ax.text(x, y, s, fontsize=size * 0.72, fontweight=weight, color=color,
                   ha=ha, va=va, family=kw.pop("family", FONT), **kw)


def flow(x, y, parts):
    """Write several text pieces side by side on one baseline (e.g. '5 new 1 answered')."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for s, px, weight, color, gap in parts:
        t = text(x, y, s, px, weight, color)
        w = t.get_window_extent(renderer).width  # width in pixels
        x += w + gap


def box(x, y, w, h, fill=CARD, edge=BORDER, lw=1, radius=10):
    """Rounded rectangle (a 'card')."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                                facecolor=fill, edgecolor=edge, linewidth=lw * 0.72))


def bar(x, y, w, h, color):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor="none"))


def hline(x1, x2, y, color, lw):
    ax.plot([x1, x2], [y, y], color=color, linewidth=lw * 0.72, solid_capstyle="butt")


# ---------------------------------------------------------------------------
# Step 3: Header
# ---------------------------------------------------------------------------
text(48, 66, "4-STORY MEDICAL OFFICE BUILDING", 20, "bold", ACCENT)
text(48, 112, "RFI Status — Weekly OAC Meeting", 44, "bold")
text(1872, 62, "DATA AS OF", 18, "bold", GREY, ha="right")
text(1872, 110, f"{EXPORT_DATE:%a, %b} {EXPORT_DATE.day}, {EXPORT_DATE.year}", 30, "bold", ha="right")
hline(48, 1872, 130, INK, 3)

# ---------------------------------------------------------------------------
# Step 4: KPI cards (five across)
# ---------------------------------------------------------------------------
CARD_Y, CARD_H, GAP = 154, 172, 20
CARD_W = (1824 - 4 * GAP) / 5


def kpi_x(i):
    return 48 + i * (CARD_W + GAP)


def kpi_label(i, s, color=GREY):
    text(kpi_x(i) + 24, CARD_Y + 42, s.upper(), 19, "bold", color)


# 1. Open RFIs
box(kpi_x(0), CARD_Y, CARD_W, CARD_H)
kpi_label(0, "Open RFIs")
text(kpi_x(0) + 24, CARD_Y + 118, str(n_open), 72, "bold")
text(kpi_x(0) + 24, CARD_Y + 150, prio_text, 19, color="#374151")

# 2. Past due (highlighted orange card)
box(kpi_x(1), CARD_Y, CARD_W, CARD_H, fill=ALERT_BG, edge=ALERT, lw=2)
kpi_label(1, "Past due", ALERT_DARK)
flow(kpi_x(1) + 24, CARD_Y + 118, [
    (str(n_past), 72, "bold", ALERT, 14),
    (f"{n_past / n_open:.0%} of open", 26, "bold", ALERT_DARK, 0),
])
text(kpi_x(1) + 24, CARD_Y + 150, f"{n_100} are 100+ days late", 19, "bold", "#7C2D12")

# 3. This week
box(kpi_x(2), CARD_Y, CARD_W, CARD_H)
kpi_label(2, f"This week · {week_label}")
flow(kpi_x(2) + 24, CARD_Y + 118, [
    (str(new_week), 72, "bold", INK, 10),
    ("new", 26, "bold", "#374151", 18),
    (str(answered_week), 72, "bold", "#6B7280", 10),
    ("answered", 26, "bold", "#374151", 0),
])
text(kpi_x(2) + 24, CARD_Y + 150, delta_text, 19, color="#374151")

# 4. Average days to answer
box(kpi_x(3), CARD_Y, CARD_W, CARD_H)
kpi_label(3, "Avg days to answer")
flow(kpi_x(3) + 24, CARD_Y + 118, [
    (f"{overall_avg:.1f}", 72, "bold", INK, 10),
    ("days", 26, "bold", "#374151", 0),
])
text(kpi_x(3) + 24, CARD_Y + 150, f"All {len(closed)} closed RFIs, to date", 19, color="#374151")

# 5. Open with cost impact
box(kpi_x(4), CARD_Y, CARD_W, CARD_H)
kpi_label(4, "Open w/ cost impact")
flow(kpi_x(4) + 24, CARD_Y + 118, [
    (str(n_cost_yes + n_cost_tbd), 72, "bold", INK, 10),
    (f"of {n_open}", 26, "bold", "#374151", 0),
])
text(kpi_x(4) + 24, CARD_Y + 150, f"{n_cost_yes} confirmed · {n_cost_tbd} TBD", 19, color="#374151")

# ---------------------------------------------------------------------------
# Step 5: Left column, top card: average days to answer by discipline
# ---------------------------------------------------------------------------
MAIN_Y, MAIN_BOTTOM = 350, 1004
LX, LW = 48, 760                       # left column x and width
TOP_H = 372
box(LX, MAIN_Y, LW, TOP_H)
text(LX + 24, MAIN_Y + 44, "Avg days to answer by discipline", 26, "bold")
text(LX + LW - 24, MAIN_Y + 44, "closed RFIs · % answered late", 17, color=GREY, ha="right")

track_x = LX + 24 + 170 + 12                     # where bars start
track_w = (LX + LW - 24) - 64 - 12 - 64 - 12 - track_x
scale_max = 12                                   # a 12-day bar fills the whole track
row_y = MAIN_Y + 80
ROW_H = 36
for i, (name, r) in enumerate(disc.iterrows()):
    y = row_y + i * ROW_H
    text(LX + 24, y + 16, name, 20, "normal")
    bar(track_x, y, track_w, 22, TRACK)
    bar(track_x, y, track_w * r["avg"] / scale_max, 22, ACCENT if r["avg"] > overall_avg else MUTED_BAR)
    text(track_x + track_w + 12 + 64, y + 17, f"{r['avg']:.1f}", 20, "bold", ha="right")
    text(LX + LW - 24, y + 17, f"{r['late']:.0%}", 18, color=GREY, ha="right")

# dashed line at the project average, drawn over all the rows
avg_x = track_x + track_w * overall_avg / scale_max
ax.plot([avg_x, avg_x], [row_y - 5, row_y + (len(disc) - 1) * ROW_H + 27],
        color=INK, linewidth=2 * 0.72, linestyle=(0, (3, 2)))

# legend
ly = MAIN_Y + TOP_H - 22
lx = LX + 24 + 182
ax.plot([lx, lx], [ly - 9, ly + 5], color=INK, linewidth=2 * 0.72, linestyle=(0, (3, 2)))
t = text(lx + 10, ly + 5, f"Project avg {overall_avg:.1f} days", 16, color=GREY)
lx += 10 + 160 + 22
bar(lx, ly - 8, 14, 14, ACCENT)
text(lx + 22, ly + 5, "Above avg", 16, color=GREY)
lx += 22 + 90 + 22
bar(lx, ly - 8, 14, 14, MUTED_BAR)
text(lx + 22, ly + 5, "At or below", 16, color=GREY)

# ---------------------------------------------------------------------------
# Step 6: Left column, bottom card: who is holding the open RFIs
# ---------------------------------------------------------------------------
BY = MAIN_Y + TOP_H + 24
BH = MAIN_BOTTOM - BY
box(LX, BY, LW, BH)
text(LX + 24, BY + 44, "Who is holding the open RFIs", 26, "bold")
# legend (top right)
lgx = LX + LW - 24
text(lgx, BY + 42, "Not yet due", 16, color=GREY, ha="right")
bar(lgx - 100 - 22, BY + 29, 14, 14, NOT_DUE)
text(lgx - 100 - 22 - 16, BY + 42, "Past due", 16, color=GREY, ha="right")
bar(lgx - 100 - 22 - 16 - 62 - 22, BY + 29, 14, 14, ALERT)

h_track_x = LX + 24 + 170 + 12
h_track_w = (LX + LW - 24) - 150 - 12 - h_track_x
max_total = holders["total"].max()
for i, (name, r) in enumerate(holders.iterrows()):
    y = BY + 66 + i * 44
    total, past = int(r["total"]), int(r["past"])
    not_due = total - past
    text(LX + 24, y + 24, name, 20, "bold")
    unit = h_track_w / max_total                     # pixels per RFI
    x = h_track_x
    if past:
        w = max(past * unit, 34)
        bar(x, y, w, 34, ALERT)
        text(x + 10, y + 24, str(past), 18, "bold", "#FFFFFF")
        x += w
    if not_due:
        w = max(not_due * unit, 34)
        bar(x, y, w, 34, NOT_DUE)
        text(x + 10, y + 24, str(not_due), 18, "bold", INK)
    text(LX + LW - 24, y + 24, f"{total} open", 20, "bold", ha="right")

note_h = 80
box(LX + 24, BY + BH - 18 - note_h, LW - 48, note_h, fill=BG, edge=BG, radius=8)
note = f"MEP open by trade: {mep_note}."
if nobody:
    note += f" Nothing open with {', '.join(nobody[:-1]) + (' or ' if len(nobody) > 1 else '') + nobody[-1]}."
wrapped = textwrap.wrap(note, width=70)
for i, line in enumerate(wrapped[:3]):
    text(LX + 40, BY + BH - 18 - note_h + 28 + i * 24, line, 18, color="#374151")

# ---------------------------------------------------------------------------
# Step 7: Right column: oldest open RFIs table
# ---------------------------------------------------------------------------
RX = LX + LW + 24
RW = 1872 - RX
box(RX, MAIN_Y, RW, MAIN_BOTTOM - MAIN_Y)
text(RX + 24, MAIN_Y + 44, "Oldest open RFIs", 26, "bold")
text(RX + RW - 24, MAIN_Y + 44, oldest_note, 17, color=GREY, ha="right")

c_id, c_subj = RX + 24, RX + 24 + 120
c_due = c_subj + 460
c_open, c_late = RX + RW - 24 - 230, RX + RW - 24 - 110   # right-aligned numeric columns
c_cost = RX + RW - 24 - 60
head_y = MAIN_Y + 92
for x, s, ha in [(c_id, "RFI", "left"), (c_subj, "SUBJECT / SUBMITTED BY", "left"),
                 (c_due, "DUE", "left"), (c_open, "DAYS OPEN", "right"),
                 (c_late, "DAYS LATE", "right"), (c_cost, "COST", "left")]:
    text(x, head_y, s, 16, "bold", GREY, ha=ha)
hline(RX + 24, RX + RW - 24, head_y + 12, INK, 2)

row_top = head_y + 12
row_h = (MAIN_BOTTOM - 18 - row_top) / N_TABLE
for i, (_, r) in enumerate(oldest.iterrows()):
    y = row_top + i * row_h
    mid = y + row_h / 2
    text(c_id, mid + 6, r["rfi_id"], 18, "bold", family="DejaVu Sans Mono")
    text(c_subj, mid - 2, r["subject"], 19, "bold")
    text(c_subj, mid + 21, f"{r['discipline']} · {r['submitted_by']}", 15, color=GREY)
    text(c_due, mid + 7, f"{r['date_required']:%b} {r['date_required'].day}", 19)
    text(c_open, mid + 7, str(r["days_open"]), 19, ha="right")
    text(c_late, mid + 7, str(max(r["days_late"], 0)), 19, "bold", ALERT, ha="right")
    text(c_cost, mid + 7, r["cost_impact"], 19)
    hline(RX + 24, RX + RW - 24, y + row_h, "#E5E7EB", 1)

# ---------------------------------------------------------------------------
# Step 8: Footer and save
# ---------------------------------------------------------------------------
text(48, 1044, f"Past due = response-required date before {EXPORT_DATE:%b} {EXPORT_DATE.day}, {EXPORT_DATE.year}. "
     f"Days are calendar days. Avg days to answer = submitted to answered, closed RFIs only. "
     f"{n_void} void RFIs excluded.", 15, color=GREY)
text(1872, 1044, f"Source: project RFI log ({len(rfi)} RFIs)", 15, color=GREY, ha="right")

fig.savefig(OUT / "rfi_dashboard.png", dpi=100, facecolor=BG)
plt.close(fig)

# ---------------------------------------------------------------------------
# Step 9: Build index.html (a self-contained web page version of the dashboard)
# ---------------------------------------------------------------------------
# "Self-contained" = one file with no links to other files: the IBM Plex fonts (saved in
# the fonts/ folder) are converted to text (base64) and embedded right inside the page.
import base64
from html import escape


def font_face(family, weight, filename):
    """CSS rule that loads one font from the base64 text embedded in the page."""
    data = base64.b64encode((ROOT / "fonts" / filename).read_bytes()).decode()
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;"
            f"src:url(data:font/woff;base64,{data}) format('woff')}}")


FONT_CSS = "\n".join([
    font_face("IBM Plex Sans", 400, "IBMPlexSans-400.woff"),
    font_face("IBM Plex Sans", 500, "IBMPlexSans-500.woff"),
    font_face("IBM Plex Sans", 600, "IBMPlexSans-600.woff"),
    font_face("IBM Plex Sans", 700, "IBMPlexSans-700.woff"),
    font_face("IBM Plex Mono", 500, "IBMPlexMono-500.woff"),
    font_face("IBM Plex Mono", 600, "IBMPlexMono-600.woff"),
])

e = escape  # make sure any text from the CSV is safe to put in HTML
date_long = f"{EXPORT_DATE:%a, %b} {EXPORT_DATE.day}, {EXPORT_DATE.year}"
date_short = f"{EXPORT_DATE:%b} {EXPORT_DATE.day}, {EXPORT_DATE.year}"
card = "background:#FFFFFF;border:1px solid #DDE2E8;border-radius:10px;padding:20px 24px;display:flex;flex-direction:column;gap:6px"
k_label = "font-size:19px;font-weight:600;color:#4B5563;text-transform:uppercase;letter-spacing:0.05em"
k_big = "font-size:72px;font-weight:700;line-height:1"
k_unit = "font-size:26px;font-weight:600;color:#374151"
k_sub = "font-size:19px;color:#374151"

# Chart 1 rows (bar width = share of a 12-day full bar, same as the PNG)
disc_rows = "\n".join(
    f'''<div class="drow"><div style="font-weight:500">{e(name)}</div>
<div class="track"><div style="height:22px;border-radius:4px;width:{r["avg"] / scale_max * 100:.1f}%;background:{ACCENT if r["avg"] > overall_avg else MUTED_BAR}"></div>
<div style="position:absolute;top:-5px;bottom:-5px;left:{overall_avg / scale_max * 100:.1f}%;border-left:2px dashed #111827"></div></div>
<div style="font-weight:700;text-align:right">{r["avg"]:.1f}</div>
<div style="color:#4B5563;text-align:right;font-size:18px">{r["late"]:.0%}</div></div>'''
    for name, r in disc.iterrows()
)

# Chart 2 rows: past due (orange) then not yet due (light blue), scaled to the biggest holder
def seg(n, bg, fg, extra=""):
    pct = n / max_total * 100
    return (f'<div style="width:{pct:.2f}%;min-width:34px;background:{bg};color:{fg};font-weight:700;font-size:18px;'
            f'display:flex;align-items:center;padding-left:10px;box-sizing:border-box">{n}</div>')


holder_rows = "\n".join(
    f'''<div style="font-weight:600">{e(name)}</div>
<div style="display:flex;height:34px;border-radius:4px;overflow:hidden">{seg(int(r.past), ALERT, "#FFFFFF") if r.past else ""}{seg(int(r.total - r.past), NOT_DUE, INK) if r.total - r.past else ""}</div>
<div style="font-weight:700;text-align:right">{int(r.total)} open</div>'''
    for name, r in holders.iterrows()
)
nobody_text = ""
if nobody:
    nobody_text = " Nothing open with " + (", ".join(nobody[:-1]) + " or " if len(nobody) > 1 else "") + nobody[-1] + "."

# Table rows
td = "padding:8px 10px;border-bottom:1px solid #E5E7EB"
table_rows = "\n".join(
    f'''<tr><td style="padding:8px 10px 8px 0;border-bottom:1px solid #E5E7EB;font-family:'IBM Plex Mono',monospace;font-weight:600;font-size:18px;white-space:nowrap">{e(r["rfi_id"])}</td>
<td style="{td}"><div style="font-weight:600;line-height:1.2">{e(r["subject"])}</div><div style="font-size:15px;line-height:1.35;color:#4B5563;margin-top:2px">{e(r["discipline"])} · {e(r["submitted_by"])}</div></td>
<td style="{td};white-space:nowrap">{r["date_required"]:%b} {r["date_required"].day}</td>
<td style="{td};text-align:right">{r["days_open"]}</td>
<td style="{td};text-align:right;font-weight:700;color:{ALERT}">{max(r["days_late"], 0)}</td>
<td style="padding:8px 0 8px 10px;border-bottom:1px solid #E5E7EB">{e(r["cost_impact"])}</td></tr>'''
    for _, r in oldest.iterrows()
)
th = "padding:8px 10px;border-bottom:2px solid #111827;font-weight:600"

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1920">
<title>Weekly RFI Dashboard</title>
<style>
{FONT_CSS}
body{{margin:0;background:{BG}}}
.drow{{display:grid;grid-template-columns:170px minmax(0,1fr) 64px 64px;align-items:center;gap:12px;font-size:20px}}
.track{{height:22px;background:{TRACK};border-radius:4px;position:relative}}
h1,h2{{margin:0}}
</style>
</head>
<body>
<div id="dash" style="width:1920px;height:1080px;box-sizing:border-box;padding:44px 48px 36px;background:{BG};font-family:'IBM Plex Sans',system-ui,sans-serif;color:#111827;font-variant-numeric:tabular-nums;display:flex;flex-direction:column;gap:24px">

<header style="display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid #111827;padding-bottom:16px">
<div style="display:flex;flex-direction:column;gap:4px">
<div style="font-size:20px;font-weight:600;letter-spacing:0.08em;text-transform:uppercase;color:{ACCENT}">4-Story Medical Office Building</div>
<h1 style="font-size:44px;font-weight:700;line-height:1.1">RFI Status — Weekly OAC Meeting</h1>
</div>
<div style="text-align:right;display:flex;flex-direction:column;gap:4px">
<div style="font-size:18px;color:#4B5563;text-transform:uppercase;letter-spacing:0.06em;font-weight:600">Data as of</div>
<div style="font-size:30px;font-weight:700">{date_long}</div>
</div>
</header>

<section style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:20px">
<div style="{card}"><div style="{k_label}">Open RFIs</div><div style="{k_big}">{n_open}</div><div style="{k_sub}">{e(prio_text)}</div></div>
<div style="background:{ALERT_BG};border:2px solid {ALERT};border-radius:10px;padding:19px 23px;display:flex;flex-direction:column;gap:6px">
<div style="{k_label};color:{ALERT_DARK}">Past due</div>
<div style="display:flex;align-items:baseline;gap:12px"><span style="{k_big};color:{ALERT}">{n_past}</span><span style="font-size:26px;font-weight:600;color:{ALERT_DARK}">{n_past / n_open:.0%} of open</span></div>
<div style="font-size:19px;color:#7C2D12;font-weight:500">{n_100} are 100+ days late</div></div>
<div style="{card}"><div style="{k_label}">This week · {week_label}</div>
<div style="display:flex;align-items:baseline;gap:20px"><span style="{k_big}">{new_week}</span><span style="{k_unit}">new</span><span style="{k_big};color:#6B7280">{answered_week}</span><span style="{k_unit}">answered</span></div>
<div style="{k_sub}">{e(delta_text)}</div></div>
<div style="{card}"><div style="{k_label}">Avg days to answer</div>
<div style="display:flex;align-items:baseline;gap:10px"><span style="{k_big}">{overall_avg:.1f}</span><span style="{k_unit}">days</span></div>
<div style="{k_sub}">All {len(closed)} closed RFIs, to date</div></div>
<div style="{card}"><div style="{k_label}">Open w/ cost impact</div>
<div style="display:flex;align-items:baseline;gap:10px"><span style="{k_big}">{n_cost_yes + n_cost_tbd}</span><span style="{k_unit}">of {n_open}</span></div>
<div style="{k_sub}">{n_cost_yes} confirmed · {n_cost_tbd} TBD</div></div>
</section>

<main style="flex:1;min-height:0;display:grid;grid-template-columns:760px minmax(0,1fr);gap:24px">
<div style="display:flex;flex-direction:column;gap:24px;min-height:0">

<div style="background:#FFFFFF;border:1px solid #DDE2E8;border-radius:10px;padding:18px 24px;display:flex;flex-direction:column;gap:10px">
<div style="display:flex;justify-content:space-between;align-items:baseline"><h2 style="font-size:26px;font-weight:700">Avg days to answer by discipline</h2><div style="font-size:17px;color:#4B5563">closed RFIs · % answered late</div></div>
<div style="display:flex;flex-direction:column;gap:6px;position:relative">
{disc_rows}
</div>
<div style="display:flex;gap:22px;font-size:16px;color:#4B5563;padding-left:182px">
<span style="display:flex;align-items:center;gap:8px"><span style="width:0;height:16px;border-left:2px dashed #111827"></span>Project avg {overall_avg:.1f} days</span>
<span style="display:flex;align-items:center;gap:8px"><span style="width:14px;height:14px;border-radius:3px;background:{ACCENT}"></span>Above avg</span>
<span style="display:flex;align-items:center;gap:8px"><span style="width:14px;height:14px;border-radius:3px;background:{MUTED_BAR}"></span>At or below</span>
</div>
</div>

<div style="flex:1;background:#FFFFFF;border:1px solid #DDE2E8;border-radius:10px;padding:18px 24px;display:flex;flex-direction:column;gap:10px">
<div style="display:flex;justify-content:space-between;align-items:baseline"><h2 style="font-size:26px;font-weight:700">Who is holding the open RFIs</h2>
<div style="display:flex;gap:16px;font-size:16px;color:#4B5563">
<span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:14px;border-radius:3px;background:{ALERT}"></span>Past due</span>
<span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:14px;border-radius:3px;background:{NOT_DUE}"></span>Not yet due</span></div></div>
<div style="display:grid;grid-template-columns:170px minmax(0,1fr) 150px;align-items:center;gap:12px;font-size:20px">
{holder_rows}
</div>
<div style="margin-top:auto;background:{BG};border-radius:8px;padding:12px 16px;font-size:18px;color:#374151;line-height:1.45"><strong style="color:#111827">MEP open by trade:</strong> {e(mep_note)}.{e(nobody_text)}</div>
</div>
</div>

<div style="background:#FFFFFF;border:1px solid #DDE2E8;border-radius:10px;padding:18px 24px;display:flex;flex-direction:column;gap:8px;min-height:0">
<div style="display:flex;justify-content:space-between;align-items:baseline"><h2 style="font-size:26px;font-weight:700">Oldest open RFIs</h2><div style="font-size:17px;color:#4B5563">{e(oldest_note)}</div></div>
<table style="width:100%;border-collapse:collapse;font-size:19px">
<thead><tr style="text-align:left;color:#4B5563;font-size:16px;text-transform:uppercase;letter-spacing:0.04em">
<th style="padding:8px 10px 8px 0;border-bottom:2px solid #111827;font-weight:600">RFI</th>
<th style="{th}">Subject / submitted by</th><th style="{th}">Due</th>
<th style="{th};text-align:right">Days open</th><th style="{th};text-align:right">Days late</th>
<th style="padding:8px 0 8px 10px;border-bottom:2px solid #111827;font-weight:600">Cost</th></tr></thead>
<tbody>
{table_rows}
</tbody></table>
</div>
</main>

<footer style="font-size:15px;color:#4B5563;display:flex;justify-content:space-between">
<span>Past due = response-required date before {date_short}. Days are calendar days. Avg days to answer = submitted to answered, closed RFIs only. {n_void} void RFIs excluded.</span>
<span>Source: project RFI log ({len(rfi)} RFIs)</span>
</footer>
</div>
<script>
// The dashboard is designed at 1920 px wide; shrink it to fit smaller screens.
(function () {{
  var d = document.getElementById("dash");
  function fit() {{ d.style.zoom = Math.min(1, document.documentElement.clientWidth / 1920); }}
  window.addEventListener("resize", fit); fit();
}})();
</script>
</body>
</html>
'''
(ROOT / "index.html").write_text(page, encoding="utf-8")

# ---------------------------------------------------------------------------
# Step 10: Print the key numbers so you can check them
# ---------------------------------------------------------------------------
print(f"Open: {n_open} ({prio_text}) | past due: {n_past} ({n_past / n_open:.0%}) | 100+ days late: {n_100}")
print(f"This week: {new_week} new, {answered_week} answered | open last week: {open_last_week} | {delta_text}")
print(f"Avg days to answer: {overall_avg:.2f} over {len(closed)} closed RFIs")
print(f"Open with cost impact: {n_cost_yes} Yes + {n_cost_tbd} TBD")
print("\nBy discipline:\n", disc.round(3).to_string())
print("\nHolders:\n", holders.to_string())
print("\nOldest open:\n", oldest[["rfi_id", "date_required", "days_open", "days_late", "cost_impact"]].to_string(index=False))
print("\nWrote outputs/rfi_dashboard.png and index.html")
