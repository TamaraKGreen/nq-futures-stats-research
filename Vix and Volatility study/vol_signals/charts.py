"""Slides summarising the volatility-signal study for futures traders (light, monochrome, 4:5 portrait).

    python3 "Vix and Volatility study/vol_signals/charts.py"      # after study.py, intraday.py, ib.py and vx_curve.py

Writes Vix and Volatility study/vol_signals/charts/NN_name.png (1600 x 2000) and Vix and Volatility study/vol_signals/charts/NOTES.md (the same
notes, for thread text). Each chart slide carries four notes: method, rationale, findings, application.
Style: off-white page, white card with a hairline border, monospace type, uppercase headings, greyscale marks
coloured data marks (validated light palette: blue / orange / aqua / violet, red only for "worse"), monochrome
text and chrome; every series is directly labelled.
"""
import sys
import textwrap
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDY))
from vol_signals.signals import events, load_features  # noqa: E402
from vol_signals.study import forward_table  # noqa: E402

RES = STUDY / "vol_signals" / "results"
OUT = STUDY / "vol_signals" / "charts"

PAGE, CARD, PANEL = "#f4f4f4", "#ffffff", "#f8f8f8"
BORDER, PANEL_BORDER = "#d6d6d6", "#e2e2e2"
INK, INK2, INK3, GRID = "#1f1f1f", "#5f5f5f", "#8c8c8c", "#e6e6e6"
DARK, MID, LIGHT, PALE = "#2b2b2b", "#7a7a7a", "#bdbdbd", "#e9e9e9"
FONT = "Liberation Mono"
# data colours (dataviz light palette, validated on white); text and chrome stay monochrome
BLUE, AQUA, ORANGE, VIOLET, RED = "#257de0", "#00b894", "#f47230", "#6a4ce2", "#ec4647"
NEUTRAL = "#c4c4c4"
TOTAL = 12
FIG = (8, 10)
L, R = 0.085, 0.915                 # card content edges
CT, CB = 0.835, 0.585               # chart area
NOTES_TOP, NOTES_BOT = 0.525, 0.085
FOOTER = ("NQ & ES futures 2010-2026 · Cboe VIX indexes & VIX futures · Nations SkewDex/TailDex/VolDex · S&P 500 breadth\n"
          "Readings taken at the close; patterns from 2010-2022 evaluated on 2023-2026. Statistics, not advice.")

plt.rcParams.update({
    "font.family": FONT, "font.size": 9, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": BORDER, "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": CARD,
    "figure.facecolor": PAGE, "savefig.facecolor": PAGE, "axes.grid": False, "axes.spines.top": False,
    "axes.spines.right": False, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.frameon": False,
    "legend.labelcolor": INK2, "legend.fontsize": 8,
})

NAMES = {
    "skew_capitulation": "SkewDex/VIX < 2 (capitulation)",
    "term_normalises": "VIX/VIX3M back below 1",
    "tail_uncrowds": "TailDex/SkewDex back below .29",
    "tail_crowded": "TailDex/SkewDex >= .29",
    "back_inverted": "VIX3M/VIX6M >= 1",
    "term_inverted": "VIX/VIX3M >= 1 (inverted)",
    "skew_recovers": "SkewDex/VIX back above 2",
    "breadth_washout": "S5FD <= 10 (washout)",
    "breadth_thrust": "S5FD breadth thrust",
    "near_stress": "VIX9D/VIX > 1",
    "day_stress": "VIX1D/VIX > 1",
    "skew_stress": "SkewDex/VIX < 3",
    "iv_high": "VolDex IV pctile >= 90",
    "vix_spike": "VIX 30d z-score >= 2",
    "tech_stress": "VXN/VIX >= 1.37 (tech stress)",
}

# ---------------------------------------------------------------------------------------------------------------
# Notes (also written to NOTES.md)
# ---------------------------------------------------------------------------------------------------------------
LABELS = ("Method", "Rationale", "Findings", "Application")
NOTES = {
    "03_signal_scorecard": (
        "Fifteen fear-gauge readings were evaluated. For each, the average NQ return over the following 5 and 20 "
        "trading days was compared with the average return of all days. Dots show the difference; bars show the 90% "
        "confidence range.",
        "VIX spikes and curve inversions are widely treated as buy or sell signals. Their value can only be judged "
        "against an ordinary day's return.",
        "Most readings were indistinguishable from an ordinary day. Four stood out: SkewDex/VIX below 2 (+2.8% over 5 "
        "days); VIX/VIX3M and TailDex/SkewDex falling back below their thresholds (+1.6% to +2.1% over 20 days); and "
        "VXN/VIX at or above 1.37 (-2.2% over 20 days).",
        "These readings are context for swing horizons of days to weeks, not intraday entry signals; none predicted "
        "the next day's direction. They are best used to weight directional bias, e.g. caution on NQ longs during "
        "tech stress.",
    ),
    "04_paths_after_signals": (
        "The average day-by-day NQ path following the four distinctive signals is compared with the average path from "
        "all days (light grey).",
        "A 20-day average conceals the route taken; a signal that first declines 5% is difficult to hold in practice.",
        "Following capitulation, NQ rose sharply in the first week and averaged +6.1% after 20 days, versus +1.4% for "
        "all days. The sample is small (14 cases), the median interim drawdown was about 2.5%, and the February 2020 "
        "case fell 20% first. The curve signals advanced steadily; tech stress drifted lower.",
        "The effects accrue over weeks and do not hold in every case. Position size should reflect the interim "
        "drawdown rather than the average outcome.",
    ),
    "05_stress_count": (
        "Six warning lights were recorded daily: VIX/VIX3M >= 1, VIX9D/VIX > 1, SkewDex/VIX < 3, TailDex/SkewDex "
        ">= 0.29, VXN/VIX >= 1.37 and VolDex IV percentile >= 90. Days are grouped by the number active at the close.",
        "A single count summarises the prevailing regime and the likely scale of the next day's movement.",
        "The next-day range increases from 1.3% with no lights active to 4.6% with five or six. Average 20-day returns "
        "were also higher in high-stress regimes, accompanied by substantially larger swings in both directions.",
        "The count is primarily a risk input. With three or more lights active, equal dollar risk implies fewer "
        "contracts and wider stops, and daily loss limits are reached sooner.",
    ),
    "06_bigger_moves_in_stress": (
        "The next-day NQ range is expressed as a multiple of the range implied by VIX (VIX / 16 = expected daily move "
        "in %), with each warning light active versus inactive.",
        "Expected-move tools generally assume that VIX already reflects prevailing stress. Where it does not, stops "
        "and targets derived from it are too narrow on the most volatile days.",
        "With the curve inverted, implied volatility elevated, breadth washed out or tech under stress, NQ moved "
        "20-26% more than VIX implied. Crowded crash hedging and breadth thrusts showed little effect.",
        "In these conditions, stops and targets warrant widening by roughly 20-25%, or position size reducing to hold "
        "dollar risk constant. Moves that appear extended by normal standards may be typical of the regime.",
    ),
    "07_expected_move_zones": (
        "Expected-move zones were constructed as in many TradingView scripts: prior close +/- k x (volatility index / "
        "sqrt 365). The share of sessions reaching each zone, per side, was measured for different volatility indexes.",
        "A level is informative only when its hit rate is known. Applying an S&P-based index to the Nasdaq alters "
        "those rates.",
        "The 1x zone built from VolDex (an S&P measure) was reached in 43% of NQ sessions per side, against 30% for "
        "ES. Built from VXN (the Nasdaq-100 VIX), NQ recorded 27%, in line with ES. Classic zones are also reached far "
        "more often in stressed regimes; the updated indicator therefore scales them by VIX/VIX3M.",
        "For NQ, expected-move levels are better derived from VXN. As a guide, a 1x zone is reached in roughly one "
        "session in three to four per side, and a 1.5x zone in one in eight to ten.",
    ),
    "08_high_low_timing": (
        "For each regular session (09:30-16:00 ET), the 30-minute window containing the high and the low was recorded, "
        "separately for calm days (0-1 warning lights) and stressed days (2+).",
        "The typical timing of extremes informs when a move is better faded and when a position is better held.",
        "The opening half hour is the most frequent window for either extreme, followed by the final half hour. On "
        "stressed days the close gains importance: lows in the final 30 minutes rise from 12% to 18% of sessions, "
        "highs from 20% to 24%.",
        "In stressed regimes the day's range should not be assumed complete by midday, as late breaks are more "
        "frequent. In calm regimes the open frequently marks one extreme.",
    ),
    "09_ib_size_and_stress": (
        "The initial balance (IB) is the first hour's range, 09:30-10:30 ET. Its size was measured against the day's "
        "expected move (small < 0.45 sigma, large > 0.62 sigma), and two outcomes recorded: both IB extremes taken, and "
        "the first break extending a further 1x IB.",
        "IB traders choose between fading the extremes and trading the breakout. Whether an IB is small depends on "
        "volatility rather than a fixed point value.",
        "Small IBs on stressed days saw both sides taken in 47% of sessions and the first break extend 1x in 49%. "
        "Large IBs on calm days: 9% and 13%.",
        "A small IB in a high-volatility regime points to expansion, favouring room for breakouts. A large IB on a "
        "calm day frequently marks the day's range, favouring fades of the extremes and earlier profit-taking.",
    ),
    "10_ib_extension_ladder": (
        "Following the first break of the IB, the furthest extension beyond it was measured in multiples of the IB "
        "range. Bars show 2010-2022; dots show 2023-2026, a period not used in constructing the analysis.",
        "Expressing targets as probabilities replaces guesswork, and the later period tests whether those "
        "probabilities persisted.",
        "On calm days the first break reached 0.5x the IB in about 52% of sessions, 1x in 23%, 1.5x in 10% and 2x in "
        "4%. Stressed days extended further: 60%, 29%, 15% and 7%. Recent years are consistent. Only 52% of first "
        "breaks remained beyond the IB at the close.",
        "Partial profits near 0.5x are supported by the data. A full 1x extension is roughly a one-in-four outcome on "
        "calm days, favouring trailing stops over fixed targets. A breakout should not be assumed to hold into the close.",
    ),
    "11_gap_fill": (
        "The gap is defined as the 09:30 open relative to the prior 16:00 close, and is filled if price trades back to "
        "that close during the session. Gap size was measured in expected moves (sigma), for calm and stressed days.",
        "Gap fills are a common setup, yet their probability depends largely on gap size relative to normal daily "
        "movement.",
        "Gaps under 0.1 sigma filled in 91-98% of sessions; gaps of 0.25-0.5 sigma in about half; gaps over 1 sigma in "
        "only 15-25%. On stressed days, gap-downs filled more often at every size.",
        "Gaps are best assessed in expected moves: gap % / (VXN / 16). For small gaps a fill is the base case; for "
        "large gaps a fill should not be assumed, as trend days are more likely.",
    ),
    "12_vix_futures_curve": (
        "Daily settlement prices of every VIX futures contract since 2004 were used to reconstruct a VXX-style "
        "long-VIX-futures index. The roll effect was separated from changes in VIX itself, and curve reversals were "
        "tested against NQ.",
        "The futures curve explains why long-VIX products lose value most of the time, and its reversals indicate when "
        "stress is building or fading.",
        "The curve was in contango (futures above spot) on 70% of days. In steep contango the roll alone cost a "
        "long-VIX position about 12% per month; in backwardation it contributed about 13% per month with VIX "
        "unchanged, although VIX typically declined from such levels. Of the reversal signals, only VIX/VIX3M carried "
        "a measurable edge for NQ.",
        "Backwardation identifies a stress regime with wider expected ranges. For timing, VIX/VIX3M returning below 1 "
        "is more informative than the initial inversion.",
    ),
}

INTRO = {
    "question": ("Research question", "Whether widely followed 'fear gauge' readings - VIX relative to VIX3M, SkewDex, "
                 "TailDex, market breadth - carry information about the subsequent direction or magnitude of NQ and ES "
                 "futures."),
    "data": ("Data", "NQ futures 2010-2026 and ES 2011-2026 at one-minute resolution; Cboe VIX family indexes (2009 on); "
             "Nations SkewDex, TailDex and VolDex (2013 on); S&P 500 breadth (2017 on); every VIX futures contract "
             "since 2004."),
    "how": ("Methodology", [
        "Each reading was taken at the daily close, with positions assumed at the futures close the same day; no "
        "information from later periods enters any result.",
        "All results are measured against an unconditional baseline. NQ rose in roughly two of every three months, so "
        "a 65% positive rate is meaningful only relative to that baseline.",
        "Rules were specified before testing. Patterns identified in 2010-2022 were evaluated on 2023-2026, a period "
        "not used in their construction.",
        "Futures contract rolls were adjusted out, so multi-day returns reflect actual price changes.",
    ]),
    "found": ("Key findings", [
        "Volatility readings indicate the likely magnitude of movement far more reliably than its direction.",
        "None predicts the following day's direction.",
        "A small number carry an edge over one to four weeks (slides 3-4).",
        "Stress alters the intraday profile: wider ranges, later extremes and more two-sided IB sessions (slides 5-11).",
    ]),
}

TERMS = [
    ("VIX", "The options market's estimate of S&P 500 volatility over the next 30 days, annualised. Divided by 16 it "
            "approximates the daily move: VIX 16 = about 1% a day."),
    ("VIX9D / VIX3M", "The same estimate over the next 9 days and the next 3 months."),
    ("VIX/VIX3M", "Near-term relative to longer-term implied volatility. Normally below 1; at or above 1 the curve is "
                  "'inverted', indicating greater concern about the present than the future."),
    ("VXN", "The VIX equivalent for the Nasdaq-100, the index underlying NQ."),
    ("VolDex (VOLI)", "Implied volatility of at-the-money SPY options: a measure of volatility excluding the premium "
                      "for crash protection."),
    ("SkewDex (SDEX)", "The price of standard downside protection (puts about one standard move below the market). "
                       "SkewDex/VIX below 2 indicates protection is cheap relative to fear, typical of panic extremes."),
    ("TailDex (TDEX)", "The price of crash protection (puts three standard moves below). A high TailDex/SkewDex "
                       "indicates crowded crash hedging."),
    ("S5FD", "Share of S&P 500 stocks above their 5-day average. <= 10 = washout; a rise from <= 25 to >= 90 within 10 "
             "days = thrust."),
    ("Warning lights", "Six of the readings above, each active or inactive. 0-1 active = calm; 2 or more = stressed."),
    ("Expected move (sigma)", "The daily move implied by a volatility index: index / 16, in %. Measuring ranges and "
                              "gaps in sigma makes different years comparable."),
    ("Initial balance (IB)", "The range of the first hour of the regular session, 09:30-10:30 ET."),
    ("VX1, VX2; contango", "The front and second VIX futures. Contango: futures above spot VIX (the normal state). "
                           "Backwardation: spot above futures (stress)."),
]

TITLES = {
    1: "Volatility indicators and index futures", 2: "Definitions",
    3: "NQ forward returns by fear-gauge signal", 4: "NQ path after the four distinctive signals",
    5: "Range and return by warning-light count", 6: "Realised versus VIX-implied range under stress",
    7: "Expected-move zone hit rates by index", 8: "Timing of the session high and low",
    9: "IB outcomes by IB size and regime", 10: "Extension of the first IB break",
    11: "Gap-fill rates by gap size", 12: "VIX futures: roll effect and curve reversals",
}


# ---------------------------------------------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------------------------------------------
def chars_for(width_frac, size):
    """Monospace characters that fit a width (figure fraction) at a font size (glyph width ~0.6 em)."""
    return int(width_frac * FIG[0] * 72 / (size * 0.6))


def frame(n, subtitle):
    fig = plt.figure(figsize=FIG, dpi=200)
    fig.patches.append(Rectangle((0.04, 0.025), 0.92, 0.95, transform=fig.transFigure, facecolor=CARD,
                                 edgecolor=BORDER, linewidth=0.8, zorder=-10))
    fig.text(L, 0.925, TITLES[n].upper(), fontsize=13.5, color=INK, va="bottom")
    fig.add_artist(plt.Line2D([L, R], [0.915, 0.915], transform=fig.transFigure, color=INK, lw=1.2))
    if subtitle:
        para(fig, L, 0.897, textwrap.wrap(subtitle, chars_for(R - L, 8)), 8, INK3)
    fig.text(L, 0.04, FOOTER, fontsize=6.4, color=INK3, va="bottom", linespacing=1.5)
    fig.text(R, 0.04, f"{n}/{TOTAL}", fontsize=8, color=INK2, ha="right", va="bottom")
    return fig


def para(fig, x, y, lines, size, color=INK, pitch=1.55):
    """Draw lines one by one at a fixed pitch (monospace line spacing is otherwise unreliable); return the y below."""
    step = size * pitch / 72 / FIG[1]
    for i, ln in enumerate(lines):
        fig.text(x, y - i * step, ln, fontsize=size, color=color, va="top")
    return y - len(lines) * step


def section(fig, x, y, text, size=9):
    fig.text(x, y, text.upper(), fontsize=size, color=INK, va="top")


def notes_panel(fig, notes, top=NOTES_TOP, bot=NOTES_BOT):
    fig.patches.append(Rectangle((L, bot), R - L, top - bot, transform=fig.transFigure, facecolor=PANEL,
                                 edgecolor=PANEL_BORDER, linewidth=0.8, zorder=-10))
    for size in (9.4, 9.0, 8.6, 8.2, 7.8):
        width = chars_for(R - L - 0.05, size)
        step = size * 1.55 / 72 / FIG[1]
        blocks = [(lab, textwrap.wrap(txt, width)) for lab, txt in zip(LABELS, notes)]
        need = sum(step * 1.6 + step * len(lines) + 0.016 for _, lines in blocks)
        if need <= (top - bot) - 0.04:
            break
    gap = ((top - bot) - 0.04 - need) / 4 + 0.016   # spread spare room evenly between sections
    y = top - 0.025
    for lab, lines in blocks:
        fig.text(L + 0.024, y, lab.upper(), fontsize=size * 0.88, color=INK3, va="top")
        y -= step * 1.6
        y = para(fig, L + 0.024, y, lines, size)
        y -= gap


def style_axis(ax, grid_axis="y"):
    if grid_axis in ("x", "y", "both"):
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)


def panel_title(ax, text):
    ax.set_title(text.upper(), loc="left", fontsize=8.5, color=INK, pad=8)


def pct(v, d=0, sign=False):
    return f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%"


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


# ---------------------------------------------------------------------------------------------------------------
# 1-2: text slides
# ---------------------------------------------------------------------------------------------------------------
def intro():
    fig = frame(1, "Scope, methodology and summary of findings.")
    y = 0.865
    w = chars_for(R - L, 9.5)
    for key in ("question", "data"):
        lab, txt = INTRO[key]
        section(fig, L, y, lab, 9)
        y = para(fig, L, y - 0.026, textwrap.wrap(txt, w), 9.5) - 0.028
    lab, items = INTRO["how"]
    section(fig, L, y, lab, 9)
    y -= 0.026
    w2 = chars_for(R - L - 0.03, 9.5)
    for it in items:
        fig.text(L + 0.005, y, ">", fontsize=9.5, color=INK3, va="top")
        y = para(fig, L + 0.03, y, textwrap.wrap(it, w2), 9.5) - 0.012
    y -= 0.012
    lab, items = INTRO["found"]
    top = y
    fig.patches.append(Rectangle((L, 0.09), R - L, top - 0.09, transform=fig.transFigure, facecolor=CARD,
                                 edgecolor=INK, linewidth=1.0, zorder=-10))
    section(fig, L + 0.022, y - 0.022, lab, 9.5)
    y -= 0.06
    w3 = chars_for(R - L - 0.09, 10.5)
    for i, it in enumerate(items, 1):
        fig.text(L + 0.022, y, f"{i}.", fontsize=10.5, color=INK3, va="top")
        y = para(fig, L + 0.06, y, textwrap.wrap(it, w3), 10.5) - 0.02
    save(fig, "01_overview.png")


def terms():
    fig = frame(2, "Terms used throughout the following slides.")
    y = 0.87
    w = chars_for(R - 0.36, 8.5)
    for term, txt in TERMS:
        fig.text(L, y, term.upper(), fontsize=8.2, color=INK, va="top")
        y = para(fig, 0.36, y, textwrap.wrap(txt, w), 8.5, pitch=1.5) - 0.015
        fig.add_artist(plt.Line2D([L, R], [y + 0.008, y + 0.008], transform=fig.transFigure, color=GRID, lw=0.8))
    save(fig, "02_terms.png")


# ---------------------------------------------------------------------------------------------------------------
# 3-12: chart slides
# ---------------------------------------------------------------------------------------------------------------
def scorecard(ev):
    x = ev[(ev.symbol == "nq") & (ev.period == "all") & ev.signal.isin(NAMES)]
    fig = frame(3, "Average NQ return after each signal minus the average of all days (dot), with 90% range (bar). "
                   "Blue / red: better / worse than an ordinary day; open grey: indistinguishable. n = signal episodes.")
    order = x[x.horizon == 20].set_index("signal").excess.sort_values().index
    for i, (h, lab) in enumerate(((5, "Next 5 days"), (20, "Next 20 days"))):
        ax = fig.add_axes([0.42 + i * 0.255, CB, 0.215, CT - CB - 0.02])
        d = x[x.horizon == h].set_index("signal").reindex(order)
        y = np.arange(len(d))
        sig = (d.excess_ci5 > 0) | (d.excess_ci95 < 0)
        col = np.where(d.excess_ci5 > 0, BLUE, np.where(d.excess_ci95 < 0, RED, NEUTRAL))
        ax.hlines(y, d.excess_ci5 * 100, d.excess_ci95 * 100, color=col, linewidth=1.4)
        ax.scatter(d.excess[sig] * 100, y[sig], s=26, color=col[sig.to_numpy()], zorder=3)
        ax.scatter(d.excess[~sig] * 100, y[~sig], s=26, facecolor=CARD, edgecolor=MID, linewidth=1, zorder=3)
        ax.axvline(0, color=INK2, linewidth=0.8)
        for yy, v, hi, lo, s in zip(y, d.excess * 100, d.excess_ci95 * 100, d.excess_ci5 * 100, sig):
            if s:
                ax.text(hi + 0.25 if v > 0 else lo - 0.25, yy, pct(v, 1, True), ha="left" if v > 0 else "right",
                        va="center", fontsize=7.2, color=INK)
        ax.set_yticks(y)
        n5 = x[x.horizon == 5].set_index("signal").n
        ax.set_yticklabels([f"{NAMES[s]} n={int(n5[s])}" for s in d.index] if i == 0 else [], fontsize=7.2)
        panel_title(ax, lab)
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
        ax.tick_params(axis="x", labelsize=7)
        style_axis(ax, "x")
        ax.set_ylim(-0.7, len(d) - 0.3)
        lo_, hi_ = ax.get_xlim()
        ax.set_xlim(lo_ - (hi_ - lo_) * 0.2, hi_ + (hi_ - lo_) * 0.3)
    notes_panel(fig, NOTES["03_signal_scorecard"])
    save(fig, "03_signal_scorecard.png")


def paths(f, fut):
    nq = fut[fut.symbol == "nq"].set_index("date").close
    nq = nq[nq.index.isin(f.index)]
    cum = pd.concat({k: nq.shift(-k) / nq - 1 for k in range(21)}, axis=1) * 100
    fig = frame(4, "Average NQ return from the close on the signal day, by trading days elapsed.")
    ax = fig.add_axes([L + 0.03, CB, 0.47, CT - CB])
    base = cum.loc[cum.index >= "2013-06-21"].mean()
    ax.plot(base.index, base.values, color=NEUTRAL, linewidth=2.2)
    series = [("skew_capitulation", BLUE, "-", 2.0, "SkewDex/VIX < 2"),
              ("tail_uncrowds", ORANGE, "-", 1.8, "TailDex/SkewDex < .29 again"),
              ("term_normalises", AQUA, "-", 1.8, "VIX/VIX3M < 1 again"),
              ("tech_stress", VIOLET, (0, (4, 2)), 1.8, "VXN/VIX >= 1.37")]
    nb = int(cum.loc[cum.index >= "2013-06-21", 20].notna().sum())
    ends = [[base.iloc[-1], f"All days {pct(base.iloc[-1], 1, True)} (n={nb:,})", INK3]]
    for name, c, ls, lw, lab in series:
        sub = cum.loc[cum.index.isin(events(f, name))].dropna()
        m = sub.mean()
        ax.plot(m.index, m.values, color=c, linewidth=lw, linestyle=ls)
        ends.append([m.iloc[-1], f"{lab} {pct(m.iloc[-1], 1, True)} (n={len(sub)})", INK])
        ax.scatter([20], [m.iloc[-1]], s=22, color=c, zorder=3)
    ends.sort(key=lambda r: r[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 0.55)
    for yv, lab, c in ends:
        ax.text(20.5, yv, lab, color=c, va="center", fontsize=7.2)
    ax.axhline(0, color=INK2, linewidth=0.7)
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("trading days after the signal", fontsize=7.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    style_axis(ax)
    notes_panel(fig, NOTES["04_paths_after_signals"])
    save(fig, "04_paths_after_signals.png")


def stress_count(f, fw):
    g = fw[fw.symbol == "nq"].join(f["stress_count"], how="inner").dropna(subset=["stress_count", "ret20"])
    g["b"] = g.stress_count.clip(upper=5).astype(int)
    s = g.groupby("b").agg(n=("ret20", "size"), ret20=("ret20", "mean"), rng=("next_range", "mean"))
    fig = frame(5, "NQ grouped by the number of warning lights active at the close.")
    labels = [str(i) if i < 5 else "5-6" for i in s.index]
    for i, (col, title, fmt, c) in enumerate((("rng", "Next-day range (high - low)", "{:.1f}%", ORANGE),
                                             ("ret20", "Average return, next 20 days", "{:+.1f}%", BLUE))):
        ax = fig.add_axes([L + 0.03 + i * 0.425, CB + 0.03, 0.36, CT - CB - 0.06])
        v = s[col] * 100
        ax.bar(range(len(v)), [v.max() * 1.0] * len(v), color=PALE, width=0.62)
        ax.bar(range(len(v)), v, color=c, width=0.62)
        for xx, vv in enumerate(v):
            ax.text(xx, v.max() * 1.03, fmt.format(vv), ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_xticks(range(len(v)))
        ax.set_xticklabels([f"{lb}\nn={n:,}" for lb, n in zip(labels, s.n)], fontsize=7)
        ax.set_xlabel("warning lights active", fontsize=7.5)
        panel_title(ax, title)
        ax.set_yticks([])
        ax.set_ylim(0, v.max() * 1.15)
        style_axis(ax, "none")
    notes_panel(fig, NOTES["05_stress_count"])
    save(fig, "05_stress_count.png")


def bigger_moves(rm):
    x = rm[(rm.symbol == "nq") & (rm.period == "all")]
    p = x.pivot_table(index="state", columns="value", values="range_over_sigma")
    p.columns = ["off", "on"]
    labels = {"term_inverted": "VIX/VIX3M >= 1", "breadth_washout": "S5FD <= 10", "iv_high": "VolDex IVP >= 90",
              "tech_stress": "VXN/VIX >= 1.37", "skew_capitulation": "SkewDex/VIX < 2", "near_stress": "VIX9D/VIX > 1",
              "skew_stress": "SkewDex/VIX < 3", "tail_crowded": "TailDex/SkewDex >= .29", "breadth_thrust": "S5FD thrust"}
    p = p.loc[[k for k in labels if k in p.index]]
    nn = x.pivot_table(index="state", columns="value", values="n")
    nn.columns = ["off", "on"]
    p["n_on"] = nn.on.reindex(p.index)
    p["lift"] = p.on / p.off
    p = p.sort_values("lift")
    fig = frame(6, "Next-day NQ range as a multiple of the VIX-implied move; light inactive (open grey) vs active (blue). n = days with the light active.")
    ax = fig.add_axes([0.32, CB, 0.53, CT - CB])
    y = np.arange(len(p))
    ax.hlines(y, p.off, p.on, color=PALE, linewidth=2.5)
    ax.scatter(p.off, y, s=40, facecolor=CARD, edgecolor=MID, linewidth=1.2, zorder=3, label="light inactive")
    ax.scatter(p.on, y, s=40, color=BLUE, zorder=3, label="light active")
    for yy, (a, b, lift) in enumerate(zip(p.off, p.on, p.lift)):
        ax.text(max(a, b) + 0.025, yy, f"{lift - 1:+.0%}", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{labels[s]} n={int(n)}" for s, n in zip(p.index, p.n_on)], fontsize=7.2)
    ax.set_xlabel("next-day range / VIX-implied daily move", fontsize=7.5)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}x")
    ax.set_xlim(1.3, 2.05)
    style_axis(ax, "x")
    ax.legend(loc="lower right", handletextpad=0.3)
    notes_panel(fig, NOTES["06_bigger_moves_in_stress"])
    save(fig, "06_bigger_moves_in_stress.png")


def ev_zones(z):
    fig = frame(7, "Share of sessions (18:00-16:00 ET) reaching each zone, per side. Zone = prior close +/- k x "
                   "index / sqrt 365.")
    ax = fig.add_axes([L + 0.04, CB, 0.53, CT - CB])
    ks = np.array([0.25, 0.5, 1.0, 1.5])
    ends = []
    for sym, src, c, ls, lab in (("nq", "VOLI", ORANGE, "-", "NQ with VolDex"), ("nq", "VXN", BLUE, "-", "NQ with VXN"),
                                 ("es", "VOLI", AQUA, "-", "ES with VolDex")):
        d = z[(z.symbol == sym) & (z.vol_source == src) & (z.period == "all") & (z.unit == "b=V/sqrt365")]
        side = ((d.hit_up + d.hit_dn) / 2 * 100).to_numpy()
        ax.plot(d.k, side, color=c, linewidth=1.8, linestyle=ls, marker="o", markersize=4.5,
                markerfacecolor=c, markeredgecolor=CARD, markeredgewidth=0.8)
        below = src == "VXN"
        ax.text(1.04, side[2] - 3.0 if below else side[2] + 1.2, f"{side[2]:.0f}%", color=INK, fontsize=7.5,
                ha="left", va="top" if below else "bottom")
        ends.append([side[-1], f"{lab} (n={int(d.n.iloc[0]):,})"])
    ends.sort(key=lambda r: r[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 5)
    for yv, lab in ends:
        ax.text(1.56, yv, lab, color=INK, fontsize=7.8, va="center")
    ax.set_xticks(ks)
    ax.set_xticklabels(["0.25x", "0.5x", "1x", "1.5x"])
    ax.set_xlim(0.18, 1.55)
    ax.set_xlabel("zone distance from the prior close", fontsize=7.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, 92)
    style_axis(ax)
    notes_panel(fig, NOTES["07_expected_move_zones"])
    save(fig, "07_expected_move_zones.png")


def extreme_times(t):
    fig = frame(8, "Share of regular sessions with the high / low in each 30-minute window. Calm = 0-1 lights "
                   "(grey), stressed = 2+ (blue).")
    buckets = t.bucket.unique()
    for i, ext in enumerate(("high", "low")):
        ax = fig.add_axes([L + 0.03 + i * 0.425, CB, 0.36, CT - CB - 0.04])
        w = 0.42
        vals = []
        for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", NEUTRAL, "calm"), ("stressed (2+ flags)", BLUE, "stressed"))):
            d = t[(t.extreme == ext) & (t.regime == reg)].set_index("bucket").reindex(buckets)
            ax.bar(np.arange(len(d)) + (j - 0.5) * (w + 0.02), d.pct, width=w, color=c,
                   label=f"{lab} (n={int(d.n.iloc[0]):,})")
            vals.append(d.pct.to_numpy())
        vals = np.vstack(vals)
        for idx in (0, len(buckets) - 1):
            first = idx == 0
            ax.text(idx - 0.4 if first else idx + 0.4, vals[:, idx].max() + 1.0, f"{vals[0, idx]:.0f}% > {vals[1, idx]:.0f}%",
                    ha="left" if first else "right", va="bottom", fontsize=7.2, color=INK)
        ax.set_xticks(np.arange(len(buckets)))
        ax.set_xticklabels([b if k % 3 == 0 else "" for k, b in enumerate(buckets)], fontsize=7)
        panel_title(ax, f"Session {ext}")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylim(0, 40)
        style_axis(ax)
        if i == 0:
            ax.legend(loc="upper center")
    notes_panel(fig, NOTES["08_high_low_timing"])
    save(fig, "08_high_low_timing.png")


def ib_grid(zs):
    fig = frame(9, "First hour (09:30-10:30 ET). IB size measured against the VXN-implied daily move.")
    sizes = ["small", "medium", "large"]
    zs = zs.assign(size=zs.ib_size.str.split(" ").str[0])
    cmap = LinearSegmentedColormap.from_list("blue", ["#eaf3fe", "#84b9f3", "#2370cd", "#0e3d7e"])
    for i, (col, title) in enumerate((("both_sides", "Both IB extremes taken"),
                                      ("ext_first_ge1", "First break extends >= 1x IB"))):
        ax = fig.add_axes([0.17 + i * 0.395, CB + 0.03, 0.33, CT - CB - 0.07])
        m = zs.pivot_table(index="regime", columns="size", values=col)[sizes].loc[["stressed (2+ flags)", "calm (0-1 flags)"]]
        n = zs.pivot_table(index="regime", columns="size", values="n")[sizes].loc[m.index]
        ax.imshow(m.values, cmap=cmap, vmin=0, vmax=55, aspect="auto")
        for r in range(2):
            for c in range(3):
                v = m.values[r, c]
                light_txt = v > 27
                ax.text(c, r - 0.08, f"{v:.0f}%", ha="center", va="center", fontsize=13,
                        color=CARD if light_txt else INK, fontweight="bold")
                ax.text(c, r + 0.27, f"n={int(n.values[r, c])}", ha="center", va="center", fontsize=6.5,
                        color="#eaf3fe" if light_txt else "#1f3550")
        ax.set_xticks(range(3))
        ax.set_xticklabels(["small", "medium", "large"], fontsize=7.5)
        ax.set_yticks(range(2))
        ax.set_yticklabels(["stressed", "calm"] if i == 0 else [], fontsize=7.5)
        panel_title(ax, title)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xticks(np.arange(-0.5, 3), minor=True)
        ax.set_yticks(np.arange(-0.5, 2), minor=True)
        ax.grid(which="minor", color=CARD, linewidth=3)
        ax.tick_params(which="minor", length=0)
    notes_panel(fig, NOTES["09_ib_size_and_stress"])
    save(fig, "09_ib_size_and_stress.png")


def ib_ladder(e):
    fig = frame(10, "Share of NQ sessions in which the first-broken side extends at least k x the IB range. "
                    "n = sessions with a first break.")
    ax = fig.add_axes([L + 0.03, CB, R - L - 0.04, CT - CB])
    ks = sorted(e.k.unique())
    w = 0.36
    noot = []
    for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", NEUTRAL, "calm"), ("stressed (2+ flags)", BLUE, "stressed"))):
        dev = e[(e.regime == reg) & (e.period == "dev")].set_index("k").reindex(ks).first_side
        oot = e[(e.regime == reg) & (e.period == "oot")].set_index("k").reindex(ks).first_side
        xs = np.arange(len(ks)) + (j - 0.5) * (w + 0.03)
        n_dev = int(e[(e.regime == reg) & (e.period == "dev")].n.iloc[0])
        n_oot = int(e[(e.regime == reg) & (e.period == "oot")].n.iloc[0])
        noot.append(n_oot)
        ax.bar(xs, dev, width=w, color=c, label=f"{lab}, 2010-2022 (n={n_dev:,})")
        ax.scatter(xs, oot, s=24, facecolor=CARD, edgecolor=INK, linewidth=1.1, zorder=3,
                   label=f"2023-2026 (n={noot[0]}/{noot[1]})" if j == 1 else None)
        for xx, v, o in zip(xs, dev, oot):
            ax.text(xx, max(v, o) + 2.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=7.5, color=INK)
    ax.set_xticks(range(len(ks)))
    ax.set_xticklabels([f">= {k:g}x IB" for k in ks], fontsize=7.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, 92)
    style_axis(ax)
    h, lab = ax.get_legend_handles_labels()
    ax.legend([h[1], h[2], h[0]], [lab[1], lab[2], lab[0]], loc="upper right")
    notes_panel(fig, NOTES["10_ib_extension_ladder"])
    save(fig, "10_ib_extension_ladder.png")


def gap_fill(g):
    order = ["<0.1σ", "0.1-0.25σ", "0.25-0.5σ", "0.5-0.75σ", "0.75-1σ", ">1σ"]
    fig = frame(11, "Share of NQ sessions trading back to the prior 16:00 close, by gap size in VXN-implied daily "
                    "moves. Calm (grey) vs stressed (blue).")
    for i, dirn in enumerate(("gap down", "gap up")):
        ax = fig.add_axes([L + 0.03 + i * 0.425, CB, 0.36, CT - CB - 0.04])
        w = 0.42
        for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", NEUTRAL, "calm"), ("stressed (2+ flags)", BLUE, "stressed"))):
            d = g[(g.direction == dirn) & (g.regime == reg)].set_index("gap_size").reindex(order)
            xs = np.arange(len(order)) + (j - 0.5) * (w + 0.03)
            ax.bar(xs, d.fill_rate, width=w, color=c, label=lab)
            for xx, v, n in zip(xs, d.fill_rate, d.n):
                ax.text(xx, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=6.3, color=INK)
                ax.text(xx, 1.5, f"n={int(n)}", ha="center", va="bottom", rotation=90, fontsize=5.2,
                        color=CARD if j == 1 else INK)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels(["<.1", ".1-.25", ".25-.5", ".5-.75", ".75-1", ">1"], fontsize=6.6)
        ax.set_xlabel("gap size (sigma)", fontsize=7.5)
        panel_title(ax, dirn)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylim(0, 110)
        style_axis(ax)
        if i == 1:
            ax.legend(loc="upper right")
    notes_panel(fig, NOTES["11_gap_fill"])
    save(fig, "11_gap_fill.png")


def vx_curve(bleed, vev):
    fig = frame(12, "Left: roll effect per month on a VXX-style long-VIX-futures position with VIX unchanged. "
                    "Right: NQ 20-day return vs all days after each curve reversal (90% range).")
    order = ["steep contango (VX2/VX1 > +5%)", "mild contango", "flat / inverted VX1-VX2", "backwardation (VIX >= VX1)"]
    labs = ["Steep\ncontango", "Mild\ncontango", "Flat", "Backwar-\ndation"]
    b = bleed.set_index("state").reindex(order)
    ax = fig.add_axes([L + 0.03, CB + 0.03, 0.36, CT - CB - 0.07])
    vals = b.roll_effect_per_month.to_numpy()
    ax.bar(range(4), vals, color=[RED if v < 0 else BLUE for v in vals], width=0.6)
    for xx, v in zip(range(4), vals):
        ax.text(xx, v + (0.8 if v >= 0 else -0.8), f"{v:+.0f}%", ha="center", va="bottom" if v >= 0 else "top",
                fontsize=8, color=INK)
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"{lb}\n{int(dd):,} days" for lb, dd in zip(labs, b.days)], fontsize=6.6)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    ax.set_ylim(-17, 17)
    panel_title(ax, "Roll effect / month")
    style_axis(ax)
    ax2 = fig.add_axes([0.58, CB + 0.03, 0.32, CT - CB - 0.07])
    sigs = [("term_normalises", "VIX/VIX3M\n< 1 again"), ("spot_below_front_again", "VIX/VX1\n< 1 again"),
            ("front_below_second_again", "VX1/VX2\n< 1 again")]
    x = vev[(vev.symbol == "nq") & (vev.period == "all") & (vev.horizon == 20)].set_index("signal")
    for i, (s, lab) in enumerate(sigs):
        r = x.loc[s]
        sig = r.excess_ci5 > 0
        ax2.vlines(i, r.excess_ci5 * 100, r.excess_ci95 * 100, color=BLUE if sig else NEUTRAL, linewidth=1.6)
        if sig:
            ax2.scatter([i], [r.excess * 100], s=34, color=BLUE, zorder=3)
        else:
            ax2.scatter([i], [r.excess * 100], s=34, facecolor=CARD, edgecolor=MID, linewidth=1.1, zorder=3)
        ax2.text(i + 0.12, r.excess * 100, f"{r.excess * 100:+.1f}%\nn={int(r.n)}", fontsize=7, color=INK, va="center")
    ax2.axhline(0, color=INK2, linewidth=0.8)
    ax2.set_xticks(range(3))
    ax2.set_xticklabels([l for _, l in sigs], fontsize=7)
    ax2.set_xlim(-0.5, 2.8)
    ax2.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    panel_title(ax2, "NQ 20d vs all days")
    style_axis(ax2)
    notes_panel(fig, NOTES["12_vix_futures_curve"])
    save(fig, "12_vix_futures_curve.png")


def write_notes():
    lines = ["# Volatility study: notes for each slide", "", "Same text as the slides, for thread or write-up use.", "",
             f"## 1. {TITLES[1]}", ""]
    for key in ("question", "data"):
        lab, txt = INTRO[key]
        lines += [f"**{lab}.** {txt}", ""]
    for key in ("how", "found"):
        lab, items = INTRO[key]
        lines += [f"**{lab}**", ""] + [f"- {it}" for it in items] + [""]
    lines += [f"## 2. {TITLES[2]}", ""] + [f"- **{t}**: {d}" for t, d in TERMS] + [""]
    for key, notes in NOTES.items():
        n = int(key[:2])
        lines += [f"## {n}. {TITLES[n]}", "", f"![{TITLES[n]}]({key}.png)", ""]
        lines += [f"**{lab}.** {txt}\n" for lab, txt in zip(LABELS, notes)]
    (OUT / "NOTES.md").write_text("\n".join(lines))
    print("wrote NOTES.md")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    f = load_features()
    fut = pd.read_parquet(STUDY / "vol_signals" / "daily_futures.parquet")
    fw = forward_table(fut)
    fw = fw[fw.index.isin(f.index)]
    intro()
    terms()
    scorecard(pd.read_csv(RES / "events.csv"))
    paths(f, fut)
    stress_count(f, fw)
    bigger_moves(pd.read_csv(RES / "regime_moves.csv"))
    ev_zones(pd.read_csv(RES / "ev_zones.csv"))
    extreme_times(pd.read_csv(RES / "intraday_extreme_times.csv"))
    ib_grid(pd.read_csv(RES / "ib_by_size.csv"))
    ib_ladder(pd.read_csv(RES / "ib_extensions.csv"))
    gap_fill(pd.read_csv(RES / "intraday_gap_fill.csv"))
    vx_curve(pd.read_csv(RES / "vx_bleed.csv"), pd.read_csv(RES / "vx_events.csv"))
    write_notes()


if __name__ == "__main__":
    main()
