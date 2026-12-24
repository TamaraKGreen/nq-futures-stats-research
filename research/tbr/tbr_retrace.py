"""
How far beyond a one-hour range does price run after the break, and how deep back into the range does it get?

For every one-hour window starting
    London band    00:00 .. 03:30 every 5 minutes, plus 01:12
    New York band  06:00 .. 10:30 every 5 minutes, plus 08:12
on NQ 1-min (15-year dataset), after the window ends and within the horizon (+168 min after the window ends, and to
16:00 as a second horizon; windows whose horizon would pass 17:00 are cut at 17:00):

    break       first bar with high > range high or low < range low (a bar taking both sides is dropped)
    depth d     how far back into the range price trades after the break, as a share of the range measured from the
                broken edge: 0% = back at the edge, 25 / 50 / 75%, 100% = the opposite end.
                Counted from the bar after the break bar.
    extension   how far price ran beyond the broken edge, in range widths (R), from the break bar up to the bar before
                it first reached depth d (or to the horizon if it never did)
    P(d)        share of breaks that reach depth d before the horizon
    ext q       median / 80th / 90th percentile extension before reaching d, among breaks that reached d
    P(d | x)    once price has extended x R beyond the edge (x = 0.25, 0.5, 1.0, 1.5), the share that then reach depth
                d before the horizon (counted from the bar after the one that reached x)

Periods: dev 2010-06 -> 2022, holdout 2023 -> 2025-07-09, OOT 2025-07-10 -> 2026-11-24.
Run:  python3 research/tbr/tbr_retrace.py     writes tbr_retrace.csv (per window, period) and tbr_retrace.json (blocks)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.tbr.tbr_windows import period
from research.tbr.tbr_placebo import load_days

OUT = Path(__file__).resolve().parent
STARTS = {"London": sorted(set(range(0, 211, 5)) | {72}), "New York": sorted(set(range(360, 631, 5)) | {492})}
DEPTH = [0.0, 0.25, 0.5, 0.75, 1.0]
EXT = [0.25, 0.5, 1.0, 1.5]
HZ = {"h168": lambda b: min(b + 168, 17 * 60), "to1600": lambda b: 16 * 60}
BLOCKS = {"London 00:00-01:55": ("London", 0, 115), "London 02:00-03:30": ("London", 120, 210),
          "NY 06:00-07:55": ("New York", 360, 475), "NY 08:00-08:55": ("New York", 480, 535),
          "NY 09:00-10:30 (holds the open)": ("New York", 540, 630)}


def first(mask):
    k = np.flatnonzero(mask)
    return k[0] if len(k) else -1


def one(m, h, l, a, end):
    b = a + 60
    w = (m >= a) & (m < b)
    if w.sum() < 50 or end <= b:
        return None
    rh, rl = h[w].max(), l[w].min()
    R = rh - rl
    if R <= 0:
        return None
    idx = np.flatnonzero((m >= b) & (m < end))
    if len(idx) < 0.8 * (end - b):
        return None
    hh, ll = h[idx], l[idx]
    up, dn = hh > rh, ll < rl
    i = first(up | dn)
    if i < 0:
        return {"brk": 0}
    if up[i] and dn[i]:
        return None
    if up[i]:
        ext = (hh[i:] - rh) / R              # beyond the broken edge, per bar from the break bar
        dep = (rh - ll[i:]) / R              # how far back into the range
    else:
        ext = (rl - ll[i:]) / R
        dep = (hh[i:] - rl) / R
    run = np.maximum.accumulate(np.maximum(ext, 0))
    r = {"brk": 1, "R": R}
    for d in DEPTH:
        j = first(dep[1:] >= d)                # bar after the break bar onward
        j = j + 1 if j >= 0 else -1
        r[f"hit{d}"] = int(j >= 0)
        r[f"ext{d}"] = run[j - 1] if j >= 0 else run[-1]
    for x in EXT:
        k = first(run >= x)
        r[f"x{x}"] = int(k >= 0)
        for d in DEPTH:
            r[f"x{x}_d{d}"] = int(k >= 0 and (dep[k + 1:] >= d).any()) if k >= 0 else np.nan
    return r


def summarise(g):
    b = g[g.brk == 1]
    s = {"days": int(len(g)), "breaks": int(len(b)), "break_pct": round(len(b) / len(g) * 100, 1),
         "range_pts_median": round(float(b.R.median()), 1)}
    for d in DEPTH:
        hit = b[b[f"hit{d}"] == 1]
        s[f"P{int(d*100)}"] = round(hit.shape[0] / len(b) * 100, 1)
        s[f"ext{int(d*100)}_q"] = [round(v, 2) for v in hit[f"ext{d}"].quantile([.5, .8, .9]).tolist()]
    s["ext_if_never_back_q"] = [round(v, 2) for v in b[b["hit0.0"] == 0]["ext0.0"].quantile([.5, .8, .9]).tolist()] \
        if (b["hit0.0"] == 0).sum() >= 20 else None
    for x in EXT:
        X = b[b[f"x{x}"] == 1]
        s[f"reach_x{x}"] = round(len(X) / len(b) * 100, 1)
        for d in DEPTH:
            s[f"P{int(d*100)}|x{x}"] = round(X[f"x{x}_d{d}"].mean() * 100, 1) if len(X) >= 20 else None
    return s


if __name__ == "__main__":
    days = load_days()
    rows = []
    for band, starts in STARTS.items():
        for a in starts:
            for hz, f in HZ.items():
                end = f(a + 60)
                for date, (m, h, l) in days.items():
                    r = one(m, h, l, a, end)
                    if r is None:
                        continue
                    r.update(band=band, start=a, horizon=hz, date=date)
                    rows.append(r)
        print(band, "done", file=sys.stderr)
    df = pd.DataFrame(rows)
    df["period"] = df.date.map(period)
    per = []
    for (band, a, hz, p), g in df.groupby(["band", "start", "horizon", "period"]):
        per.append(dict(band=band, start=f"{a // 60:02d}:{a % 60:02d}", horizon=hz, period=p, **summarise(g)))
    pd.DataFrame(per).to_csv(OUT / "tbr_retrace.csv", index=False)
    S = {}
    groups = dict(BLOCKS)
    groups["All London ranges"] = ("London", 0, 210)
    groups["All NY ranges"] = ("New York", 360, 630)
    groups["London 01:12"] = ("London", 72, 72)
    groups["NY 08:12"] = ("New York", 492, 492)
    for name, (band, lo, hi) in groups.items():
        for hz in HZ:
            for p in ("dev", "hold", "oot"):
                g = df[(df.band == band) & df.start.between(lo, hi) & (df.horizon == hz) & (df.period == p)]
                if lo != hi:
                    g = g[(g.start % 5 == 0)]
                S.setdefault(name, {}).setdefault(hz, {})[p] = summarise(g)
    (OUT / "tbr_retrace.json").write_text(json.dumps(S, indent=1))
    for name, H in S.items():
        for hz, P in H.items():
            print(f"\n== {name}  [{hz}]")
            for p, s in P.items():
                print(f"{p:4s} breaks {s['breaks']:6d} ({s['break_pct']}%) R~{s['range_pts_median']} | "
                      + " ".join(f"{k}:{s[f'P{k}']}" for k in (0, 25, 50, 75, 100))
                      + " | ext before 50%: " + str(s["ext50_q"]) + " before 100%: " + str(s["ext100_q"])
                      + " | never back: " + str(s["ext_if_never_back_q"]))
                for x in EXT:
                    print(f"      once {x}R beyond ({s[f'reach_x{x}']}% get there): "
                          + " ".join(f"{k}:{s[f'P{k}|x{x}']}" for k in (0, 25, 50, 75, 100)))
