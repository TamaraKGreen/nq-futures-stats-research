"""Part 3: intraday NQ behaviour by volatility condition.

    python3 "Vix and Volatility study/vol_signals/build_daily.py"    # once
    python3 "Vix and Volatility study/vol_signals/intraday.py"

For each NQ session, the condition is read from the index closes of the **previous** trading day (known by 16:15
the evening before), so every split here is known before the session starts.

Writes to Vix and Volatility study/vol_signals/results/:
- intraday_sessions.parquet   one row per session with every measure below plus the conditions
- intraday_by_condition.csv   averages per condition (state on/off, stress-count and VXN buckets), dev/oot/all
- intraday_gap_fill.csv       gap-fill rates by gap size, calm vs stressed
- intraday_extreme_times.csv  when the RTH high and low are set (30-minute buckets), calm vs stressed

Definitions (New York time; RTH = 09:30-15:59 bars):
- overnight return = RTH open / prior session close (17:00) - 1;  RTH return = RTH close / RTH open - 1
- gap = RTH open / prior RTH close (16:00) - 1; filled = RTH trades back to the prior RTH close
- opening range (OR30) = 09:30-09:59;  initial balance (IB) = 09:30-10:29
- IB break up/down = RTH trades above IB high / below IB low after 10:30
- close location = (RTH close - RTH low) / (RTH high - RTH low): 0 = closed on the low, 1 = on the high
- trend day = open in one 20% end of the RTH range and close in the other 20% end
- sigma_d = VXN / sqrt(252): NQ's implied one-day move (best-calibrated index for NQ, see README)
Prices: cross-session measures use the roll-adjusted daily table; within-RTH measures use raw 1-minute prices
(no roll happens during RTH). Half-day sessions (< 380 RTH bars) are excluded.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.signals import load_features  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
DEV_END = pd.Timestamp("2022-12-31")
STATES = ["term_inverted", "near_stress", "skew_stress", "skew_capitulation", "tail_crowded", "tech_stress", "iv_high",
          "breadth_washout", "breadth_thrust"]


def rth_minute_stats():
    nq = load_15y(["nq"])
    t = nq.ts.dt.hour * 60 + nq.ts.dt.minute
    r = nq[(t >= 570) & (t < 960)].copy()
    r["m"] = (r.ts.dt.hour * 60 + r.ts.dt.minute - 570).to_numpy()  # minutes since 09:30
    g = r.groupby("sess")
    s = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(),
                      "bars": g.close.size()})
    hi_idx = r.loc[g.high.idxmax(), ["sess", "m"]].set_index("sess").m
    lo_idx = r.loc[g.low.idxmin(), ["sess", "m"]].set_index("sess").m
    s["hod_min"], s["lod_min"] = hi_idx, lo_idx
    for name, end in (("or30", 30), ("ib", 60)):
        w = r[r.m < end].groupby("sess")
        s[f"{name}_h"], s[f"{name}_l"], s[f"{name}_c"] = w.high.max(), w.low.min(), w.close.last()
    after = r[r.m >= 60].groupby("sess")
    s["post_ib_h"], s["post_ib_l"] = after.high.max(), after.low.min()
    after30 = r[r.m >= 30].groupby("sess")
    s["post_or_h"], s["post_or_l"] = after30.high.max(), after30.low.min()
    return s


def build_sessions():
    s = rth_minute_stats()
    s = s[s.bars >= 380]
    d = pd.read_parquet(STUDY / "vol_signals" / "daily_futures.parquet")
    d = d[(d.symbol == "nq") & (d.src == "1min")].set_index("date").sort_index()
    prev_close, prev_rth_close = d.close.shift(1), d.rth_close.shift(1)  # roll-adjusted
    # adjusted RTH open = raw RTH open scaled by that session's adjustment factor (adjusted / raw)
    x = s.join(d[["rth_open", "on_high", "on_low"]], how="inner").join(prev_close.rename("pc")).join(
        prev_rth_close.rename("prc"))
    k = x.rth_open / x.o  # roll-adjustment factor for the session (1.0 for the latest contract)
    x["overnight_ret"] = x.rth_open / x.pc - 1
    x["rth_ret"] = x.c / x.o - 1
    x["gap"] = x.rth_open / x.prc - 1
    prc_raw = x.prc / k
    x["gap_filled"] = np.where(x.gap > 0, x.l <= prc_raw, x.h >= prc_raw)
    x["rth_range"] = (x.h - x.l) / x.o
    x["rth_range_pts"] = x.h - x.l
    x["on_range"] = (x.on_high - x.on_low) / x.rth_open
    x["or30_range"] = (x.or30_h - x.or30_l) / x.o
    x["ib_range"] = (x.ib_h - x.ib_l) / x.o
    x["ib_share"] = (x.ib_h - x.ib_l) / (x.h - x.l)
    up, dn = x.post_ib_h > x.ib_h, x.post_ib_l < x.ib_l
    x["ib_break"] = np.select([up & dn, up, dn], ["both", "up", "down"], "none")
    x["ib_ext_up"] = (x.post_ib_h - x.ib_h).clip(lower=0) / (x.ib_h - x.ib_l)
    x["ib_ext_dn"] = (x.ib_l - x.post_ib_l).clip(lower=0) / (x.ib_h - x.ib_l)
    oup, odn = x.post_or_h > x.or30_h, x.post_or_l < x.or30_l
    x["or30_break"] = np.select([oup & odn, oup, odn], ["both", "up", "down"], "none")
    x["close_loc"] = (x.c - x.l) / (x.h - x.l)
    open_loc = (x.o - x.l) / (x.h - x.l)
    x["trend_day"] = ((open_loc <= 0.2) & (x.close_loc >= 0.8)) | ((open_loc >= 0.8) & (x.close_loc <= 0.2))
    x["ib_dir_holds"] = np.sign(x.ib_c - x.o) == np.sign(x.c - x.o)
    x["hod_first_hour"], x["lod_first_hour"] = x.hod_min < 60, x.lod_min < 60
    x["hod_last_hour"], x["lod_last_hour"] = x.hod_min >= 330, x.lod_min >= 330

    f = load_features()
    cond = f[STATES + ["stress_count", "VXN", "VXN/VIX", "VIX"]].shift(1)  # previous trading day's close
    cond = cond.add_prefix("prev_")
    x = x.join(cond, how="left")
    x["sigma_d"] = x.prev_VXN / 100 / np.sqrt(252)
    x["rth_range_sig"] = x.rth_range / x.sigma_d
    x["abs_gap_sig"] = x.gap.abs() / x.sigma_d
    x["period"] = np.where(x.index <= DEV_END, "dev", "oot")
    sc = x.prev_stress_count
    x["stress_bucket"] = pd.cut(sc, [-1, 0, 1, 2, 9], labels=["0", "1", "2", "3+"]).astype(str).replace("nan", np.nan)
    return x


MEASURES = {
    "n": None,
    "rth_range_pct": ("rth_range", "mean", 100), "rth_range_pts_median": ("rth_range_pts", "median", 1),
    "rth_range_sig": ("rth_range_sig", "mean", 1), "on_range_pct": ("on_range", "mean", 100),
    "overnight_ret_pct": ("overnight_ret", "mean", 100), "overnight_up": ("overnight_ret", "up", 100),
    "rth_ret_pct": ("rth_ret", "mean", 100), "rth_up": ("rth_ret", "up", 100),
    "abs_gap_pct": ("gap", "absmean", 100), "gap_fill": ("gap_filled", "mean", 100),
    "or30_range_pct": ("or30_range", "mean", 100), "ib_range_pct": ("ib_range", "mean", 100),
    "ib_share": ("ib_share", "mean", 100),
    "ib_break_up_only": ("ib_break", "eq:up", 100), "ib_break_down_only": ("ib_break", "eq:down", 100),
    "ib_break_both": ("ib_break", "eq:both", 100), "ib_break_none": ("ib_break", "eq:none", 100),
    "or30_break_both": ("or30_break", "eq:both", 100),
    "ib_dir_holds": ("ib_dir_holds", "mean", 100), "trend_day": ("trend_day", "mean", 100),
    "close_loc": ("close_loc", "mean", 100),
    "hod_first_hour": ("hod_first_hour", "mean", 100), "lod_first_hour": ("lod_first_hour", "mean", 100),
    "hod_last_hour": ("hod_last_hour", "mean", 100), "lod_last_hour": ("lod_last_hour", "mean", 100),
}


def summarise(b):
    out = {}
    for k, spec in MEASURES.items():
        if spec is None:
            out[k] = len(b)
            continue
        col, how, scale = spec
        v = b[col]
        if how == "mean":
            val = v.astype(float).mean()
        elif how == "median":
            val = v.median()
        elif how == "up":
            val = (v > 0).mean()
        elif how == "absmean":
            val = v.abs().mean()
        else:
            val = (v == how.split(":")[1]).mean()
        out[k] = val * scale
    return out


def by_condition(x):
    rows = []
    groups = [("all_sessions", pd.Series("all", index=x.index))]
    def on_off(s):
        v = pd.to_numeric(s.astype(object).where(s.notna()), errors="coerce")
        return pd.Series(np.where(v.isna(), "nan", np.where(v == 1, "on", "off")), index=s.index)

    groups += [(st, on_off(x[f"prev_{st}"])) for st in STATES]
    groups += [("stress_count", x.stress_bucket)]
    vq = x.prev_VXN.where(x.index <= DEV_END).dropna()
    edges = np.percentile(vq, [20, 40, 60, 80])
    groups += [("VXN_quintile", pd.Series(np.searchsorted(edges, x.prev_VXN, side="right") + 1,
                                          index=x.index).where(x.prev_VXN.notna()).astype("Int64").astype(str))]
    for name, lab in groups:
        for per in ("dev", "oot", "all"):
            sub = x if per == "all" else x[x.period == per]
            for val, b in sub.groupby(lab.reindex(sub.index)):
                if val in ("nan", "<NA>"):
                    continue
                rows.append(dict(condition=name, value=val, period=per, **summarise(b)))
    return pd.DataFrame(rows)


def gap_fill_table(x):
    x = x.dropna(subset=["abs_gap_sig", "prev_stress_count"])
    x = x.assign(regime=np.where(x.prev_stress_count >= 2, "stressed (2+ flags)", "calm (0-1 flags)"),
                 size=pd.cut(x.abs_gap_sig, [0, 0.1, 0.25, 0.5, 0.75, 1.0, 99],
                             labels=["<0.1σ", "0.1-0.25σ", "0.25-0.5σ", "0.5-0.75σ", "0.75-1σ", ">1σ"]),
                 direction=np.where(x.gap > 0, "gap up", "gap down"))
    rows = []
    for keys, b in x.groupby(["regime", "direction", "size"], observed=True):
        rows.append(dict(regime=keys[0], direction=keys[1], gap_size=keys[2], n=len(b),
                         fill_rate=b.gap_filled.mean() * 100, rth_ret_pct=b.rth_ret.mean() * 100))
    return pd.DataFrame(rows)


def extreme_times(x):
    x = x.dropna(subset=["prev_stress_count"])
    x = x.assign(regime=np.where(x.prev_stress_count >= 2, "stressed (2+ flags)", "calm (0-1 flags)"))
    labels = [f"{(570 + 30 * i) // 60:02d}:{(570 + 30 * i) % 60:02d}" for i in range(13)]
    rows = []
    for reg, b in x.groupby("regime"):
        for which in ("hod_min", "lod_min"):
            bk = (b[which] // 30).clip(upper=12).astype(int)
            share = bk.value_counts(normalize=True).reindex(range(13), fill_value=0) * 100
            for i, v in share.items():
                rows.append(dict(regime=reg, extreme="high" if which == "hod_min" else "low", bucket=labels[i],
                                 pct=v, n=len(b)))
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    x = build_sessions()
    x.to_parquet(OUT / "intraday_sessions.parquet")
    for name, fn in (("intraday_by_condition", by_condition), ("intraday_gap_fill", gap_fill_table),
                     ("intraday_extreme_times", extreme_times)):
        df = fn(x)
        df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
        print(f"wrote results/{name}.csv ({len(df)} rows)")
    print(f"sessions: {len(x)} ({x.index.min().date()} -> {x.index.max().date()})")


if __name__ == "__main__":
    main()
