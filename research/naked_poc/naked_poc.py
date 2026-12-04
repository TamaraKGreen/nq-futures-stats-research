"""
Naked session POCs on NQ: how often a session's point of control gets revisited, how fast, and what price does at
the first touch.

Sessions   NY time: Asia 19:00-02:00, London 02:00-08:00, NY AM 08:00-12:00, NY PM 12:00-17:00 (as in the
           Session Delta / Volume Profile indicators). 17:00-19:00 belongs to no session.
Profile    1-min bars, back-adjusted for rolls. Each bar's volume is spread evenly over the 1-point rows from
           floor(low) to floor(high), as the indicator does when it has no footprint data. POC = the row with the most
           volume, priced at the row middle.
Naked      the POC has not traded since its session ended. Touch = a later bar with low <= POC <= high.
Horizons   counted in sessions, like the indicator: "next session" = until the next session ends (includes the
           17:00-19:00 gap), "next day" = within the next 4 sessions, "5 days" = within 20 sessions.
           Only POCs with that much data after them are counted.
Reaction   first touch: price came from above (prior bar's close above the POC) or below. Held = it then moved X back
           to the side it came from before moving X through. X = 0.1% and 0.2% of price. Bars that hit both in the
           same minute are dropped. Benchmark: the same test on the session's midpoint ((high + low) / 2), a level
           with nothing to do with volume.
RW         random-walk benchmark for the next-session hit rate: same distance from the next session's open, path
           mirrored with probability 1/2.
Split      dev = sessions to 2025-07-09, OOT = 2025-07-10 to 2026-11-24. Full sessions only (sess_bars >= 1200).

Run:  python3 research/naked_poc/naked_poc.py          writes research/naked_poc/naked_poc_stats.json
"""
import json
import sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.scripts.load import load

OUT = Path(__file__).resolve().parent
NAMES = ["Asia", "London", "NY AM", "NY PM"]
ROW = 1.0                     # profile row size in points (indicator default: 4 ticks)
H = {"next_sess": 1, "next_day": 4, "five_days": 20}
MAX_AGE = 40                  # sessions tracked (10 days)


def sess_of_min(m):
    return np.where((m >= 1140) | (m < 120), 0, np.where(m < 480, 1, np.where(m < 720, 2, np.where(m < 1020, 3, -1))))


def poc_of(lo, hi, vol):
    k0 = np.floor(lo / ROW).astype(np.int64)
    k1 = np.floor(hi / ROW).astype(np.int64)
    base = k0.min()
    n = k1.max() - base + 1
    per = vol / (k1 - k0 + 1)
    diff = np.zeros(n + 1)
    np.add.at(diff, k0 - base, per)
    np.add.at(diff, k1 - base + 1, -per)
    prof = np.cumsum(diff)[:n]
    return (base + int(np.argmax(prof)) + 0.5) * ROW


def first_touch(h, l, start, stop, p):
    if start >= stop:
        return -1
    idx = np.flatnonzero((l[start:stop] <= p) & (h[start:stop] >= p))
    return start + idx[0] if len(idx) else -1


def reaction(h, l, c, t, p, x, stop):
    """bar t touches p. +1 held (moved x back), 0 broke (moved x through), None undecided / ambiguous"""
    above = c[t - 1] > p
    hh = h[t:stop]
    ll = l[t:stop]
    back = np.flatnonzero(hh >= p + x) if above else np.flatnonzero(ll <= p - x)
    thru = np.flatnonzero(ll <= p - x) if above else np.flatnonzero(hh >= p + x)
    b = back[0] if len(back) else 10**9
    th = thru[0] if len(thru) else 10**9
    if b == th:
        return None
    return 1 if b < th else 0


def fisher_p(a, b, c, d):
    """two-sided exact test on [[a, b], [c, d]]"""
    n1, n2, k = a + b, c + d, a + c
    n = n1 + n2
    pr = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a)
    return min(1.0, sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= p0 * (1 + 1e-9)))


def build():
    d = load("all", adjusted=True)
    d = d[d.sess_bars >= 1200].reset_index(drop=True)
    m = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy()
    s = sess_of_min(m)
    h, l, c, o, v = (d[k].to_numpy() for k in ("high", "low", "close", "open", "volume"))
    sess = d.sess.to_numpy()
    # a new session block starts when the session id or the trading date changes
    sid = np.where(s >= 0, s, -1)
    start = np.flatnonzero((sid >= 0) & ((np.r_[True, sid[1:] != sid[:-1]]) | (np.r_[True, sess[1:] != sess[:-1]])))
    blocks = []
    for i, a in enumerate(start):
        b = a
        while b + 1 < len(sid) and sid[b + 1] == sid[a] and sess[b + 1] == sess[a]:
            b += 1
        blocks.append((a, b, int(sid[a]), sess[a]))
    # session counter per bar: index of the last block started at or before the bar
    cnt = np.searchsorted(start, np.arange(len(d)), side="right") - 1
    split = d.split.to_numpy()
    rows = []
    for j, (a, b, si, sd) in enumerate(blocks):
        if j + 1 >= len(blocks):
            break
        p = poc_of(l[a:b + 1], h[a:b + 1], v[a:b + 1])
        mid = (h[a:b + 1].max() + l[a:b + 1].min()) / 2
        rng = h[a:b + 1].max() - l[a:b + 1].min()
        last = blocks[min(j + MAX_AGE, len(blocks) - 1)][1] + 1
        t = first_touch(h, l, b + 1, last, p)
        age = int(cnt[t] - j) if t >= 0 else None
        tm = first_touch(h, l, b + 1, last, mid)
        # next session's open and its window (to the end of block j+1)
        na_, nb = blocks[j + 1][0], blocks[j + 1][1]
        nopen = o[na_]
        dist = abs(nopen - p)
        up = (h[b + 1:nb + 1] >= nopen + dist).any()
        dn = (l[b + 1:nb + 1] <= nopen - dist).any()
        r = dict(sess=str(pd.Timestamp(sd).date()), split=split[a], origin=NAMES[si], poc=p, price=c[b], rng=rng,
                 sessions_after=len(blocks) - 1 - j, age=age,
                 dist_pct=dist / p * 100 if not np.isnan(p) else np.nan,
                 side="above" if p > nopen else "below", rw=0.5 * up + 0.5 * dn,
                 opened_through=bool(l[na_] <= p <= h[na_]))
        for x in (0.001, 0.002):
            stop_ = blocks[min(j + MAX_AGE, len(blocks) - 1)][1] + 1
            r[f"held_{x}"] = reaction(h, l, c, t, p, x * p, stop_) if t > 0 else None
            r[f"mid_held_{x}"] = reaction(h, l, c, tm, mid, x * mid, stop_) if tm > 0 else None
        rows.append(r)
    return pd.DataFrame(rows)


def rate(sub, hz):
    n_ok = sub[sub.sessions_after >= hz]
    hit = n_ok.age.notna() & (n_ok.age <= hz)
    return int(hit.sum()), int(len(n_ok))


def summarise(df):
    out = {"definition": __doc__.strip().split("\n\n")[0], "periods": {}}
    for per in ("dev", "oot"):
        P = df[df.split == per]
        res = {"n": int(len(P)), "by_origin": {}, "by_distance": {}, "hazard_by_day": {}, "reaction": {}}
        for org in NAMES + ["All"]:
            sub = P if org == "All" else P[P.origin == org]
            res["by_origin"][org] = {k: dict(zip(("hit", "n"), rate(sub, hz))) for k, hz in H.items()}
            res["by_origin"][org]["next_sess_rw"] = round(float(sub.rw.mean()), 3)
        # distance of the POC from the next session's open, % of price
        bins = [0, 0.1, 0.25, 0.5, 1.0, 100]
        lab = ["<0.1%", "0.1-0.25%", "0.25-0.5%", "0.5-1%", ">1%"]
        P = P.assign(db=pd.cut(P.dist_pct, bins, labels=lab, right=False))
        for b_ in lab:
            sub = P[P.db == b_]
            res["by_distance"][b_] = {k: dict(zip(("hit", "n"), rate(sub, hz))) for k, hz in H.items()}
            res["by_distance"][b_]["next_sess_rw"] = round(float(sub.rw.mean()), 3) if len(sub) else None
            res["by_distance"][b_]["share"] = round(len(sub) / len(P), 3)
        # given still naked at the start of trading day k (k = 1..10), chance it is hit during day k
        ok = P[P.sessions_after >= MAX_AGE]
        for k in range(1, 11):
            lo_, hi_ = 4 * (k - 1), 4 * k
            alive = ok[ok.age.isna() | (ok.age > lo_)]
            hit = alive.age.notna() & (alive.age <= hi_)
            res["hazard_by_day"][k] = dict(hit=int(hit.sum()), n=int(len(alive)))
        for x in ("0.001", "0.002"):
            a = P[f"held_{x}"].dropna()
            b = P[f"mid_held_{x}"].dropna()
            res["reaction"][x] = dict(poc_held=int(a.sum()), poc_n=int(len(a)), mid_held=int(b.sum()), mid_n=int(len(b)),
                                      p_vs_mid=fisher_p(int(a.sum()), int(len(a) - a.sum()), int(b.sum()), int(len(b) - b.sum())))
            for org in NAMES:
                aa = P[P.origin == org][f"held_{x}"].dropna()
                res["reaction"][x][org] = dict(held=int(aa.sum()), n=int(len(aa)))
        out["periods"][per] = res
    return out


def pct(hit, n):
    return f"{hit / n * 100:5.1f}% ({n})" if n else "   -  "


if __name__ == "__main__":
    df = build()
    df.to_csv(OUT / "naked_poc_rows.csv.gz", index=False)
    S = summarise(df)
    (OUT / "naked_poc_stats.json").write_text(json.dumps(S, indent=1, default=str))
    for per, R in S["periods"].items():
        print(f"\n===== {per}  ({R['n']} session POCs)")
        print(f"{'origin':10s} {'next sess':>16s} {'RW':>6s} {'next day':>16s} {'5 days':>16s}")
        for org, r in R["by_origin"].items():
            print(f"{org:10s} {pct(**r['next_sess']):>16s} {r['next_sess_rw']*100:5.1f}% {pct(**r['next_day']):>16s} {pct(**r['five_days']):>16s}")
        print("distance from next open")
        for b_, r in R["by_distance"].items():
            print(f"{b_:10s} {pct(**r['next_sess']):>16s} {(r['next_sess_rw'] or 0)*100:5.1f}% {pct(**r['next_day']):>16s} {pct(**r['five_days']):>16s}  share {r['share']}")
        print("still naked at start of day k -> hit that day:", {k: pct(**v) for k, v in R["hazard_by_day"].items()})
        for x, r in R["reaction"].items():
            print(f"first touch, X={float(x)*100:.1f}%: POC held {pct(r['poc_held'], r['poc_n'])}  vs session mid {pct(r['mid_held'], r['mid_n'])}  p={r['p_vs_mid']:.3g}",
                  {o: pct(r[o]['held'], r[o]['n']) for o in NAMES})
