"""Initial balance (IB, 09:30-10:29 New York) on NQ, split by the previous day's volatility condition.

    python3 "Vix and Volatility study/vol_signals/intraday.py"   # first: builds results/intraday_sessions.parquet
    python3 "Vix and Volatility study/vol_signals/ib.py"

Per session (RTH 09:30-15:59, raw 1-minute prices; no roll happens inside RTH):
- ib_sig      IB range / (prior RTH close x sigma_d), sigma_d = VXN / sqrt(252): IB size in implied one-day moves
- first_break which side of the IB trades first after 10:30 (up / down / none), and when (first_break_min)
- second_side the other side is also taken later ("both"), measured only on sessions with a first break
- ext_up/dn   furthest move beyond the IB high / low, in multiples of the IB range
- close_vs_ib RTH close above the IB high / inside / below the IB low
- held        close beyond the first-broken side (e.g. first break up and close above the IB high)

Writes results/ib_by_condition.csv, results/ib_extensions.csv, results/ib_by_size.csv,
results/ib_break_times.csv.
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

OUT = STUDY / "vol_signals" / "results"
DEV_END = pd.Timestamp("2022-12-31")
EXT_LEVELS = (0.25, 0.5, 1.0, 1.5, 2.0)


def first_breaks():
    nq = load_15y(["nq"])
    t = nq.ts.dt.hour * 60 + nq.ts.dt.minute
    r = nq[(t >= 570) & (t < 960)].copy()
    r["m"] = (r.ts.dt.hour * 60 + r.ts.dt.minute - 570).to_numpy()
    ib = r[r.m < 60].groupby("sess").agg(ib_h=("high", "max"), ib_l=("low", "min"))
    a = r[r.m >= 60].join(ib, on="sess")
    up = a[a.high > a.ib_h].groupby("sess").m.min().rename("up_min")
    dn = a[a.low < a.ib_l].groupby("sess").m.min().rename("dn_min")
    return pd.concat([up, dn], axis=1, sort=True)


def build():
    s = pd.read_parquet(OUT / "intraday_sessions.parquet")
    s = s.join(first_breaks(), how="left")
    s["ib_range_raw"] = s.ib_h - s.ib_l
    s["ib_sig"] = (s.ib_range_raw / s.o) / s.sigma_d
    um, dm = s.up_min, s.dn_min
    s["first_break"] = np.select([um.notna() & (dm.isna() | (um < dm)), dm.notna() & (um.isna() | (dm < um)),
                                  um.notna() & (um == dm)], ["up", "down", "same_bar"], "none")
    s["first_break_min"] = np.fmin(um, dm)
    s["second_side"] = um.notna() & dm.notna()
    s["ext_up"] = (s.post_ib_h - s.ib_h).clip(lower=0) / s.ib_range_raw
    s["ext_dn"] = (s.ib_l - s.post_ib_l).clip(lower=0) / s.ib_range_raw
    s["close_vs_ib"] = np.select([s.c > s.ib_h, s.c < s.ib_l], ["above", "below"], "inside")
    s["held"] = np.where(s.first_break == "up", s.c > s.ib_h, np.where(s.first_break == "down", s.c < s.ib_l, np.nan))
    s["ext_first"] = np.where(s.first_break == "up", s.ext_up, np.where(s.first_break == "down", s.ext_dn, np.nan))
    s["ext_second"] = np.where(s.first_break == "up", s.ext_dn, np.where(s.first_break == "down", s.ext_up, np.nan))
    s["ib_dir"] = np.sign(s.ib_c - s.o)
    s["first_with_ib_dir"] = np.where(s.first_break == "up", s.ib_dir > 0,
                                      np.where(s.first_break == "down", s.ib_dir < 0, np.nan))
    edges = np.nanpercentile(s.loc[s.index <= DEV_END, "ib_sig"], [100 / 3, 200 / 3])
    s["ib_size"] = pd.cut(s.ib_sig, [-np.inf, edges[0], edges[1], np.inf],
                          labels=[f"small (<{edges[0]:.2f}σ)", f"medium", f"large (>{edges[1]:.2f}σ)"])
    return s


def condition_labels(s):
    def on_off(c):
        v = pd.to_numeric(s[c].astype(object).where(s[c].notna()), errors="coerce")
        return pd.Series(np.where(v.isna(), None, np.where(v == 1, "on", "off")), index=s.index)

    out = {"all_sessions": pd.Series("all", index=s.index), "stress_count": s.stress_bucket}
    for st in ("term_inverted", "near_stress", "skew_stress", "tail_crowded", "tech_stress", "iv_high",
               "breadth_washout"):
        out[st] = on_off(f"prev_{st}")
    out["ib_size"] = s.ib_size.astype(str)
    return out


def summarise(b):
    fb = b[b.first_break.isin(["up", "down"])]
    return dict(
        n=len(b), ib_sig=b.ib_sig.mean(), ib_pct=(b.ib_range_raw / b.o).mean() * 100,
        ib_share=b.ib_share.mean() * 100,
        any_break=(b.first_break != "none").mean() * 100,
        first_up=(b.first_break == "up").mean() * 100, first_down=(b.first_break == "down").mean() * 100,
        both_sides=b.second_side.mean() * 100,
        second_side_given_break=fb.second_side.mean() * 100,
        held=fb.held.astype(float).mean() * 100,
        first_with_ib_dir=fb.first_with_ib_dir.astype(float).mean() * 100,
        first_break_min_median=fb.first_break_min.median(),
        ext_first_median=fb.ext_first.median(),
        ext_first_ge1=(fb.ext_first >= 1).mean() * 100,
        close_above=(b.close_vs_ib == "above").mean() * 100, close_inside=(b.close_vs_ib == "inside").mean() * 100,
        close_below=(b.close_vs_ib == "below").mean() * 100,
    )


def main():
    s = build()
    labels = condition_labels(s)
    rows = []
    for name, lab in labels.items():
        for per in ("dev", "oot", "all"):
            sub = s if per == "all" else s[s.period == per]
            for val, b in sub.groupby(lab.reindex(sub.index)):
                if val in (None, "nan", "None"):
                    continue
                rows.append(dict(condition=name, value=val, period=per, **summarise(b)))
    pd.DataFrame(rows).to_csv(OUT / "ib_by_condition.csv", index=False, float_format="%.3f")

    # extension ladder: P(first-broken side extends >= k x IB), calm vs stressed
    s["regime"] = np.where(s.prev_stress_count >= 2, "stressed (2+ flags)",
                           np.where(s.prev_stress_count.notna(), "calm (0-1 flags)", None))
    rows = []
    for (reg, per), b in s[s.regime.notna()].groupby(["regime", "period"]):
        fb = b[b.first_break.isin(["up", "down"])]
        for k in EXT_LEVELS:
            rows.append(dict(regime=reg, period=per, k=k, n=len(fb), first_side=(fb.ext_first >= k).mean() * 100,
                             second_side=(fb.ext_second >= k).mean() * 100))
    pd.DataFrame(rows).to_csv(OUT / "ib_extensions.csv", index=False, float_format="%.3f")

    # IB size x regime
    rows = []
    for (reg, size), b in s[s.regime.notna()].groupby(["regime", "ib_size"], observed=True):
        rows.append(dict(regime=reg, ib_size=size, **summarise(b)))
    pd.DataFrame(rows).to_csv(OUT / "ib_by_size.csv", index=False, float_format="%.3f")

    # timing of the first break (30-minute buckets after 10:30)
    rows = []
    fbm = s[s.first_break.isin(["up", "down"]) & s.regime.notna()]
    lab = [f"{(630 + 30 * i) // 60:02d}:{(630 + 30 * i) % 60:02d}" for i in range(11)]
    for reg, b in fbm.groupby("regime"):
        bk = ((b.first_break_min - 60) // 30).clip(upper=10).astype(int)
        for i, v in (bk.value_counts(normalize=True).reindex(range(11), fill_value=0) * 100).items():
            held = b.loc[bk == i, "held"].astype(float).mean() * 100
            rows.append(dict(regime=reg, bucket=lab[i], pct=v, held=held, n=int((bk == i).sum())))
    pd.DataFrame(rows).to_csv(OUT / "ib_break_times.csv", index=False, float_format="%.3f")
    s.to_parquet(OUT / "ib_sessions.parquet")
    print("wrote ib_by_condition.csv, ib_extensions.csv, ib_by_size.csv, ib_break_times.csv, ib_sessions.parquet")


if __name__ == "__main__":
    main()
