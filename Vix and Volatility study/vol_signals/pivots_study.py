"""Volatility Adjusted Pivots: which pivot type holds best, and does the volatility adjustment help?

    python "Vix and Volatility study/vol_signals/pivots_study.py"

Same rules as the TradingView indicator (futures day 18:00-17:00, levels from the prior day's H / L / C / O):
  touch = the day's high (level above the open) or low (level below the open) reached the level
  hold  = touched, and the day closed back on the open's side of it
Adjustment: ratio = log(prior H / prior L) / implied move (VXN on NQ, VIX on ES; vol / 100 / sqrt(252));
  typical = geometric mean of the ratio over all EARLIER days; scale m = clamp((typical / ratio) ^ s, 0.5, 2) around each
  type's centre, for strengths s = 0 (raw), 0.25, 0.5, 0.75, 1.
Baseline: a level's hold rate depends on how far it sits from the open. Placebo levels are placed at every distance
  (0.025 to 3 implied moves, both sides) and their hold rate by distance gives the EXPECTED hold rate for a level at
  that distance. Excess hold = actual - expected: the part a pivot type adds beyond "a level that far away".
Regime: stress count (six warning lights) >= 2 = stressed (available from mid-2014).
dev = through 2022, oot = 2023 on.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY))
from vol_signals.signals import load_features  # noqa: E402
from vol_signals.study import DEV_END  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
TYPES = ["Floor", "Fibonacci", "Camarilla", "Woodie", "DeMark", "Implied move"]
NAMES = ["S4", "S3", "S2", "S1", "PP", "R1", "R2", "R3", "R4"]
STRENGTHS = [0.0, 0.25, 0.5, 0.75, 1.0]
GRID = np.round(np.arange(0.025, 3.0001, 0.025), 3)


def levels(t, H, L, C, O, Ot, sig):
    n = len(H)
    lv = np.full((n, 9), np.nan)
    R = H - L
    if t == "Floor":
        pp = (H + L + C) / 3
        ctr = pp
        lv[:, 4] = pp
        lv[:, 5], lv[:, 3] = 2 * pp - L, 2 * pp - H
        lv[:, 6], lv[:, 2] = pp + R, pp - R
        lv[:, 7], lv[:, 1] = H + 2 * (pp - L), L - 2 * (H - pp)
        lv[:, 8], lv[:, 0] = 3 * pp + (H - 3 * L), 3 * pp - (3 * H - L)
    elif t == "Fibonacci":
        pp = (H + L + C) / 3
        ctr = pp
        lv[:, 4] = pp
        for j, k in ((5, 0.382), (6, 0.618), (7, 1.0)):
            lv[:, j], lv[:, 8 - j] = pp + k * R, pp - k * R
    elif t == "Camarilla":
        ctr = C
        lv[:, 4] = (H + L + C) / 3
        for j, k in ((5, 1.1 / 12), (6, 1.1 / 6), (7, 1.1 / 4), (8, 1.1 / 2)):
            lv[:, j], lv[:, 8 - j] = C + k * R, C - k * R
    elif t == "Woodie":
        pp = (H + L + 2 * Ot) / 4
        ctr = pp
        lv[:, 4] = pp
        lv[:, 5], lv[:, 3] = 2 * pp - L, 2 * pp - H
        lv[:, 6], lv[:, 2] = pp + R, pp - R
        lv[:, 7], lv[:, 1] = H + 2 * (pp - L), L - 2 * (H - pp)
    elif t == "DeMark":
        X = np.where(C < O, H + 2 * L + C, np.where(C > O, 2 * H + L + C, H + L + 2 * C))
        ctr = X / 4
        lv[:, 4] = X / 4
        lv[:, 5], lv[:, 3] = X / 2 - L, X / 2 - H
    else:
        ctr = C
        lv[:, 4] = C
        for j, k in ((0, 2.0), (1, 1.5), (2, 1.0), (3, 0.5)):
            lv[:, j] = C * np.exp(-k * sig)
            lv[:, 8 - j] = C * np.exp(k * sig)
    return lv, ctr


def touch_hold(x, Ot, Ht, Lt, Ct):
    above = x >= Ot[:, None]
    touched = np.where(above, Ht[:, None] >= x, Lt[:, None] <= x)
    held = touched & np.where(above, Ct[:, None] < x, Ct[:, None] > x)
    valid = ~np.isnan(x)
    return touched & valid, held & valid, valid


def load(sym):
    fut = pd.read_parquet(STUDY / "vol_signals" / "daily_futures.parquet")
    d = fut[fut.symbol == sym].set_index("date").sort_index()
    f = load_features()
    vol = (f.VXN if sym == "nq" else f.VIX).reindex(d.index).ffill(limit=3)
    vol = vol.shift(1)  # as of the prior completed close
    stress = f.stress_count.reindex(d.index).shift(1)
    df = pd.DataFrame({"Ot": d.open, "Ht": d.high, "Lt": d.low, "Ct": d.close,
                       "O": d.open.shift(1), "H": d.high.shift(1), "L": d.low.shift(1), "C": d.close.shift(1),
                       "sig": vol / 100 / np.sqrt(252), "stress": stress}).dropna(subset=["O", "H", "L", "C", "sig"])
    df["ratio"] = np.log(df.H / df.L) / df.sig
    lr = np.log(df.ratio.clip(lower=1e-6))
    df["typ"] = np.exp(lr.expanding().mean().shift(1))
    df["regime"] = np.where(df.stress.isna(), "n/a", np.where(df.stress >= 2, "stressed", "calm"))
    df["period"] = np.where(df.index <= DEV_END, "dev", "oot")
    return df.iloc[20:]


def placebo_baseline(df):
    """Hold rate by signed distance (implied-move units), per period x regime group."""
    Ot, Ht, Lt, Ct, sig = (df[c].to_numpy() for c in ("Ot", "Ht", "Lt", "Ct", "sig"))
    g = np.concatenate([-GRID[::-1], GRID])
    x = Ot[:, None] * np.exp(g[None, :] * sig[:, None])
    t, h, _ = touch_hold(x, Ot, Ht, Lt, Ct)
    base = {}
    for per in ("dev", "oot", "all"):
        for reg in ("calm", "stressed", "all"):
            m = np.ones(len(df), bool)
            if per != "all":
                m &= df.period.to_numpy() == per
            if reg != "all":
                m &= df.regime.to_numpy() == reg
            tt, hh = t[m].sum(axis=0), h[m].sum(axis=0)
            base[(per, reg)] = (g, np.where(tt > 0, hh / np.maximum(tt, 1), np.nan), tt)
    return base


def expected_hold(base, dist):
    g, rate, _ = base
    idx = np.clip(np.searchsorted(g, dist), 0, len(g) - 1)
    return rate[idx]


def run(sym):
    df = load(sym)
    base = placebo_baseline(df)
    Ot, Ht, Lt, Ct, sig = (df[c].to_numpy() for c in ("Ot", "Ht", "Lt", "Ct", "sig"))
    rows = []
    for typ in TYPES:
        raw, ctr = levels(typ, df.H.to_numpy(), df.L.to_numpy(), df.C.to_numpy(), df.O.to_numpy(), Ot, sig)
        for s in STRENGTHS:
            if typ == "Implied move" and s > 0:
                continue
            m = np.clip((df.typ / df.ratio) ** s, 0.5, 2.0).to_numpy()
            x = ctr[:, None] + m[:, None] * (raw - ctr[:, None])
            dist = np.log(x / Ot[:, None]) / sig[:, None]
            t, h, v = touch_hold(x, Ot, Ht, Lt, Ct)
            for per in ("dev", "oot", "all"):
                for reg in ("calm", "stressed", "all"):
                    mask = np.ones(len(df), bool)
                    if per != "all":
                        mask &= df.period.to_numpy() == per
                    if reg != "all":
                        mask &= df.regime.to_numpy() == reg
                    if mask.sum() < 50:
                        continue
                    b = base[(per, reg)]
                    for j in range(9):
                        vv = v[mask, j]
                        if vv.sum() == 0:
                            continue
                        tj, hj = t[mask, j], h[mask, j]
                        nt = tj.sum()
                        exp = expected_hold(b, dist[mask, j][tj]) if nt else np.array([])
                        hr = hj.sum() / nt if nt else np.nan
                        eh = np.nanmean(exp) if nt else np.nan
                        se = np.sqrt(eh * (1 - eh) / nt) if nt else np.nan
                        rows.append(dict(symbol=sym, type=typ, strength=s, period=per, regime=reg, level=NAMES[j],
                                         days=int(vv.sum()), touch=tj.sum() / vv.sum(), touches=int(nt), hold=hr,
                                         exp_hold=eh, excess=hr - eh, z=(hr - eh) / se if nt else np.nan,
                                         med_dist=np.nanmedian(np.abs(dist[mask, j][vv]))))
    return pd.DataFrame(rows)


def summarise(r):
    """Touch-weighted excess hold per type x strength (all levels except PP), and the calm-vs-stressed touch gap."""
    lv = r[r.level != "PP"]
    g = lv.groupby(["symbol", "type", "strength", "period", "regime"]).apply(
        lambda x: pd.Series(dict(touches=x.touches.sum(), hold=(x.hold * x.touches).sum() / x.touches.sum(),
                                 exp_hold=(x.exp_hold * x.touches).sum() / x.touches.sum(),
                                 excess=(x.excess * x.touches).sum() / x.touches.sum())), include_groups=False).reset_index()
    t = lv[lv.period == "all"].pivot_table(index=["symbol", "type", "strength", "level"], columns="regime", values="touch").reset_index()
    t["touch_gap"] = (t.stressed - t.calm).abs()
    gap = t.groupby(["symbol", "type", "strength"]).touch_gap.mean().reset_index()
    return g, gap


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = pd.concat([run("nq"), run("es")])
    r.to_csv(OUT / "pivots_levels.csv", index=False, float_format="%.4f")
    g, gap = summarise(r)
    g.to_csv(OUT / "pivots_summary.csv", index=False, float_format="%.4f")
    gap.to_csv(OUT / "pivots_regime_gap.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 400)
    a = g[g.regime == "all"].pivot_table(index=["symbol", "type", "strength"], columns="period", values=["excess", "hold", "touches"])
    print(a.round(3).to_string())
    print(gap.pivot_table(index=["symbol", "type"], columns="strength", values="touch_gap").round(3).to_string())


if __name__ == "__main__":
    main()
