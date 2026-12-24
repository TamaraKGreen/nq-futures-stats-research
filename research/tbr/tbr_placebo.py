"""
Placebo-window test for the TBR windows: is a one-hour range that starts at 01:12 (London) or 08:12 (New York) any
different from a one-hour range that starts at another time?

Same measurement as tbr_windows.py (break of the range, then traverse to the opposite end vs continuation one range
beyond the broken side), run for every one-hour window starting
    London band    00:00 .. 03:30 every 5 minutes, plus every minute 01:00 .. 01:30
    New York band  06:00 .. 10:30 every 5 minutes, plus every minute 08:00 .. 08:30
and given the same time after the window ends: +168 min (= the 05:00 / 12:00 horizons of the real windows) and
+408 min (= NY's 16:00 horizon; only for windows whose +408 min ends by 17:00).
Each band is compared on the same days: a day counts only if every window in the band has full data that day
(per horizon), so differences are not about which days were included.
The real window's percentile among its band is the test: a timing edge would put it near the top for traverse %
and for edge (traverse - continuation), in dev, the holdout and OOT.

Run:  python3 research/tbr/tbr_placebo.py      writes research/tbr/tbr_placebo.json and tbr_placebo.csv
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.tbr.tbr_windows import day_rows, period

OUT = Path(__file__).resolve().parent
DATA = ROOT / "research" / "data" / "futures_1min_15y.parquet"
BANDS = {"London": (sorted(set(range(0, 3 * 60 + 31, 5)) | set(range(60, 91))), 72),
         "New York": (sorted(set(range(6 * 60, 10 * 60 + 31, 5)) | set(range(8 * 60, 8 * 60 + 31))), 8 * 60 + 12)}
HZ = [("h168", 168), ("h408", 408)]


def load_days():
    d = pd.read_parquet(DATA, columns=["symbol", "ts", "high", "low"])
    d = d[d.symbol == "nq"]
    naive = d.ts.dt.tz_localize(None)
    d = d.assign(date=naive.dt.normalize(), m=naive.dt.hour * 60 + naive.dt.minute)
    days = {}
    for date, g in d.groupby("date", sort=True):
        if date.weekday() < 5:
            days[date] = (g.m.to_numpy(), g.high.to_numpy(), g.low.to_numpy())
    return days


def run():
    days = load_days()
    rows = []
    for band, (starts, real) in BANDS.items():
        for a in starts:
            b = a + 60
            hz = [(lab, b + k) for lab, k in HZ if b + k <= 17 * 60]
            for date, (m, h, l) in days.items():
                r = day_rows(m, h, l, date, band, a, b, hz)
                if r is None:
                    continue
                r["start"] = a
                rows.append(r)
        print(f"{band}: {len(starts)} windows done", file=sys.stderr)
    df = pd.DataFrame(rows)
    df["period"] = df.date.map(period)
    return df


def table(df):
    out = []
    for band, (starts, real) in BANDS.items():
        B = df[df.window == band]
        for lab, _ in HZ:
            col = f"ok_{lab}"
            if col not in B:
                continue
            V = B[B[col] == True]
            have = V.groupby("start").date.apply(set)
            if len(have) < 2:
                continue
            common = set.intersection(*have.tolist())
            V = V[V.date.isin(common) & (V[f"brk_{lab}"] == 1)]
            for (per, a), g in V.groupby(["period", "start"]):
                t, c = g[f"trav_{lab}"].mean() * 100, g[f"cont_{lab}"].mean() * 100
                out.append(dict(band=band, horizon=lab, period=per, start=a, real=a == real, n=len(g), traverse=t,
                                continuation=c, edge=t - c, first=g[f"first_{lab}"].mean() * 100,
                                range_pts=g.R.median()))
    return pd.DataFrame(out)


def hm(a):
    return f"{a // 60:02d}:{a % 60:02d}"


if __name__ == "__main__":
    df = run()
    T = table(df)
    T.to_csv(OUT / "tbr_placebo.csv", index=False)
    S = {}
    for (band, lab, per), g in T.groupby(["band", "horizon", "period"]):
        r = g[g.real]
        if r.empty:
            continue
        r = r.iloc[0]
        five = g[g.start % 5 == 0]
        S.setdefault(band, {}).setdefault(lab, {})[per] = dict(
            n=int(r.n), windows=int(len(g)),
            traverse=round(r.traverse, 1), traverse_pctile=round((g.traverse < r.traverse).mean() * 100, 1),
            band_traverse=[round(g.traverse.min(), 1), round(g.traverse.median(), 1), round(g.traverse.max(), 1)],
            edge=round(r.edge, 1), edge_pctile=round((g.edge < r.edge).mean() * 100, 1),
            band_edge=[round(g.edge.min(), 1), round(g.edge.median(), 1), round(g.edge.max(), 1)],
            first=round(r["first"], 1), band_first_median=round(g["first"].median(), 1),
            best_edge_starts=[hm(int(x)) for x in g.sort_values("edge", ascending=False).start.head(5)],
            five_min_edge_median=round(five.edge.median(), 1))
    (OUT / "tbr_placebo.json").write_text(json.dumps(S, indent=1))
    for band, H in S.items():
        for lab, P in H.items():
            print(f"\n== {band} band, window end {lab.replace('h', '+')} min")
            for per, r in P.items():
                print(f"{per:4s} n {r['n']:4d} | traverse {r['traverse']:5.1f}% (pctile {r['traverse_pctile']:5.1f}, band {r['band_traverse']}) | "
                      f"edge {r['edge']:5.1f} (pctile {r['edge_pctile']:5.1f}, band {r['band_edge']}) | first {r['first']:5.1f} vs band {r['band_first_median']} | top edge starts {r['best_edge_starts']}")
