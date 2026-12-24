"""
Time Based Ranges (TBR Academy's free-course outline) tested on NQ against a random walk.

Setup as the course page describes it (New York time):
    1  Mark   the high / low of a fixed one-hour window: London 01:12-02:12, New York 08:12-09:12
              (1-min bars stamped 01:12 .. 02:11, and 08:12 .. 09:11)
    2  Wait   for price to take one side of the range (first bar after the window with high > range high or
              low < range low; a bar taking both sides at once is dropped as ambiguous)
    3  Plan   it trades to the opposite end of the range

Measured
    break     share of days the range is taken on either side before the horizon
    traverse  given a break, share of days price then trades to the opposite end before the horizon (from the bar after
              the break bar)
    RW        direction-free benchmark for the traverse, from the same break point and over the same remaining time:
              the share of days price instead reached one range-width BEYOND the broken side (continuation by the same
              distance). Under a driftless random walk the two are equally likely, so  edge = traverse - continuation.
              A plain random walk with the same volatility and time left gives the same traverse odds as the
              continuation; traverse above it = price really does come back through the range.
    first     which came first after the break: opposite end (traverse) or one range beyond (continuation).
              Under a random walk 50 / 50 among days where one of them happened.
    re-entry  given a break, share of days price comes back inside the range (crosses the broken edge again)
    excursion how far price ran beyond the broken edge before the traverse, in range widths (stop sizing)
Horizons   London: to 05:00 and to 08:12 (start of the New York window). New York: to 12:00 and to 16:00.
Split      by window size: range / median of the same window's prior 20 ranges, cut into dev thirds.
Periods    dev 2010-06 -> 2022 (anything chosen is chosen here), holdout 2023 -> 2025-07-09,
           OOT 2025-07-10 -> 2026-11-24 (looked at once). CIs: 95% block bootstrap over days (20-day blocks).
Data       NQ 1-min, 15-year dataset (raw front month; everything here is inside one trading day). Days with fewer
           than 50 bars in the window or a gap in the horizon are dropped.

Run:  python3 research/tbr/tbr_windows.py     writes research/tbr/tbr_stats.json and tbr_rows.csv.gz
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.scripts.build_15y import load_15y

OUT = Path(__file__).resolve().parent
WIN = {"London": (1 * 60 + 12, 2 * 60 + 12, [("05:00", 5 * 60), ("08:12", 8 * 60 + 12)]),
       "New York": (8 * 60 + 12, 9 * 60 + 12, [("12:00", 12 * 60), ("16:00", 16 * 60)])}
HOLD = pd.Timestamp("2023-01-01")
OOT = pd.Timestamp("2025-07-10")
rng_ = np.random.default_rng(7)


def period(dt):
    return "dev" if dt < HOLD else ("hold" if dt < OOT else "oot")


def day_rows(m, h, l, date, name, a, b, hz):
    w = (m >= a) & (m < b)
    if w.sum() < 50:
        return None
    rh, rl = h[w].max(), l[w].min()
    R = rh - rl
    if R <= 0:
        return None
    out = dict(date=date, window=name, rh=rh, rl=rl, R=R, mid=(rh + rl) / 2)
    for lab, end in hz:
        after = (m >= b) & (m < end)
        idx = np.flatnonzero(after)
        if len(idx) < 0.8 * (end - b):          # gap / half day
            out[f"ok_{lab}"] = False
            continue
        out[f"ok_{lab}"] = True
        hh, ll = h[idx], l[idx]
        up = hh > rh
        dn = ll < rl
        brk = np.flatnonzero(up | dn)
        if len(brk) == 0:
            out[f"brk_{lab}"] = 0
            continue
        i = brk[0]
        if up[i] and dn[i]:
            out[f"brk_{lab}"] = np.nan        # both sides in one bar: ambiguous
            continue
        side = 1 if up[i] else -1
        out[f"brk_{lab}"] = 1
        out[f"side_{lab}"] = side
        out[f"brk_min_{lab}"] = int(m[idx[i]] - b)
        rest_h, rest_l = hh[i + 1:], ll[i + 1:]
        if side == 1:
            trav = np.flatnonzero(rest_l <= rl)
            cont = np.flatnonzero(rest_h >= rh + R)
            reent = np.flatnonzero(rest_l < rh)
        else:
            trav = np.flatnonzero(rest_h >= rh)
            cont = np.flatnonzero(rest_l <= rl - R)
            reent = np.flatnonzero(rest_h > rl)
        t = trav[0] if len(trav) else -1
        c = cont[0] if len(cont) else -1
        out[f"trav_{lab}"] = int(t >= 0)
        out[f"cont_{lab}"] = int(c >= 0)
        out[f"reent_{lab}"] = int(len(reent) > 0)
        if t >= 0 or c >= 0:
            if t >= 0 and c >= 0 and t == c:
                out[f"first_{lab}"] = np.nan
            else:
                out[f"first_{lab}"] = int(t >= 0 and (c < 0 or t < c))   # 1 = traverse first
        # excursion beyond the broken edge before the traverse (or to the horizon), in range widths
        hi_side = max(0.0, (max(hh[i], rest_h[:t].max()) if t > 0 else hh[i]) - rh) if side == 1 else \
            max(0.0, rl - (min(ll[i], rest_l[:t].min()) if t > 0 else ll[i]))
        out[f"exc_{lab}"] = (hi_side / R) if t >= 0 else np.nan
        out[f"exc_all_{lab}"] = (max(0.0, (hh[i:].max() - rh) if side == 1 else (rl - ll[i:].min()))) / R
    return out


def build():
    d = load_15y("nq")
    naive = d.ts.dt.tz_localize(None)
    d["date"] = naive.dt.normalize()
    d["m"] = naive.dt.hour * 60 + naive.dt.minute
    rows = []
    for date, g in d.groupby("date", sort=True):
        if date.weekday() >= 5:
            continue
        m, h, l = g.m.to_numpy(), g.high.to_numpy(), g.low.to_numpy()
        for name, (a, b, hz) in WIN.items():
            r = day_rows(m, h, l, date, name, a, b, hz)
            if r:
                rows.append(r)
    df = pd.DataFrame(rows)
    df["period"] = df.date.map(period)
    # window size vs its own prior 20 ranges, thirds cut on dev
    df["rel"] = np.nan
    for name in WIN:
        s = df.window == name
        med = df.loc[s, "R"].rolling(20, min_periods=15).median().shift(1)
        df.loc[s, "rel"] = df.loc[s, "R"] / med
    for name in WIN:
        s = df.window == name
        q = df.loc[s & (df.period == "dev"), "rel"].quantile([1 / 3, 2 / 3]).to_numpy()
        df.loc[s, "size"] = pd.cut(df.loc[s, "rel"], [-np.inf, q[0], q[1], np.inf], labels=["small", "normal", "big"])
    return df


def boot_ci(x, dates, n=2000, block=20):
    """95% block bootstrap of the mean of x (days in date order)"""
    x = np.asarray(x, float)
    k = len(x)
    if k < 30:
        return [np.nan, np.nan]
    nb = int(np.ceil(k / block))
    starts = rng_.integers(0, max(1, k - block), size=(n, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :k]
    means = x[idx].mean(1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def stats(sub, lab):
    ok = sub[sub[f"ok_{lab}"] == True]
    b = ok[f"brk_{lab}"].dropna()
    brk = ok[ok[f"brk_{lab}"] == 1]
    out = {"days": int(len(ok)), "break": round(float(b.mean()) * 100, 1) if len(b) else None, "breaks": int(len(brk))}
    if len(brk) == 0:
        return out
    t, c = brk[f"trav_{lab}"].astype(float), brk[f"cont_{lab}"].astype(float)
    diff = (t - c).to_numpy()
    f = brk[f"first_{lab}"].dropna()
    ci = boot_ci(diff, brk.date)
    out.update(traverse=round(t.mean() * 100, 1), rw_continuation=round(c.mean() * 100, 1),
               edge_pts=round(diff.mean() * 100, 1), edge_ci=[round(v * 100, 1) for v in ci],
               traverse_first=round(f.mean() * 100, 1) if len(f) else None, first_n=int(len(f)),
               reentry=round(brk[f"reent_{lab}"].mean() * 100, 1),
               exc_q=[round(v, 2) for v in brk[f"exc_{lab}"].dropna().quantile([0.5, 0.8, 0.9]).tolist()] if brk[f"exc_{lab}"].notna().any() else None,
               break_min_median=float(brk[f"brk_min_{lab}"].median()),
               up_breaks=round((brk[f"side_{lab}"] == 1).mean() * 100, 1),
               traverse_after_up=round(brk[brk[f"side_{lab}"] == 1][f"trav_{lab}"].mean() * 100, 1),
               traverse_after_down=round(brk[brk[f"side_{lab}"] == -1][f"trav_{lab}"].mean() * 100, 1),
               cont_after_up=round(brk[brk[f"side_{lab}"] == 1][f"cont_{lab}"].mean() * 100, 1),
               cont_after_down=round(brk[brk[f"side_{lab}"] == -1][f"cont_{lab}"].mean() * 100, 1))
    return out


def summarise(df):
    S = {"definition": __doc__.strip(), "windows": {}}
    for name, (_, _, hz) in WIN.items():
        W = df[df.window == name]
        S["windows"][name] = {}
        for lab, _ in hz:
            S["windows"][name][lab] = {}
            for per in ("dev", "hold", "oot"):
                P = W[W.period == per]
                blk = {"all": stats(P, lab)}
                for sz in ("small", "normal", "big"):
                    blk[sz] = stats(P[P["size"] == sz], lab)
                S["windows"][name][lab][per] = blk
    return S


if __name__ == "__main__":
    df = build()
    df.to_csv(OUT / "tbr_rows.csv.gz", index=False)
    S = summarise(df)
    (OUT / "tbr_stats.json").write_text(json.dumps(S, indent=1, default=str))
    for name, H in S["windows"].items():
        for lab, P in H.items():
            print(f"\n===== {name} window, to {lab}")
            print(f"{'period':5s} {'size':7s} {'days':>5s} {'break%':>7s} {'trav%':>6s} {'cont%':>6s} {'edge':>6s} {'CI':>14s} "
                  f"{'tFirst%':>7s} {'reent%':>6s} {'exc q50/80/90':>16s} {'up%':>5s} {'tr|up':>6s} {'tr|dn':>6s} {'co|up':>6s} {'co|dn':>6s}")
            for per, blk in P.items():
                for sz, r in blk.items():
                    if "traverse" not in r:
                        continue
                    print(f"{per:5s} {sz:7s} {r['days']:5d} {r['break']:7.1f} {r['traverse']:6.1f} {r['rw_continuation']:6.1f} "
                          f"{r['edge_pts']:6.1f} {str(r['edge_ci']):>14s} {str(r['traverse_first']):>7s} {r['reentry']:6.1f} "
                          f"{str(r['exc_q']):>16s} {r['up_breaks']:5.1f} {r['traverse_after_up']:6.1f} {r['traverse_after_down']:6.1f} "
                          f"{r['cont_after_up']:6.1f} {r['cont_after_down']:6.1f}")
