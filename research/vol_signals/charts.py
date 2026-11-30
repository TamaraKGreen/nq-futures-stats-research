"""Slides summarising the volatility-signal study for futures traders (dark theme, 4:5 portrait, sized for X).

    python3 research/vol_signals/charts.py      # after study.py, intraday.py, ib.py and vx_curve.py

Writes research/vol_signals/charts/NN_name.png (1600 x 2000) and research/vol_signals/charts/NOTES.md (the same
plain-English notes, for the thread text). Every chart slide carries four notes: what we looked at, why it
matters, what we found, how to use it.
Palette: the dataviz skill's validated dark categorical slots (blue, orange, aqua, amber) on #191919;
diverging blue/red for good/bad; ink #efefef / #9c9c9c.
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
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.vol_signals.signals import events, load_features  # noqa: E402
from research.vol_signals.study import forward_table  # noqa: E402

RES = ROOT / "research" / "vol_signals" / "results"
OUT = ROOT / "research" / "vol_signals" / "charts"

BG, PANEL, INK, INK2, GRID = "#191919", "#222222", "#efefef", "#9c9c9c", "#333333"
BLUE, ORANGE, AQUA, AMBER, RED, GRAY = "#338ced", "#e76624", "#00a888", "#d28e05", "#eb6263", "#6b6b6b"
ACCENT = "#f2a600"
TOTAL = 12
FIG = (8, 10)
CT, CB = 0.85, 0.575          # chart area (figure fraction)
NOTES_TOP, NOTES_BOT = 0.515, 0.065
FOOTER = ("NQ & ES futures 2010–2026 · Cboe VIX indexes & VIX futures · Nations SkewDex / TailDex / VolDex · S&P 500 breadth\n"
          "Signals read at the close; patterns found in 2010–2022 and checked on unseen 2023–2026 data. Statistics, not advice.")

plt.rcParams.update({
    "font.family": "Inter", "font.size": 11, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": GRID, "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": BG,
    "figure.facecolor": BG, "savefig.facecolor": BG, "axes.grid": False, "axes.spines.top": False,
    "axes.spines.right": False, "xtick.labelsize": 10, "ytick.labelsize": 10, "legend.frameon": False,
    "legend.labelcolor": INK2, "legend.fontsize": 10,
})

NAMES = {
    "skew_capitulation": "SkewDex/VIX < 2  (capitulation)",
    "term_normalises": "VIX/VIX3M back below 1",
    "tail_uncrowds": "TailDex/SkewDex back below 0.29",
    "tail_crowded": "TailDex/SkewDex ≥ 0.29",
    "back_inverted": "VIX3M/VIX6M ≥ 1",
    "term_inverted": "VIX/VIX3M ≥ 1  (inverted)",
    "skew_recovers": "SkewDex/VIX back above 2",
    "breadth_washout": "S5FD ≤ 10  (washout)",
    "breadth_thrust": "S5FD breadth thrust",
    "near_stress": "VIX9D/VIX > 1",
    "day_stress": "VIX1D/VIX > 1",
    "skew_stress": "SkewDex/VIX < 3",
    "iv_high": "VolDex IV percentile ≥ 90",
    "vix_spike": "VIX 30-day z-score ≥ 2",
    "tech_stress": "VXN/VIX ≥ 1.37  (tech stress)",
}

# ---------------------------------------------------------------------------------------------------------------
# Plain-English notes (also written to NOTES.md)
# ---------------------------------------------------------------------------------------------------------------
NOTES = {
    "03_signal_scorecard": [
        ("What we looked at", "15 readings from the fear gauge. For each one: NQ's average return over the next 5 and "
         "20 trading days after it appeared, minus the average return of all days. Each dot is that difference; the "
         "bar is the range it plausibly lies in (90%)."),
        ("Why it matters", "Plenty of traders treat a VIX spike or an inverted curve as a buy or sell signal. This "
         "checks whether that ever worked once you compare it with an ordinary day."),
        ("What we found", "Most readings (grey) did no better than a random day. Four stood out: SkewDex/VIX below 2 "
         "(+2.8% in 5 days), VIX/VIX3M and TailDex/SkewDex falling back below their lines (+1.6% to +2.1% over 20 "
         "days), and VXN/VIX at 1.37 or higher (−2.2% over 20 days)."),
        ("How to use it", "These are swing context for days to weeks, not day-trade entries. None of them predicts "
         "tomorrow's direction. Use them to lean your bias: less keen to press shorts after capitulation, more "
         "careful with NQ longs while tech stress is on."),
    ],
    "04_paths_after_signals": [
        ("What we looked at", "The day-by-day average path of NQ after the four signals that stood out, against the "
         "average path from any day (grey dashed line)."),
        ("Why it matters", "A 20-day average hides the journey. A signal that drops 5% before it pays is hard to "
         "hold, and the path shows how the edge actually arrives."),
        ("What we found", "After capitulation NQ ran up fast in the first week and was +6.1% after 20 days, against "
         "+1.4% normally. But that is only 14 cases, the typical dip along the way was about 2.5%, and Feb 2020 fell "
         "20% first. The curve signals ground higher steadily; tech stress drifted lower."),
        ("How to use it", "These edges build over weeks and can fail. If you swing them, size for the drawdown, not "
         "the average, and don't expect every case to work."),
    ],
    "05_stress_count": [
        ("What we looked at", "Six warning lights from the gauge, counted every day: VIX/VIX3M ≥ 1, VIX9D/VIX > 1, "
         "SkewDex/VIX < 3, TailDex/SkewDex ≥ 0.29, VXN/VIX ≥ 1.37 and VolDex IV percentile ≥ 90. Days are grouped by "
         "how many were on at the close."),
        ("Why it matters", "One number that says what kind of market you are in, and how hard it is likely to swing "
         "tomorrow."),
        ("What we found", "The next day's range climbs from 1.3% with no lights on to 4.6% with five or six. Average "
         "20-day returns were higher on high-stress days too, but with much bigger swings in both directions."),
        ("How to use it", "Risk first. With 3+ lights on, the same dollar risk means fewer contracts and wider stops, "
         "and a daily loss limit gets hit much faster. A higher average return is not an easy trade."),
    ],
    "06_bigger_moves_in_stress": [
        ("What we looked at", "NQ's next-day range divided by the range VIX itself predicts (VIX ÷ 16 ≈ the expected "
         "daily move in %), with each warning light on versus off."),
        ("Why it matters", "Most expected-move tools assume VIX already prices in the stress. If it doesn't, stops and "
         "targets built on it are too tight on exactly the days that hurt."),
        ("What we found", "With the curve inverted, IV high, breadth washed out or tech under stress, NQ moved 20–26% "
         "more than VIX implied. Crowded crash hedges and breadth thrusts made little difference."),
        ("How to use it", "On these days, widen stops and targets by about a fifth to a quarter, or cut size so your "
         "dollar risk stays the same. A move that looks stretched by normal standards may be ordinary in this regime."),
    ],
    "07_expected_move_zones": [
        ("What we looked at", "Expected-move zones as many TradingView scripts draw them: prior close ± k × "
         "(vol index ÷ √365). We counted how often each session reached each zone, per side, using different vol "
         "indexes."),
        ("Why it matters", "A level only helps if you know how often price gets there. Using an S&P vol index on the "
         "Nasdaq can quietly change those odds."),
        ("What we found", "The same 1× zone built from VolDex (an S&P measure) was hit on 43% of NQ sessions per side, "
         "but 30% on ES. Built from VXN (the Nasdaq's VIX), NQ came in at 27%, in line with ES. Classic zones are also "
         "hit far more on stressed days, so our updated indicator scales them by VIX/VIX3M."),
        ("How to use it", "On NQ, build expected-move levels from VXN. Know the odds: a 1× zone is touched in roughly 1 "
         "session in 3 or 4 per side, a 1.5× zone in about 1 in 8 to 10."),
    ],
    "08_high_low_timing": [
        ("What we looked at", "Which 30-minute window of the regular session (09:30–16:00 ET) set the day's high and "
         "low, split into calm days (0–1 warning lights) and stressed days (2+)."),
        ("Why it matters", "Knowing when extremes usually print helps you decide when to fade a move and when to let "
         "a trade run."),
        ("What we found", "The opening half hour is the most common time for the high or low either way, and the last "
         "half hour is next. On stressed days the close matters more: lows set in the final 30 minutes rise from 12% "
         "to 18% of sessions, highs from 20% to 24%."),
        ("How to use it", "On stress days, don't assume the range is set by lunchtime; late breaks are more common. On "
         "calm days the open often marks one end of the day."),
    ],
    "09_ib_size_and_stress": [
        ("What we looked at", "The initial balance (IB) is the first hour's range, 09:30–10:30 ET. We sized it against "
         "the day's expected move (small < 0.45σ, large > 0.62σ), then asked: how often do both the IB high and low get "
         "taken, and how often does the first break run another full IB?"),
        ("Why it matters", "IB traders choose between fading the edges and trading the breakout. Whether an IB is "
         "'small' depends on volatility, not on a fixed number of points."),
        ("What we found", "A small IB on a stressed day saw both sides taken 47% of the time and the first break run 1× "
         "the IB 49% of the time. A large IB on a calm day: 9% and 13%."),
        ("How to use it", "Small IB in a high-vol regime: expect expansion and give breakouts room. Large IB on a calm "
         "day: the range is often set, edge fades work more often, take profits sooner."),
    ],
    "10_ib_extension_ladder": [
        ("What we looked at", "Once price first breaks out of the IB, how far beyond it does it travel, in multiples of "
         "the IB's own range? Bars are 2010–2022; dots are 2023–2026, data never used to build anything."),
        ("Why it matters", "It turns profit targets into odds instead of guesses, and it shows whether those odds held "
         "up recently."),
        ("What we found", "Calm days: the first break reaches 0.5× the IB about 52% of the time, 1× 23%, 1.5× 10%, 2× "
         "4%. Stressed days run further: 60%, 29%, 15%, 7%. Recent years match. Only 52% of first breaks are still "
         "beyond the IB at the close."),
        ("How to use it", "Take partials near 0.5×. A full 1× is roughly a 1-in-4 shot on calm days, so trail runners "
         "rather than holding for it. Don't assume a breakout holds into the close."),
    ],
    "11_gap_fill": [
        ("What we looked at", "The gap is the 09:30 open versus the prior 16:00 close. A gap fills if price trades back "
         "to that close during the session. We measured gap size in expected moves and split calm from stressed days."),
        ("Why it matters", "Gap fills are a popular setup, but the odds depend almost entirely on how big the gap is "
         "relative to the day's normal movement."),
        ("What we found", "Tiny gaps (under 0.1σ) filled 91–98% of the time. Gaps of 0.25–0.5σ filled about half the "
         "time, gaps over 1σ only 15–25%. On stressed days gap-downs filled more often at every size."),
        ("How to use it", "Convert the gap into expected moves: gap % ÷ (VXN ÷ 16). Small gaps: the fill is the base "
         "case. Big gaps: don't assume a fill; trend days are more likely."),
    ],
    "12_vix_futures_curve": [
        ("What we looked at", "The daily price of every VIX futures contract since 2004. We rebuilt a VXX-style "
         "long-VIX-futures index, separated the roll from moves in VIX itself, and tested curve flips on NQ."),
        ("Why it matters", "The futures curve explains why long-VIX products lose money most of the time, and its flips "
         "mark when stress is building or fading."),
        ("What we found", "Normal contango (futures above spot) on 70% of days. In steep contango the roll alone cost a "
         "long-VIX position about 12% a month; in backwardation it paid about 13% a month if VIX held still, but VIX "
         "usually fell from there. Of the flip-backs, only VIX/VIX3M carried a real edge for NQ."),
        ("How to use it", "Backwardation means a stress regime: expect bigger ranges. For timing, watch VIX/VIX3M "
         "dropping back below 1, not the moment it inverts."),
    ],
}

INTRO = {
    "question": ("THE QUESTION", "Traders watch 'fear gauge' readings: VIX against VIX3M, SkewDex, TailDex, breadth. "
                 "Do they actually tell you where NQ and ES go next, or how far they move?"),
    "data": ("THE DATA", "NQ futures 2010–2026 and ES 2011–2026 at one-minute detail · VIX family indexes from Cboe "
             "(2009 on) · Nations SkewDex, TailDex and VolDex (2013 on) · S&P 500 breadth (2017 on) · every VIX futures "
             "contract since 2004."),
    "how": ("HOW WE TESTED", [
        "Each reading was taken at the day's close and the trade assumed at the futures close that day, so nothing uses "
        "information from the future.",
        "Every result is compared with an ordinary day. NQ rises in roughly two of every three months anyway, so 'up 65% "
        "of the time' only means something against that baseline.",
        "Rules were fixed before testing. Patterns found in 2010–2022 were then checked on 2023–2026, data that was "
        "never used to find them.",
        "Futures contract rolls were stitched out, so multi-day returns are real.",
    ]),
    "found": ("WHAT WE FOUND", [
        "Fear readings tell you HOW FAR the market is likely to move far better than WHICH WAY.",
        "None of them predicts tomorrow's direction.",
        "A handful carry an edge over the next 1–4 weeks (slides 3–4).",
        "Stress changes the shape of the day: bigger ranges, later highs and lows, more two-sided IB days (slides 5–11).",
    ]),
}

TERMS = [
    ("VIX", "The options market's estimate of how much the S&P 500 will swing over the next 30 days, as a yearly %. "
            "Divide by 16 for a rough daily move: VIX 16 ≈ 1% a day."),
    ("VIX9D / VIX3M", "The same estimate over the next 9 days and the next 3 months."),
    ("VIX/VIX3M", "Near-term fear versus longer-term fear. Normally below 1. At 1 or above the curve is 'inverted': "
                  "the market is more worried about now than later."),
    ("VXN", "The VIX of the Nasdaq-100, the index behind NQ."),
    ("VolDex (VOLI)", "Implied volatility of at-the-money SPY options: a cleaner VIX that leaves out the extra cost of "
                      "crash protection."),
    ("SkewDex (SDEX)", "The price of normal downside protection (puts about one standard move below the market). "
                       "SkewDex/VIX under 2 means protection is cheap relative to fear: typical of panic peaks."),
    ("TailDex (TDEX)", "The price of crash protection (puts three standard moves below). TailDex/SkewDex high means "
                       "crash hedges are crowded."),
    ("S5FD", "Share of S&P 500 stocks above their 5-day average. ≤ 10 = washout; a jump from ≤ 25 to ≥ 90 = thrust."),
    ("Warning lights", "Six of the readings above, each on or off. 0–1 on = calm, 2 or more = stressed."),
    ("Expected move (σ)", "The day's typical move implied by a vol index: index ÷ 16 in %. Measuring ranges and gaps "
                          "in σ makes 2012 and 2025 comparable."),
    ("Initial balance (IB)", "The range of the first hour of the regular session, 09:30–10:30 ET."),
    ("VX1, VX2 · contango", "The front and second VIX futures. Contango: futures priced above spot VIX (normal). "
                            "Backwardation: spot above futures (stress)."),
]


# ---------------------------------------------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------------------------------------------
def frame(n, title, subtitle):
    fig = plt.figure(figsize=FIG, dpi=200)
    fig.text(0.05, 0.952, title, fontsize=21, fontweight="semibold", color=INK, va="bottom")
    fig.text(0.95, 0.016, f"{n}/{TOTAL}", fontsize=11, color=INK2, ha="right", va="bottom", fontweight="medium")
    if subtitle:
        fig.text(0.05, 0.94, "\n".join(textwrap.wrap(subtitle, 92)), fontsize=11, color=INK2, va="top", linespacing=1.35)
    fig.text(0.05, 0.016, FOOTER, fontsize=7.6, color=INK2, va="bottom", linespacing=1.5)
    return fig


def notes_panel(fig, notes, top=NOTES_TOP, bot=NOTES_BOT):
    fig.patches.append(FancyBboxPatch((0.035, bot), 0.93, top - bot, boxstyle="round,pad=0,rounding_size=0.012",
                                      transform=fig.transFigure, facecolor=PANEL, edgecolor="none", zorder=0))
    for size in (11.0, 10.5, 10.0, 9.5):
        width = int(86 * 11.0 / size)
        line_h = size / 72 * 1.38 * 1.2 / FIG[1]   # rendered line pitch (font size x linespacing x 1.2)
        blocks = [(lab, textwrap.wrap(txt, width)) for lab, txt in notes]
        need = sum(line_h * 1.1 + line_h * len(lines) + 0.014 for _, lines in blocks)
        if need <= (top - bot) - 0.03:
            break
    y = top - 0.02
    for lab, lines in blocks:
        fig.text(0.06, y, lab.upper(), fontsize=size * 0.86, fontweight="bold", color=ACCENT, va="top")
        y -= line_h * 1.1
        fig.text(0.06, y, "\n".join(lines), fontsize=size, color=INK, va="top", linespacing=1.38)
        y -= line_h * len(lines) + 0.014


def style_axis(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)


def pct(v, d=0, sign=False):
    return f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%"


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


# ---------------------------------------------------------------------------------------------------------------
# 1-2: intro slides
# ---------------------------------------------------------------------------------------------------------------
def intro():
    fig = frame(1, "Does the fear gauge help futures traders?", "What we tested, how, and the short answer.")
    y = 0.885
    for key in ("question", "data"):
        lab, txt = INTRO[key]
        fig.text(0.06, y, lab, fontsize=10, fontweight="bold", color=ACCENT, va="top")
        lines = textwrap.wrap(txt, 84)
        fig.text(0.06, y - 0.024, "\n".join(lines), fontsize=12, color=INK, va="top", linespacing=1.4)
        y -= 0.024 + len(lines) * 0.028 + 0.022
    lab, items = INTRO["how"]
    fig.text(0.06, y, lab, fontsize=10, fontweight="bold", color=ACCENT, va="top")
    y -= 0.026
    for it in items:
        lines = textwrap.wrap(it, 80)
        fig.text(0.075, y, "•", fontsize=12, color=ACCENT, va="top")
        fig.text(0.095, y, "\n".join(lines), fontsize=11.5, color=INK, va="top", linespacing=1.38)
        y -= len(lines) * 0.0265 + 0.010
    y -= 0.008
    lab, items = INTRO["found"]
    top = y + 0.012
    box_h = top - 0.07
    fig.patches.append(FancyBboxPatch((0.035, top - box_h), 0.93, box_h, boxstyle="round,pad=0,rounding_size=0.012",
                                      transform=fig.transFigure, facecolor=PANEL, edgecolor="none", zorder=0))
    fig.text(0.06, y - 0.008, lab, fontsize=10, fontweight="bold", color=ACCENT, va="top")
    y -= 0.04
    for i, it in enumerate(items, 1):
        lines = textwrap.wrap(it, 70)
        fig.text(0.06, y + 0.004, str(i), fontsize=22, fontweight="bold", color=BLUE, va="top")
        fig.text(0.11, y, "\n".join(lines), fontsize=12.5, color=INK, va="top", linespacing=1.35, fontweight="medium")
        y -= max(len(lines), 1) * 0.0285 + 0.02
    save(fig, "01_what_we_tested.png")


def terms():
    fig = frame(2, "The terms, in plain English", "Everything on the next ten slides uses these.")
    y = 0.885
    for term, txt in TERMS:
        lines = textwrap.wrap(txt, 66)
        fig.text(0.06, y, term, fontsize=11, fontweight="bold", color=ACCENT, va="top")
        fig.text(0.33, y, "\n".join(lines), fontsize=10.5, color=INK, va="top", linespacing=1.32)
        y -= len(lines) * 0.0232 + 0.015
        fig.add_artist(plt.Line2D([0.06, 0.94], [y + 0.009, y + 0.009], transform=fig.transFigure, color=GRID, lw=0.6))
    save(fig, "02_terms.png")


# ---------------------------------------------------------------------------------------------------------------
# 3-12: chart slides
# ---------------------------------------------------------------------------------------------------------------
def scorecard(ev):
    x = ev[(ev.symbol == "nq") & (ev.period == "all") & ev.signal.isin(NAMES)]
    fig = frame(3, "Which fear-gauge signals moved NQ?",
                "NQ's average return after each signal, minus the average of all days (dot), with its 90% range (bar).")
    order = x[x.horizon == 20].set_index("signal").excess.sort_values().index
    for i, (h, lab) in enumerate(((5, "Next 5 days"), (20, "Next 20 days"))):
        ax = fig.add_axes([0.37 + i * 0.315, CB, 0.27, CT - CB - 0.03])
        d = x[x.horizon == h].set_index("signal").reindex(order)
        y = np.arange(len(d))
        col = np.where(d.excess_ci5 > 0, BLUE, np.where(d.excess_ci95 < 0, RED, GRAY))
        ax.hlines(y, d.excess_ci5 * 100, d.excess_ci95 * 100, color=col, linewidth=1.8, alpha=0.55)
        ax.scatter(d.excess * 100, y, s=42, color=col, zorder=3, edgecolor=BG, linewidth=1.5)
        ax.axvline(0, color=INK2, linewidth=0.9)
        for yy, v, hi, lo, c in zip(y, d.excess * 100, d.excess_ci95 * 100, d.excess_ci5 * 100, col):
            if c == BLUE:
                ax.text(hi + 0.25, yy, pct(v, 1, True), ha="left", va="center", fontsize=9, color=INK)
            elif c == RED:
                ax.text(lo - 0.25, yy, pct(v, 1, True), ha="right", va="center", fontsize=9, color=INK)
        ax.set_yticks(y)
        ax.set_yticklabels([NAMES[s] for s in d.index] if i == 0 else [], fontsize=9)
        ax.set_title(lab, loc="left", fontsize=11.5, color=INK, pad=6, fontweight="medium")
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
        ax.tick_params(axis="x", labelsize=9)
        style_axis(ax, "x")
        ax.set_ylim(-0.7, len(d) - 0.3)
        lo, hi = ax.get_xlim()
        ax.set_xlim(lo - (hi - lo) * 0.08, hi + (hi - lo) * 0.28)
    fig.text(0.05, CB - 0.035, "●", color=BLUE, fontsize=10)
    fig.text(0.07, CB - 0.035, "better than an ordinary day", color=INK2, fontsize=9.5)
    fig.text(0.33, CB - 0.035, "●", color=RED, fontsize=10)
    fig.text(0.35, CB - 0.035, "worse", color=INK2, fontsize=9.5)
    fig.text(0.43, CB - 0.035, "●", color=GRAY, fontsize=10)
    fig.text(0.45, CB - 0.035, "no different from an ordinary day", color=INK2, fontsize=9.5)
    notes_panel(fig, NOTES["03_signal_scorecard"], top=CB - 0.05)
    save(fig, "03_signal_scorecard.png")


def paths(f, fut):
    nq = fut[fut.symbol == "nq"].set_index("date").close
    nq = nq[nq.index.isin(f.index)]
    cum = pd.concat({k: nq.shift(-k) / nq - 1 for k in range(21)}, axis=1) * 100
    fig = frame(4, "What NQ did after the four clearest signals",
                "Average NQ return from the close on the signal day, by trading days after. Grey: the same for all days.")
    ax = fig.add_axes([0.09, CB, 0.48, CT - CB])
    base = cum.loc[cum.index >= "2013-06-21"].mean()
    ax.plot(base.index, base.values, color=GRAY, linewidth=1.8, linestyle=(0, (4, 3)))
    series = [("skew_capitulation", BLUE, "SkewDex/VIX < 2"), ("term_normalises", AQUA, "VIX/VIX3M < 1 again"),
              ("tail_uncrowds", AMBER, "TailDex/SkewDex < 0.29 again"), ("tech_stress", ORANGE, "VXN/VIX ≥ 1.37")]
    ends = [[base.iloc[-1], f"All days  {pct(base.iloc[-1], 1, True)}", INK2]]
    for name, c, lab in series:
        e = events(f, name)
        sub = cum.loc[cum.index.isin(e)].dropna()
        m = sub.mean()
        ax.plot(m.index, m.values, color=c, linewidth=2.2)
        ax.scatter([20], [m.iloc[-1]], color=c, s=40, zorder=3, edgecolor=BG, linewidth=1.5)
        ends.append([m.iloc[-1], f"{lab}  {pct(m.iloc[-1], 1, True)}  (n={len(sub)})", INK])
    ends.sort(key=lambda r: r[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 0.5)
    for yv, lab, c in ends:
        ax.text(20.4, yv, lab, color=c, va="center", fontsize=9)
    ax.axhline(0, color=INK2, linewidth=0.9)
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("trading days after the signal", fontsize=9.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    style_axis(ax)
    notes_panel(fig, NOTES["04_paths_after_signals"])
    save(fig, "04_paths_after_signals.png")


def stress_count(f, fw):
    g = fw[fw.symbol == "nq"].join(f["stress_count"], how="inner").dropna(subset=["stress_count", "ret20"])
    g["b"] = g.stress_count.clip(upper=5).astype(int)
    s = g.groupby("b").agg(n=("ret20", "size"), ret20=("ret20", "mean"), up=("ret20", lambda v: (v > 0).mean()),
                           rng=("next_range", "mean"))
    fig = frame(5, "More warning lights: bigger swings",
                "NQ grouped by how many of six warning lights were on at the close.")
    labels = [str(i) if i < 5 else "5–6" for i in s.index]
    for i, (col, title, fmt, c) in enumerate((("rng", "Next-day range (high − low)", "{:.1f}%", ORANGE),
                                              ("ret20", "Average return, next 20 days", "{:+.1f}%", BLUE))):
        ax = fig.add_axes([0.09 + i * 0.46, CB + 0.03, 0.39, CT - CB - 0.06])
        v = s[col] * 100
        ax.bar(range(len(v)), v, color=c, width=0.62)
        for xx, vv in enumerate(v):
            ax.text(xx, vv + v.max() * 0.02, fmt.format(vv), ha="center", va="bottom", fontsize=9.5, color=INK)
        ax.set_xticks(range(len(v)))
        ax.set_xticklabels(labels)
        ax.set_xlabel("warning lights on", fontsize=9.5)
        ax.set_title(title, loc="left", fontsize=11.5, color=INK, pad=8, fontweight="medium")
        ax.yaxis.set_major_formatter(lambda vv, _: f"{vv:.0f}%")
        style_axis(ax)
    notes_panel(fig, NOTES["05_stress_count"])
    save(fig, "05_stress_count.png")


def bigger_moves(rm):
    x = rm[(rm.symbol == "nq") & (rm.period == "all")]
    p = x.pivot_table(index="state", columns="value", values="range_over_sigma")
    p.columns = ["off", "on"]
    labels = {"term_inverted": "VIX/VIX3M ≥ 1", "breadth_washout": "S5FD ≤ 10", "iv_high": "VolDex IVP ≥ 90",
              "tech_stress": "VXN/VIX ≥ 1.37", "skew_capitulation": "SkewDex/VIX < 2", "near_stress": "VIX9D/VIX > 1",
              "skew_stress": "SkewDex/VIX < 3", "tail_crowded": "TailDex/SkewDex ≥ 0.29", "breadth_thrust": "S5FD thrust"}
    p = p.loc[[k for k in labels if k in p.index]]
    p["lift"] = p.on / p.off
    p = p.sort_values("lift")
    fig = frame(6, "In stress, NQ moves more than VIX says it will",
                "Next-day NQ range divided by the move VIX implies, with each warning light off (grey) vs on (blue).")
    ax = fig.add_axes([0.28, CB, 0.6, CT - CB])
    y = np.arange(len(p))
    ax.hlines(y, p.off, p.on, color=GRID, linewidth=3.5)
    ax.scatter(p.off, y, s=70, color=GRAY, zorder=3, edgecolor=BG, linewidth=1.5, label="light off")
    ax.scatter(p.on, y, s=70, color=BLUE, zorder=3, edgecolor=BG, linewidth=1.5, label="light on")
    for yy, (a, b, lift) in enumerate(zip(p.off, p.on, p.lift)):
        ax.text(max(a, b) + 0.025, yy, f"{lift - 1:+.0%}", va="center", fontsize=9.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([labels[s] for s in p.index], fontsize=9.5)
    ax.set_xlabel("next-day range ÷ VIX-implied daily move", fontsize=9.5)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}×")
    ax.set_xlim(1.3, 2.05)
    style_axis(ax, "x")
    ax.legend(loc="lower right", handletextpad=0.3)
    notes_panel(fig, NOTES["06_bigger_moves_in_stress"])
    save(fig, "06_bigger_moves_in_stress.png")


def ev_zones(z):
    fig = frame(7, "Same expected-move zones, different odds on NQ",
                "Share of sessions (18:00–16:00 ET) that reached each zone, per side. Zone = prior close ± k × index/√365.")
    ax = fig.add_axes([0.1, CB, 0.56, CT - CB])
    ks = np.array([0.25, 0.5, 1.0, 1.5])
    ends = []
    for sym, src, c, lab in (("nq", "VOLI", ORANGE, "NQ with VolDex"), ("nq", "VXN", BLUE, "NQ with VXN"),
                             ("es", "VOLI", AQUA, "ES with VolDex")):
        d = z[(z.symbol == sym) & (z.vol_source == src) & (z.period == "all") & (z.unit == "b=V/sqrt365")]
        side = ((d.hit_up + d.hit_dn) / 2 * 100).to_numpy()
        ax.plot(d.k, side, color=c, linewidth=2.2, marker="o", markersize=7, markeredgecolor=BG, markeredgewidth=1.5)
        v1 = side[2]
        below = src == "VXN"
        ax.text(1.03, v1 - 1.5 if below else v1 + 1.2, f"{v1:.0f}%", color=INK, fontsize=9.5, ha="left",
                va="top" if below else "bottom")
        ends.append([side[-1], lab, c])
    ends.sort(key=lambda r: r[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 5)
    for yv, lab, c in ends:
        ax.text(1.56, yv, lab, color=INK, fontsize=10, va="center")
    ax.set_xticks(ks)
    ax.set_xticklabels(["0.25×", "0.5×", "1×", "1.5×"])
    ax.set_xlim(0.18, 1.55)
    ax.set_xlabel("zone distance from the prior close", fontsize=9.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, 92)
    style_axis(ax)
    notes_panel(fig, NOTES["07_expected_move_zones"])
    save(fig, "07_expected_move_zones.png")


def extreme_times(t):
    fig = frame(8, "When NQ sets its high and low",
                "Share of regular sessions whose high / low printed in each 30-minute window. Calm = 0–1 lights, stressed = 2+.")
    buckets = t.bucket.unique()
    for i, ext in enumerate(("high", "low")):
        ax = fig.add_axes([0.09 + i * 0.46, CB, 0.39, CT - CB - 0.04])
        w = 0.4
        vals = []
        for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", GRAY, "calm"), ("stressed (2+ flags)", BLUE, "stressed"))):
            d = t[(t.extreme == ext) & (t.regime == reg)].set_index("bucket").reindex(buckets)
            ax.bar(np.arange(len(d)) + (j - 0.5) * (w + 0.02), d.pct, width=w, color=c, label=lab)
            vals.append(d.pct.to_numpy())
        vals = np.vstack(vals)
        for idx in (0, len(buckets) - 1):
            first = idx == 0
            ax.text(idx - 0.4 if first else idx + 0.4, vals[:, idx].max() + 1.0, f"{vals[0, idx]:.0f}% → {vals[1, idx]:.0f}%",
                    ha="left" if first else "right", va="bottom", fontsize=9.5, color=INK)
        ax.set_xticks(np.arange(len(buckets)))
        ax.set_xticklabels([b if k % 3 == 0 else "" for k, b in enumerate(buckets)], fontsize=9)
        ax.set_title(f"Session {ext}", loc="left", fontsize=11.5, color=INK, pad=8, fontweight="medium")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylim(0, 40)
        style_axis(ax)
        if i == 0:
            ax.legend(loc="upper center", fontsize=9.5)
    notes_panel(fig, NOTES["08_high_low_timing"])
    save(fig, "08_high_low_timing.png")


def ib_grid(zs):
    fig = frame(9, "Initial balance: small IB + stressed day = expansion",
                "First hour (09:30–10:30 ET). IB size measured against the VXN-implied daily move.")
    sizes = ["small", "medium", "large"]
    zs = zs.assign(size=zs.ib_size.str.split(" ").str[0])
    cmap = LinearSegmentedColormap.from_list("blues", ["#1d2a3a", "#1757ac", "#338ced", "#9dc8f7"])
    for i, (col, title) in enumerate((("both_sides", "Both sides of the IB taken"),
                                      ("ext_first_ge1", "First break runs ≥ 1× the IB"))):
        ax = fig.add_axes([0.13 + i * 0.44, CB + 0.03, 0.36, CT - CB - 0.07])
        m = zs.pivot_table(index="regime", columns="size", values=col)[sizes].loc[["stressed (2+ flags)", "calm (0-1 flags)"]]
        n = zs.pivot_table(index="regime", columns="size", values="n")[sizes].loc[m.index]
        ax.imshow(m.values, cmap=cmap, vmin=5, vmax=55, aspect="auto")
        for r in range(2):
            for c in range(3):
                v = m.values[r, c]
                dark = v > 42
                ax.text(c, r - 0.08, f"{v:.0f}%", ha="center", va="center", fontsize=17, fontweight="semibold",
                        color="#0b0b0b" if dark else INK)
                ax.text(c, r + 0.27, f"n={int(n.values[r, c])}", ha="center", va="center", fontsize=8,
                        color="#0b0b0b" if dark else "#cfd8e3")
        ax.set_xticks(range(3))
        ax.set_xticklabels(["small IB", "medium", "large IB"], fontsize=9.5)
        ax.set_yticks(range(2))
        ax.set_yticklabels(["stressed", "calm"] if i == 0 else [], fontsize=9.5)
        ax.set_title(title, loc="left", fontsize=11, color=INK, pad=8, fontweight="medium")
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xticks(np.arange(-0.5, 3), minor=True)
        ax.set_yticks(np.arange(-0.5, 2), minor=True)
        ax.grid(which="minor", color=BG, linewidth=3)
        ax.tick_params(which="minor", length=0)
    notes_panel(fig, NOTES["09_ib_size_and_stress"])
    save(fig, "09_ib_size_and_stress.png")


def ib_ladder(e):
    fig = frame(10, "How far the first IB break runs",
                "Share of NQ sessions where the first-broken side extends at least k × the IB range.")
    ax = fig.add_axes([0.09, CB, 0.86, CT - CB])
    ks = sorted(e.k.unique())
    w = 0.36
    for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", GRAY, "calm"), ("stressed (2+ flags)", BLUE, "stressed"))):
        dev = e[(e.regime == reg) & (e.period == "dev")].set_index("k").reindex(ks).first_side
        oot = e[(e.regime == reg) & (e.period == "oot")].set_index("k").reindex(ks).first_side
        xs = np.arange(len(ks)) + (j - 0.5) * (w + 0.03)
        ax.bar(xs, dev, width=w, color=c, label=f"{lab}, 2010–2022")
        ax.scatter(xs, oot, s=45, color=INK, zorder=3, edgecolor=BG, linewidth=1.5, label="2023–2026" if j == 1 else None)
        for xx, v, o in zip(xs, dev, oot):
            ax.text(xx, max(v, o) + 2.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=9.5, color=INK)
    ax.set_xticks(range(len(ks)))
    ax.set_xticklabels([f"≥ {k:g}× IB" for k in ks], fontsize=9.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, 92)
    style_axis(ax)
    h, lab = ax.get_legend_handles_labels()
    ax.legend([h[1], h[2], h[0]], [lab[1], lab[2], lab[0]], loc="upper right", fontsize=9.5)
    notes_panel(fig, NOTES["10_ib_extension_ladder"])
    save(fig, "10_ib_extension_ladder.png")


def gap_fill(g):
    order = ["<0.1σ", "0.1-0.25σ", "0.25-0.5σ", "0.5-0.75σ", "0.75-1σ", ">1σ"]
    fig = frame(11, "Gap fills depend on gap size",
                "Share of NQ sessions that traded back to the prior 16:00 close. Gap size in VXN-implied daily moves (σ).")
    for i, dirn in enumerate(("gap down", "gap up")):
        ax = fig.add_axes([0.09 + i * 0.46, CB, 0.39, CT - CB - 0.04])
        w = 0.4
        for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", GRAY, "calm"), ("stressed (2+ flags)", BLUE, "stressed"))):
            d = g[(g.direction == dirn) & (g.regime == reg)].set_index("gap_size").reindex(order)
            xs = np.arange(len(order)) + (j - 0.5) * (w + 0.03)
            ax.bar(xs, d.fill_rate, width=w, color=c, label=lab)
            for xx, v in zip(xs, d.fill_rate):
                ax.text(xx, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=8, color=INK)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels(["<.1", ".1–.25", ".25–.5", ".5–.75", ".75–1", ">1"], fontsize=8.5)
        ax.set_xlabel("gap size (σ)", fontsize=9.5)
        ax.set_title(dirn.capitalize(), loc="left", fontsize=11.5, color=INK, pad=8, fontweight="medium")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylim(0, 110)
        style_axis(ax)
        if i == 1:
            ax.legend(loc="upper right", fontsize=9.5)
    notes_panel(fig, NOTES["11_gap_fill"])
    save(fig, "11_gap_fill.png")


def vx_curve(bleed, vev):
    fig = frame(12, "VIX futures: the roll is real, watch the flip back",
                "Left: a VXX-style long-VIX-futures position, monthly roll effect if VIX doesn't move. "
                "Right: NQ 20-day return vs all days after each curve flips back (90% range).")
    order = ["steep contango (VX2/VX1 > +5%)", "mild contango", "flat / inverted VX1-VX2", "backwardation (VIX >= VX1)"]
    labs = ["Steep\ncontango", "Mild\ncontango", "Flat", "Backwardation\n(spot > front)"]
    b = bleed.set_index("state").reindex(order)
    ax = fig.add_axes([0.09, CB + 0.03, 0.38, CT - CB - 0.07])
    vals = b.roll_effect_per_month.to_numpy()
    ax.bar(range(4), vals, color=[RED if v < 0 else BLUE for v in vals], width=0.62)
    for xx, v, dd in zip(range(4), vals, b.days):
        ax.text(xx, v + (0.8 if v >= 0 else -0.8), f"{v:+.0f}%", ha="center", va="bottom" if v >= 0 else "top",
                fontsize=10, color=INK)
    ax.axhline(0, color=INK2, linewidth=0.9)
    ax.set_xticks(range(4))
    ax.set_xticklabels(labs, fontsize=8.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    ax.set_ylim(-17, 17)
    ax.set_title("Roll effect per month, long VIX futures", loc="left", fontsize=10.5, color=INK, pad=8, fontweight="medium")
    style_axis(ax)
    ax2 = fig.add_axes([0.62, CB + 0.03, 0.33, CT - CB - 0.07])
    sigs = [("term_normalises", "VIX/VIX3M\nback below 1"), ("spot_below_front_again", "VIX/VX1\nback below 1"),
            ("front_below_second_again", "VX1/VX2\nback below 1")]
    x = vev[(vev.symbol == "nq") & (vev.period == "all") & (vev.horizon == 20)].set_index("signal")
    for i, (s, lab) in enumerate(sigs):
        r = x.loc[s]
        c = BLUE if r.excess_ci5 > 0 else GRAY
        ax2.vlines(i, r.excess_ci5 * 100, r.excess_ci95 * 100, color=c, linewidth=2, alpha=0.6)
        ax2.scatter([i], [r.excess * 100], s=60, color=c, zorder=3, edgecolor=BG, linewidth=1.5)
        ax2.text(i + 0.12, r.excess * 100, f"{r.excess * 100:+.1f}%\nn={int(r.n)}", fontsize=9, color=INK, va="center")
    ax2.axhline(0, color=INK2, linewidth=0.9)
    ax2.set_xticks(range(3))
    ax2.set_xticklabels([l for _, l in sigs], fontsize=8.5)
    ax2.set_xlim(-0.5, 2.8)
    ax2.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    ax2.set_title("NQ next 20 days vs all days", loc="left", fontsize=10.5, color=INK, pad=8, fontweight="medium")
    style_axis(ax2)
    notes_panel(fig, NOTES["12_vix_futures_curve"])
    save(fig, "12_vix_futures_curve.png")


def write_notes():
    lines = ["# Volatility study: plain-English notes for each slide", "",
             "Same text as the slides, for the thread or a write-up.", "",
             "## 1. What we tested", ""]
    for key in ("question", "data"):
        lab, txt = INTRO[key]
        lines += [f"**{lab.title()}.** {txt}", ""]
    for key in ("how", "found"):
        lab, items = INTRO[key]
        lines += [f"**{lab.title()}**", ""] + [f"- {it}" for it in items] + [""]
    lines += ["## 2. The terms", ""] + [f"- **{t}**: {d}" for t, d in TERMS] + [""]
    titles = {"03_signal_scorecard": "Which signals moved NQ", "04_paths_after_signals": "Paths after the clearest signals",
              "05_stress_count": "Warning-light count", "06_bigger_moves_in_stress": "Bigger moves than VIX implies",
              "07_expected_move_zones": "Expected-move zones", "08_high_low_timing": "When the high and low print",
              "09_ib_size_and_stress": "IB size and stress", "10_ib_extension_ladder": "IB extension ladder",
              "11_gap_fill": "Gap fills", "12_vix_futures_curve": "VIX futures curve"}
    for key, notes in NOTES.items():
        lines += [f"## {int(key[:2])}. {titles[key]}", "", f"![{titles[key]}]({key}.png)", ""]
        lines += [f"**{lab}.** {txt}" + "\n" for lab, txt in notes]
    (OUT / "NOTES.md").write_text("\n".join(lines))
    print("wrote NOTES.md")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    f = load_features()
    fut = pd.read_parquet(ROOT / "research" / "vol_signals" / "daily_futures.parquet")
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
