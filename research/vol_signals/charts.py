"""PNG charts summarising the volatility-signal study (dark theme, 16:9, sized for X).

    python3 research/vol_signals/charts.py      # after study.py, intraday.py and ib.py

Writes research/vol_signals/charts/NN_name.png (2400 x 1350).
Palette: the dataviz skill's validated dark categorical slots (blue, orange, aqua, amber) on #191919;
diverging blue/red for good/bad; ink #efefef / #9c9c9c.
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.vol_signals.signals import events, load_features  # noqa: E402
from research.vol_signals.study import forward_table  # noqa: E402

RES = ROOT / "research" / "vol_signals" / "results"
OUT = ROOT / "research" / "vol_signals" / "charts"

BG, INK, INK2, GRID = "#191919", "#efefef", "#9c9c9c", "#333333"
BLUE, ORANGE, AQUA, AMBER, RED, GRAY = "#338ced", "#e76624", "#00a888", "#d28e05", "#eb6263", "#6b6b6b"
TOTAL = 9
FOOTER = ("NQ & ES futures, Jun 2010 – Nov 2026 (Nations indexes from Jun 2013, breadth from 2017). "
          "Index data: Cboe; Nations Indexes (SkewDex, TailDex, VolDex).\n"
          "Conditions use the prior close. Rules fixed in advance; patterns checked on 2010–2022 and 2023–2026. "
          "Historical statistics, not trading advice.")
TOP, BOT = 0.745, 0.20

plt.rcParams.update({
    "font.family": "Inter", "font.size": 13, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": GRID, "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": BG,
    "figure.facecolor": BG, "savefig.facecolor": BG, "axes.grid": False, "axes.spines.top": False,
    "axes.spines.right": False, "xtick.labelsize": 12, "ytick.labelsize": 12, "legend.frameon": False,
    "legend.labelcolor": INK2, "legend.fontsize": 12,
})

NAMES = {
    "skew_capitulation": "SkewDex/VIX < 2  (capitulation)",
    "term_normalises": "VIX/VIX3M back below 1",
    "tail_uncrowds": "TailDex/SkewDex back below 0.29",
    "tail_crowded": "TailDex/SkewDex ≥ 0.29  (hedges crowded)",
    "back_inverted": "VIX3M/VIX6M ≥ 1",
    "term_inverted": "VIX/VIX3M ≥ 1  (inverted)",
    "skew_recovers": "SkewDex/VIX back above 2",
    "breadth_washout": "S5FD ≤ 10  (breadth washout)",
    "breadth_thrust": "S5FD breadth thrust",
    "near_stress": "VIX9D/VIX > 1",
    "day_stress": "VIX1D/VIX > 1",
    "skew_stress": "SkewDex/VIX < 3",
    "iv_high": "VolDex IV percentile ≥ 90",
    "vix_spike": "VIX 30-day z-score ≥ 2",
    "tech_stress": "VXN/VIX ≥ 1.37  (tech stress)",
}


def frame(n, title, subtitle, figsize=(12, 6.75)):
    fig = plt.figure(figsize=figsize, dpi=200)
    fig.text(0.04, 0.935, title, fontsize=24, fontweight="semibold", color=INK, va="bottom")
    import textwrap
    fig.text(0.04, 0.905, "\n".join(textwrap.wrap(subtitle, 112)), fontsize=13.5, color=INK2, va="top",
             linespacing=1.35)
    fig.text(0.96, 0.955, f"{n}/{TOTAL}", fontsize=12, color=INK2, ha="right", va="bottom")
    fig.text(0.04, 0.022, FOOTER, fontsize=9.5, color=INK2, va="bottom", linespacing=1.5)
    return fig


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


# 1 ------------------------------------------------------------------------------------------------------------
def scorecard(ev):
    x = ev[(ev.symbol == "nq") & (ev.period == "all") & ev.signal.isin(NAMES)]
    fig = frame(1, "Which fear-gauge signals moved NQ?",
                "Average NQ return after each signal minus the average of all days, with 90% bootstrap range. "
                "Entry at the futures close the day it fires.")
    for i, (h, lab) in enumerate(((5, "Next 5 trading days"), (20, "Next 20 trading days"))):
        ax = fig.add_axes([0.30 + i * 0.355, BOT, 0.31, 0.70 - BOT])
        d = x[x.horizon == h].set_index("signal")
        order = x[x.horizon == 20].set_index("signal").excess.sort_values().index
        d = d.reindex(order)
        y = np.arange(len(d))
        sig_pos, sig_neg = d.excess_ci5 > 0, d.excess_ci95 < 0
        col = np.where(sig_pos, BLUE, np.where(sig_neg, RED, GRAY))
        ax.hlines(y, d.excess_ci5 * 100, d.excess_ci95 * 100, color=col, linewidth=2, alpha=0.55)
        ax.scatter(d.excess * 100, y, s=90, color=col, zorder=3, edgecolor=BG, linewidth=2)
        ax.axvline(0, color=INK2, linewidth=1)
        for yy, v, hi, lo, c in zip(y, d.excess * 100, d.excess_ci95 * 100, d.excess_ci5 * 100, col):
            if c == BLUE:
                ax.text(hi + 0.2, yy, pct(v, 1, True), ha="left", va="center", fontsize=11, color=INK)
            elif c == RED:
                ax.text(lo - 0.2, yy, pct(v, 1, True), ha="right", va="center", fontsize=11, color=INK)
        ax.set_yticks(y)
        ax.set_yticklabels([f"{NAMES[s]}" for s in d.index] if i == 0 else [])
        if i == 0:
            for t, n in zip(ax.get_yticklabels(), d.n):
                t.set_fontsize(11.5)
        ax.set_title(lab, loc="left", fontsize=14, color=INK, pad=10, fontweight="medium")
        ax.set_xlabel("excess return vs all days")
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
        style_axis(ax, "x")
        ax.set_ylim(-0.7, len(d) - 0.3)
    fig.text(0.30, 0.77, "●", color=BLUE, fontsize=12)
    fig.text(0.315, 0.77, "range above zero", color=INK2, fontsize=11.5)
    fig.text(0.43, 0.77, "●", color=RED, fontsize=12)
    fig.text(0.445, 0.77, "range below zero", color=INK2, fontsize=11.5)
    fig.text(0.56, 0.77, "●", color=GRAY, fontsize=12)
    fig.text(0.575, 0.77, "not distinguishable from an ordinary day", color=INK2, fontsize=11.5)
    save(fig, "01_signal_scorecard.png")


# 2 ------------------------------------------------------------------------------------------------------------
def paths(f, fut):
    nq = fut[fut.symbol == "nq"].set_index("date").close
    nq = nq[nq.index.isin(f.index)]
    cum = pd.concat({k: nq.shift(-k) / nq - 1 for k in range(21)}, axis=1) * 100
    fig = frame(2, "What NQ did after the four clearest signals",
                "Average NQ return from the close on the signal day, by trading days after. "
                "Grey: the same average over all days.")
    ax = fig.add_axes([0.07, BOT, 0.58, TOP - BOT])
    base = cum.loc[cum.index >= "2013-06-21"].mean()
    ax.plot(base.index, base.values, color=GRAY, linewidth=2, linestyle=(0, (4, 3)))
    ax.text(20.3, base.iloc[-1], f"All days  {pct(base.iloc[-1], 1, True)}", color=INK2, va="center", fontsize=12)
    series = [("skew_capitulation", BLUE, "SkewDex/VIX < 2"), ("term_normalises", AQUA, "VIX/VIX3M < 1 again"),
              ("tail_uncrowds", AMBER, "TailDex/SkewDex < 0.29 again"), ("tech_stress", ORANGE, "VXN/VIX ≥ 1.37")]
    ends = []
    for name, c, lab in series:
        e = events(f, name)
        m = cum.loc[cum.index.isin(e)].dropna().mean()
        ax.plot(m.index, m.values, color=c, linewidth=2.4)
        ax.scatter([20], [m.iloc[-1]], color=c, s=70, zorder=3, edgecolor=BG, linewidth=2)
        ends.append([m.iloc[-1], f"{lab}  {pct(m.iloc[-1], 1, True)}  (n={len(cum.loc[cum.index.isin(e)].dropna())})", c])
    ends.sort(key=lambda r: r[0])
    for i in range(1, len(ends)):  # keep labels apart
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 0.45)
    for yv, lab, c in ends:
        ax.text(20.3, yv, lab, color=INK, va="center", fontsize=12)
    ax.axhline(0, color=INK2, linewidth=1)
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("trading days after the signal")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
    style_axis(ax)
    save(fig, "02_paths_after_signals.png")


# 3 ------------------------------------------------------------------------------------------------------------
def stress_count(f, fw):
    g = fw[fw.symbol == "nq"].join(f["stress_count"], how="inner").dropna(subset=["stress_count", "ret20"])
    g["b"] = g.stress_count.clip(upper=5).astype(int)
    s = g.groupby("b").agg(n=("ret20", "size"), ret20=("ret20", "mean"), up=("ret20", lambda v: (v > 0).mean()),
                           rng=("next_range", "mean"))
    fig = frame(3, "More fear flags: higher average returns, much bigger swings",
                "NQ by how many of six chart stress flags were on at the close "
                "(VIX/VIX3M ≥ 1, VIX9D/VIX > 1, SkewDex/VIX < 3, TailDex/SkewDex ≥ .29, VXN/VIX ≥ 1.37, IVP ≥ 90).")
    labels = [str(i) if i < 5 else "5–6" for i in s.index]
    for i, (col, title, fmt, c) in enumerate((("ret20", "Average return over the next 20 days", "{:+.1f}%", BLUE),
                                              ("rng", "Average next-day range (high − low)", "{:.1f}%", ORANGE))):
        ax = fig.add_axes([0.07 + i * 0.47, 0.27, 0.41, TOP - 0.27 - 0.03])
        v = s[col] * 100
        ax.bar(range(len(v)), v, color=c, width=0.62)
        for xx, vv in enumerate(v):
            ax.text(xx, vv + (0.12 if col == "ret20" else 0.06), fmt.format(vv), ha="center", va="bottom",
                    fontsize=12, color=INK)
        ax.set_xticks(range(len(v)))
        ax.set_xticklabels(labels)
        ax.set_xlabel("stress flags on", labelpad=34 if i == 0 else 4)
        ax.set_title(title, loc="left", fontsize=14, color=INK, pad=12, fontweight="medium")
        ax.yaxis.set_major_formatter(lambda vv, _: f"{vv:.0f}%")
        style_axis(ax)
        if i == 0:
            for xx, (n, up) in enumerate(zip(s.n, s.up)):
                ax.text(xx, -0.1, f"n={n}\n{up * 100:.0f}% up", ha="center", va="top", fontsize=9.5, color=INK2,
                        transform=ax.get_xaxis_transform())
    save(fig, "03_stress_count.png")


# 4 ------------------------------------------------------------------------------------------------------------
def bigger_moves(rm):
    x = rm[(rm.symbol == "nq") & (rm.period == "all")]
    p = x.pivot_table(index="state", columns="value", values="range_over_sigma")
    p.columns = ["off", "on"]
    labels = {"term_inverted": "VIX/VIX3M ≥ 1", "breadth_washout": "S5FD ≤ 10", "iv_high": "VolDex IVP ≥ 90",
              "tech_stress": "VXN/VIX ≥ 1.37", "skew_capitulation": "SkewDex/VIX < 2",
              "near_stress": "VIX9D/VIX > 1", "skew_stress": "SkewDex/VIX < 3",
              "tail_crowded": "TailDex/SkewDex ≥ 0.29", "breadth_thrust": "S5FD breadth thrust"}
    p = p.loc[[k for k in labels if k in p.index]]
    p["lift"] = p.on / p.off
    p = p.sort_values("lift")
    fig = frame(4, "In stress, NQ moves more than VIX says it will",
                "Next-day NQ range (high − low) divided by the move VIX implies (VIX/√252), "
                "when each state is off vs on at the prior close.")
    ax = fig.add_axes([0.25, BOT, 0.62, TOP - BOT])
    y = np.arange(len(p))
    ax.hlines(y, p.off, p.on, color=GRID, linewidth=4)
    ax.scatter(p.off, y, s=110, color=GRAY, zorder=3, edgecolor=BG, linewidth=2, label="state off")
    ax.scatter(p.on, y, s=110, color=BLUE, zorder=3, edgecolor=BG, linewidth=2, label="state on")
    for yy, (a, b, l) in enumerate(zip(p.off, p.on, p.lift)):
        ax.text(max(a, b) + 0.03, yy, f"{l - 1:+.0%}", va="center", fontsize=12, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([labels[s] for s in p.index])
    ax.set_xlabel("next-day range ÷ VIX-implied one-day move")
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}×")
    ax.set_xlim(1.3, 2.05)
    style_axis(ax, "x")
    ax.legend(loc="lower right", handletextpad=0.3)
    save(fig, "04_bigger_moves_in_stress.png")


# 5 ------------------------------------------------------------------------------------------------------------
def ev_zones(z):
    fig = frame(5, "Same expected-move zones, different odds on NQ",
                "Share of sessions (18:00–16:00) that reach each zone, per side, anchored on the prior close; "
                "zone = k × index/√365, as in the Expected Volatility script. VolDex zones are hit far more often "
                "on NQ than on ES; using VXN for NQ brings the odds in line with ES.")
    ax = fig.add_axes([0.08, BOT, 0.62, TOP - BOT])
    ks = np.array([0.25, 0.5, 1.0, 1.5])
    ends = []
    for sym, src, c, lab in (("nq", "VOLI", ORANGE, "NQ with VolDex (VOLI)"), ("nq", "VXN", BLUE, "NQ with VXN"),
                             ("es", "VOLI", AQUA, "ES with VolDex (VOLI)")):
        d = z[(z.symbol == sym) & (z.vol_source == src) & (z.period == "all") & (z.unit == "b=V/sqrt365")]
        side = ((d.hit_up + d.hit_dn) / 2 * 100).to_numpy()
        ax.plot(d.k, side, color=c, linewidth=2.4, marker="o", markersize=9, markeredgecolor=BG,
                markeredgewidth=2)
        for kk, v in zip(d.k, side):
            if kk == 1.0:
                below = src == "VXN"
                ax.text(kk + 0.03, v - 1.5 if below else v + 1.2, f"{v:.0f}%", color=INK, fontsize=12,
                        ha="left", va="top" if below else "bottom")
        ends.append([side[-1], f"{lab}", c])
    ends.sort(key=lambda r: r[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 4.5)
    for yv, lab, c in ends:
        ax.text(1.55, yv, lab, color=INK, fontsize=12.5, va="center")
    ax.set_xticks(ks)
    ax.set_xticklabels(["0.25×", "0.5×", "1×", "1.5×"])
    ax.set_xlim(0.18, 1.55)
    ax.set_xlabel("zone distance from prior close (multiples of index/√365)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, 92)
    style_axis(ax)
    save(fig, "05_expected_move_zones.png")


# 6 ------------------------------------------------------------------------------------------------------------
def extreme_times(t):
    fig = frame(6, "When NQ sets its high and low",
                "Share of regular sessions whose high / low is set in each 30-minute window. "
                "Calm = 0–1 stress flags at the prior close, stressed = 2+.")
    buckets = t.bucket.unique()
    for i, ext in enumerate(("high", "low")):
        ax = fig.add_axes([0.07 + i * 0.47, BOT, 0.41, TOP - BOT - 0.04])
        w = 0.38
        for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", GRAY, "calm"), ("stressed (2+ flags)", BLUE,
                                                                                  "stressed"))):
            d = t[(t.extreme == ext) & (t.regime == reg)].set_index("bucket").reindex(buckets)
            ax.bar(np.arange(len(d)) + (j - 0.5) * (w + 0.02), d.pct, width=w, color=c, label=lab)
            vals = d.pct.to_numpy() if j == 0 else np.vstack([vals, d.pct.to_numpy()])
        for idx in (0, len(buckets) - 1):
            first = idx == 0
            ax.text(idx - 0.35 if first else idx + 0.35, vals[:, idx].max() + 1.0,
                    f"{vals[0, idx]:.0f}% → {vals[1, idx]:.0f}%", ha="left" if first else "right",
                    va="bottom", fontsize=12, color=INK)
        ax.set_xticks(np.arange(len(buckets)))
        ax.set_xticklabels([b if k % 2 == 0 else "" for k, b in enumerate(buckets)])
        ax.set_title(f"Session {ext}", loc="left", fontsize=14, color=INK, pad=12, fontweight="medium")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylim(0, 39)
        style_axis(ax)
        if i == 0:
            ax.legend(loc="upper center")
    save(fig, "06_high_low_timing.png")


# 7 ------------------------------------------------------------------------------------------------------------
def ib_grid(zs):
    fig = frame(7, "Initial balance: a small IB on a stressed day is the one that runs",
                "NQ first hour (09:30–10:29). IB size in units of the VXN-implied one-day move: "
                "small < 0.45σ, large > 0.62σ.")
    sizes = ["small", "medium", "large"]
    zs = zs.assign(size=zs.ib_size.str.split(" ").str[0])
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blues", ["#1d2a3a", "#1757ac", "#338ced", "#9dc8f7"])
    for i, (col, title) in enumerate((("both_sides", "Both sides of the IB get taken"),
                                      ("ext_first_ge1", "First break runs ≥ 1× the IB"))):
        ax = fig.add_axes([0.10 + i * 0.46, 0.17, 0.38, 0.54])
        m = zs.pivot_table(index="regime", columns="size", values=col)[sizes]
        m = m.loc[["stressed (2+ flags)", "calm (0-1 flags)"]]
        n = zs.pivot_table(index="regime", columns="size", values="n")[sizes].loc[m.index]
        ax.imshow(m.values, cmap=cmap, vmin=5, vmax=55, aspect="auto")
        for r in range(2):
            for c in range(3):
                v = m.values[r, c]
                ax.text(c, r - 0.06, f"{v:.0f}%", ha="center", va="center", fontsize=22, fontweight="semibold",
                        color="#0b0b0b" if v > 42 else INK)
                ax.text(c, r + 0.25, f"n={int(n.values[r, c])}", ha="center", va="center", fontsize=10,
                        color="#0b0b0b" if v > 42 else "#cfd8e3")
        ax.set_xticks(range(3))
        ax.set_xticklabels(["small IB", "medium IB", "large IB"])
        ax.set_yticks(range(2))
        ax.set_yticklabels(["stressed\n(2+ flags)", "calm\n(0–1 flags)"] if i == 0 else [])
        ax.set_title(title, loc="left", fontsize=14, color=INK, pad=12, fontweight="medium")
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xticks(np.arange(-0.5, 3), minor=True)
        ax.set_yticks(np.arange(-0.5, 2), minor=True)
        ax.grid(which="minor", color=BG, linewidth=4)
        ax.tick_params(which="minor", length=0)
    save(fig, "07_ib_size_and_stress.png")


# 8 ------------------------------------------------------------------------------------------------------------
def ib_ladder(e):
    fig = frame(8, "How far the first IB break runs",
                "Share of NQ sessions where the first-broken side of the IB extends at least k × the IB range. "
                "Bars: 2010–2022; dots: 2023–2026, never used to fit anything.")
    ax = fig.add_axes([0.08, BOT, 0.84, TOP - BOT])
    ks = sorted(e.k.unique())
    w = 0.36
    for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", GRAY, "calm (0–1 flags)"),
                                       ("stressed (2+ flags)", BLUE, "stressed (2+ flags)"))):
        dev = e[(e.regime == reg) & (e.period == "dev")].set_index("k").reindex(ks).first_side
        oot = e[(e.regime == reg) & (e.period == "oot")].set_index("k").reindex(ks).first_side
        xs = np.arange(len(ks)) + (j - 0.5) * (w + 0.03)
        ax.bar(xs, dev, width=w, color=c, label=f"{lab}, 2010–2022")
        ax.scatter(xs, oot, s=80, color=INK, zorder=3, edgecolor=BG, linewidth=2,
                   label="2023–2026" if j == 1 else None)
        for xx, v, o in zip(xs, dev, oot):
            ax.text(xx, max(v, o) + 2.6, f"{v:.0f}%", ha="center", va="bottom", fontsize=12, color=INK)
    ax.set_xticks(range(len(ks)))
    ax.set_xticklabels([f"≥ {k:g}× IB" for k in ks])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, 90)
    style_axis(ax)
    h, l = ax.get_legend_handles_labels()
    ax.legend([h[1], h[2], h[0]], [l[1], l[2], l[0]], loc="upper right")
    save(fig, "08_ib_extension_ladder.png")


# 9 ------------------------------------------------------------------------------------------------------------
def gap_fill(g):
    order = ["<0.1σ", "0.1-0.25σ", "0.25-0.5σ", "0.5-0.75σ", "0.75-1σ", ">1σ"]
    fig = frame(9, "Gap fills depend on gap size, and gap-downs fill more in stress",
                "Share of NQ regular sessions that trade back to the prior 16:00 close. "
                "Gap size in units of the VXN-implied one-day move.")
    for i, dirn in enumerate(("gap down", "gap up")):
        ax = fig.add_axes([0.07 + i * 0.47, BOT, 0.41, TOP - BOT - 0.04])
        w = 0.38
        for j, (reg, c, lab) in enumerate((("calm (0-1 flags)", GRAY, "calm"),
                                           ("stressed (2+ flags)", BLUE, "stressed"))):
            d = g[(g.direction == dirn) & (g.regime == reg)].set_index("gap_size").reindex(order)
            xs = np.arange(len(order)) + (j - 0.5) * (w + 0.03)
            ax.bar(xs, d.fill_rate, width=w, color=c, label=lab)
            for xx, v in zip(xs, d.fill_rate):
                ax.text(xx, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=10, color=INK)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels([o.replace("-", "–") for o in order], fontsize=11)
        ax.set_title(dirn.capitalize(), loc="left", fontsize=14, color=INK, pad=12, fontweight="medium")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylim(0, 108)
        style_axis(ax)
        if i == 1:
            ax.legend(loc="upper right")
    save(fig, "09_gap_fill.png")


def main():
    f = load_features()
    fut = pd.read_parquet(ROOT / "research" / "vol_signals" / "daily_futures.parquet")
    fw = forward_table(fut)
    fw = fw[fw.index.isin(f.index)]
    scorecard(pd.read_csv(RES / "events.csv"))
    paths(f, fut)
    stress_count(f, fw)
    bigger_moves(pd.read_csv(RES / "regime_moves.csv"))
    ev_zones(pd.read_csv(RES / "ev_zones.csv"))
    extreme_times(pd.read_csv(RES / "intraday_extreme_times.csv"))
    ib_grid(pd.read_csv(RES / "ib_by_size.csv"))
    ib_ladder(pd.read_csv(RES / "ib_extensions.csv"))
    gap_fill(pd.read_csv(RES / "intraday_gap_fill.csv"))


if __name__ == "__main__":
    main()
