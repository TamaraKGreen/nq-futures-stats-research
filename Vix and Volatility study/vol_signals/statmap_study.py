"""StatMap (volatility regime) - historical statistics for a trade plan.

    python "Vix and Volatility study/vol_signals/statmap_study.py"

Rebuilds the TradingView "StatMap - Volatility Regime" levels walk-forward on 15 years of 1-minute NQ / ES and
measures what price did with them, by VIX/VIX3M regime. Candles:
  RTH  09:30-16:00 New York        D   futures day 18:00-17:00        4H  18,22,02,06,10,14 (last one to 17:00)
Levels (as the indicator): manipulation = move against the candle's final direction from the open, distribution =
move with it; both in implied-move units (distance / open / (vol index / 100) at the candle's open; VXN for NQ, VIX for
ES); quantiles 25 / 50 / 75 of the last 250 earlier candles in the same regime (all regimes if < 30), converted back
with the current vol. Regime = VIX/VIX3M at the latest completed close before the candle opens: calm < 0.90,
normal 0.90-1.00, stressed >= 1.00. Labels follow the indicator: "75% reach" = 25th percentile, "25% reach" = 75th.
Paths use 1-minute bars, so "which level first" is exact to the minute (same-minute ties count as neither).
dev = through 2022, oot = 2023 on.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
ROOT = STUDY.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.signals import load_closes  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
NY = "America/New_York"
LOOKBACK, MIN_N, RAW_N = 250, 30, 60
REG = ["calm", "normal", "stressed"]


def index_asof():
    c = load_closes()[["VIX", "VIX3M", "VXN"]].dropna(subset=["VIX"])
    c.index = (c.index + pd.Timedelta(hours=16, minutes=15)).tz_localize(NY)
    c["ratio"] = c.VIX / c.VIX3M
    return c.sort_index()


def candles(d, kind):
    """One row per candle: open time, O/H/L/C and the 1-minute path (start / end row in d)."""
    ts = d.ts
    mins = ts.dt.hour * 60 + ts.dt.minute
    if kind == "RTH":
        m = (mins >= 570) & (mins < 960)
        key = d.sess.where(m)
    elif kind == "D":
        key = d.sess
    else:  # 4H blocks anchored at 18:00
        shifted = (mins - 1080) % 1440
        key = d.sess.astype(str) + "_" + (shifted // 240).astype(str)
    g = d.assign(key=key).dropna(subset=["key"]).reset_index()
    agg = g.groupby("key", sort=False).agg(t0=("ts", "first"), i0=("index", "first"), i1=("index", "last"),
                                           O=("open", "first"), H=("high", "max"), L=("low", "min"), C=("close", "last"),
                                           n=("open", "size"))
    agg = agg[agg.n >= (300 if kind != "4H" else 120)].sort_values("t0").reset_index(drop=True)
    return agg


def add_vol(c, sym, idx):
    a = pd.merge_asof(c.sort_values("t0"), idx, left_on="t0", right_index=True, direction="backward")
    a["vol"] = a.VXN if sym == "nq" else a.VIX
    a["reg"] = np.where(a.ratio.isna(), -1, np.where(a.ratio < 0.90, 0, np.where(a.ratio >= 1.0, 2, 1)))
    bull = a.C > a.O
    a["manip"] = np.where(bull, a.O - a.L, a.H - a.O)
    a["dist"] = np.where(bull, a.H - a.O, a.O - a.L)
    f = a.O * a.vol / 100
    a["mu"], a["du"] = a.manip / f, a.dist / f
    return a.dropna(subset=["vol"]).reset_index(drop=True)


def walk_levels(a):
    """Walk-forward quantile levels (points) for each candle from earlier candles only."""
    mu, du, rg = a.mu.to_numpy(), a.du.to_numpy(), a.reg.to_numpy()
    out = np.full((len(a), 6), np.nan)  # manip p25, p50, p75, dist p25, p50, p75 (implied units)
    raw = np.full((len(a), 2), np.nan)  # unadjusted medians (points), last 60 candles
    used_all = np.zeros(len(a), bool)
    for i in range(len(a)):
        if i < 60:
            continue
        prior = np.arange(i)
        same = prior[rg[:i] == rg[i]] if rg[i] >= 0 else np.array([], int)
        pick = same[-LOOKBACK:] if len(same) >= MIN_N else prior[-LOOKBACK:]
        used_all[i] = len(same) < MIN_N
        out[i, :3] = np.percentile(mu[pick], [25, 50, 75])
        out[i, 3:] = np.percentile(du[pick], [25, 50, 75])
        raw[i] = [np.median(a.manip.to_numpy()[i - RAW_N:i]), np.median(a.dist.to_numpy()[i - RAW_N:i])]
    f = (a.O * a.vol / 100).to_numpy()[:, None]
    lv = out * f
    names = ["m75", "m50", "m25", "d75", "d50", "d25"]  # by reach label (m75 = manip 75% reach)
    for k, n in enumerate(names):
        a[n] = lv[:, k]
    a["raw_m50"], a["raw_d50"] = raw[:, 0], raw[:, 1]
    a["used_all"] = used_all
    return a


def first_touch(H, L, O, up_levels, dn_levels):
    """Minute index of the first touch of each level above (by high) and below (by low) the open; inf if never."""
    ch, cl = np.maximum.accumulate(H), np.minimum.accumulate(L)
    up = np.searchsorted(ch, O + up_levels, side="left").astype(float)
    dn = np.searchsorted(-cl, -(O - dn_levels), side="left").astype(float)
    up[up >= len(H)] = np.inf
    dn[dn >= len(L)] = np.inf
    return up, dn


def _first(cond):
    i = np.argmax(cond) if len(cond) else 0
    return float(i) if len(cond) and cond[i] else np.inf


def path_stats(a, d):
    """Per candle: level touches, plus two trade plans traced minute by minute AFTER the entry.
    FADE: entry at the first manip-median touch (either side); stop = that side's manip 25%-reach level;
          targets = back to the open, and the other side's dist median.
    CONT: entry at the first dist 75%-reach touch (either side); targets = that side's dist median / dist 25%-reach;
          stop = back to the open."""
    H, L = d.high.to_numpy(), d.low.to_numpy()
    rows = []
    for r in a.itertuples():
        if np.isnan(r.m50):
            continue
        h, l, O = H[r.i0:r.i1 + 1], L[r.i0:r.i1 + 1], r.O
        rec = dict(t0=r.t0, reg=r.reg, O=O, H=r.H, L=r.L, C=r.C, used_all=r.used_all, manip=r.manip, dist=r.dist,
                   raw_m50=r.raw_m50, raw_d50=r.raw_d50, m75=r.m75, m50=r.m50, m25=r.m25, d75=r.d75, d50=r.d50, d25=r.d25)
        rec["both_m50"] = bool(h.max() >= O + r.m50 and l.min() <= O - r.m50)
        rec["any_d50"] = bool(h.max() >= O + r.d50 or l.min() <= O - r.d50)
        # FADE
        eu, ed = _first(h >= O + r.m50), _first(l <= O - r.m50)
        rec["fade"] = np.nan
        if np.isfinite(min(eu, ed)) and eu != ed:
            up = eu < ed
            e = int(min(eu, ed))
            hh, ll = h[e + 1:], l[e + 1:]
            if up:
                t_stop = _first(hh >= O + r.m25)
                t_open = _first(ll <= O)
                t_far = _first(ll <= O - r.d50)
            else:
                t_stop = _first(ll <= O - r.m25)
                t_open = _first(hh >= O)
                t_far = _first(hh >= O + r.d50)
            rec["fade"] = 1.0
            rec["fade_up"] = up
            rec["fade_open_win"] = t_open < t_stop
            rec["fade_far_win"] = t_far < t_stop
            rec["fade_stopped"] = np.isfinite(t_stop) and t_stop <= t_open
            rec["fade_final_dir_same_as_entry_side"] = (r.C > O) == up
        # CONTINUATION
        cu, cd = _first(h >= O + r.d75), _first(l <= O - r.d75)
        rec["cont"] = np.nan
        if np.isfinite(min(cu, cd)) and cu != cd:
            up = cu < cd
            e = int(min(cu, cd))
            hh, ll = h[e + 1:], l[e + 1:]
            if up:
                t_back = _first(ll <= O)
                t_t1, t_t2 = _first(hh >= O + r.d50), _first(hh >= O + r.d25)
            else:
                t_back = _first(hh >= O)
                t_t1, t_t2 = _first(ll <= O - r.d50), _first(ll <= O - r.d25)
            rec["cont"] = 1.0
            rec["cont_d50_win"] = t_t1 < t_back
            rec["cont_d25_win"] = t_t2 < t_back
            rec["cont_back_first"] = np.isfinite(t_back) and t_back < t_t1
        rows.append(rec)
    return pd.DataFrame(rows)


def summarise(p, sym, kind):
    p = p.copy()
    p["period"] = np.where(p.t0.dt.tz_localize(None) <= pd.Timestamp("2022-12-31 23:59"), "dev", "oot")
    out = []
    for per in ("dev", "oot", "all"):
        for reg in (0, 1, 2, "all"):
            q = p if per == "all" else p[p.period == per]
            q = q if reg == "all" else q[q.reg == reg]
            if len(q) < 30:
                continue
            r = dict(symbol=sym, candle=kind, period=per, regime=REG[reg] if reg != "all" else "all", n=len(q))
            for nm, col in (("m75", "manip"), ("m50", "manip"), ("m25", "manip"), ("d75", "dist"), ("d50", "dist"), ("d25", "dist")):
                r[f"cal_{nm}"] = (q[col] >= q[nm]).mean()
            r["cal_raw_m50"] = (q.manip >= q.raw_m50).mean()
            r["cal_raw_d50"] = (q.dist >= q.raw_d50).mean()
            r["med_m50_pts"], r["med_d50_pts"] = q.m50.median(), q.d50.median()
            r["med_range_pts"] = (q.H - q.L).median()
            r["both_m50"] = q.both_m50.mean()
            r["any_d50"] = q.any_d50.mean()
            f = q[q.fade == 1]
            r["fade_n"] = len(f)
            r["fade_open_win"] = f.fade_open_win.astype(float).mean()
            r["fade_far_win"] = f.fade_far_win.astype(float).mean()
            r["fade_stopped"] = f.fade_stopped.astype(float).mean()
            r["fade_first_side_is_final_dir"] = f.fade_final_dir_same_as_entry_side.astype(float).mean()
            c = q[q.cont == 1]
            r["cont_n"] = len(c)
            r["cont_d50_win"] = c.cont_d50_win.astype(float).mean()
            r["cont_d25_win"] = c.cont_d25_win.astype(float).mean()
            r["cont_back_first"] = c.cont_back_first.astype(float).mean()
            r["bull"] = (q.C > q.O).mean()
            r["close_beyond_m50"] = ((q.C - q.O).abs() >= q.m50).mean()
            r["close_beyond_d50"] = ((q.C - q.O).abs() >= q.d50).mean()
            out.append(r)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    allrows, paths = [], []
    for sym in ("nq", "es"):
        d = load_15y([sym]).sort_values("ts").reset_index(drop=True)
        for kind in ("RTH", "D", "4H"):
            print(f"{sym} {kind} ...")
            c = add_vol(candles(d, kind), sym, idx)
            c = walk_levels(c)
            p = path_stats(c, d)
            p.insert(0, "candle", kind)
            p.insert(0, "symbol", sym)
            paths.append(p)
            allrows += summarise(p, sym, kind)
    res = pd.DataFrame(allrows)
    res.to_csv(OUT / "statmap_summary.csv", index=False, float_format="%.4f")
    pd.concat(paths).to_parquet(OUT / "statmap_paths.parquet")
    pd.set_option("display.width", 260)
    pd.set_option("display.max_columns", 50)
    print(res[res.period == "all"].round(3).to_string())


if __name__ == "__main__":
    main()
