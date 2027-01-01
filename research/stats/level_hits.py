"""
RTH level hits: how often each Key Levels indicator level is hit in 09:30-16:00, and what happens after the first hit. NQ.

    python3 research/stats/level_hits.py            # ~1 min; writes research/output/level_hits/*.csv

Days: as in session_direction.py (rolls, holidays, early closes out; prior day / week levels only when usable).
Levels (New York time) and when they are known, which is when the count starts:
  09:30  PDH PDL PWH PWL | PD / PW golden pocket 0.5, 50% (0.559), 0.618 from the low | Asia H L (19-02) | London H L (02-08)
         | Midnight Open
  10:30  IB H, IB L, IB 50%
  12:00  NY AM H, NY AM L (08-12)
Hit = first 1-minute bar from the start that trades at the level. From below = the level was above price at the start.

After the first hit (to 16:00; "beyond" = the far side from where price came):
  rejected       the clock 5-minute bar holding the hit closes back on the side price came from (accepted = beyond);
                 a close exactly at the level counts as rejected. Same rule as the IB rejection study.
  close_beyond   last RTH price is beyond the level
  ext / pull     furthest beyond (hit bar on) / furthest back (bars after the hit), in % of the prior day's range
  t_ext          minutes from the hit to the furthest point beyond
  sym_out        goes 0.2 x ADR beyond before 0.2 x ADR back, of the days that do one of them: a fair break / bounce test
  out_first      next level out reached before the next level back (levels under 0.05 ADR away are skipped), decided days
  matrix         % of hits of level i after which level j trades before 16:00 (levels known at i's start)
ADR = mean high-low range of the previous 14 futures days.

Baseline: the same offsets (in ADR) placed on the same clock window of 10 random other days of the same year, scored the
same way. It answers "what would an arbitrary level at this distance do?". p: two-proportion z, q: Benjamini-Hochberg.
"""
import os
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.stats import norm
from research.pivots.core import Market, first_after, first_touch
from research.stats.session_direction import bh

OUT = ROOT / "research" / "output" / "level_hits"
EARLY = ["PDH", "PDL", "PWH", "PWL", "PD GP 0.5", "PD GP 50%", "PD GP 0.618", "PW GP 0.5", "PW GP 50%", "PW GP 0.618",
         "Asia H", "Asia L", "London H", "London L", "Midnight Open"]
IBL, AML = ["IB H", "IB L", "IB 50%"], ["NY AM H", "NY AM L"]
LEVELS = EARLY + IBL + AML
STARTS = [(570, EARLY), (630, IBL), (720, AML)]
DONORS, SYM, GAP = 10, 0.20, 0.05
DEV_END, HOLD_END = pd.Timestamp("2022-12-31"), pd.Timestamp("2025-07-09")


def build(sym="nq"):
    m = Market(sym)
    day, week = m.day, m.week
    adr = (day.H - day.L).rolling(14).mean().shift(1)
    pH, pL = day.H.shift(1), day.L.shift(1)
    wH, wL = week.H.shift(1), week.L.shift(1)
    days = []
    for d, r in day.iterrows():
        if r.n < 1000 or d in m.rolls or not adr[d] > 0:
            continue
        s = slice(int(r.start), int(r.end))
        mi, o, h, l, c = m.mins[s], m.o[s], m.h[s], m.l[s], m.c[s]
        asia, lon = (mi >= 1140) | (mi < 120), (mi >= 120) & (mi < 480)
        rth, ib, am = (mi >= 570) & (mi < 960), (mi >= 570) & (mi < 630), (mi >= 480) & (mi < 720)
        if asia.sum() < 168 or lon.sum() < 144 or rth.sum() < 370 or mi[rth][0] != 570:
            continue
        L = dict.fromkeys(LEVELS, np.nan)
        rng = np.nan
        if r.ok:
            rng = pH[d] - pL[d]
            L.update({"PDH": pH[d], "PDL": pL[d], "PD GP 0.5": pL[d] + .5 * rng, "PD GP 50%": pL[d] + .559 * rng,
                      "PD GP 0.618": pL[d] + .618 * rng})
        w = d - pd.Timedelta(days=d.dayofweek)
        if w in week.index and week.ok[w]:
            a, b = wL[w], wH[w] - wL[w]
            L.update({"PWH": wH[w], "PWL": a, "PW GP 0.5": a + .5 * b, "PW GP 50%": a + .559 * b, "PW GP 0.618": a + .618 * b})
        mid = np.flatnonzero((mi >= 0) & (mi < 5))
        if len(mid):
            L["Midnight Open"] = o[mid[0]]
        L.update({"Asia H": h[asia].max(), "Asia L": l[asia].min(), "London H": h[lon].max(), "London L": l[lon].min(),
                  "IB H": h[ib].max(), "IB L": l[ib].min(), "NY AM H": h[am].max(), "NY AM L": l[am].min()})
        L["IB 50%"] = (L["IB H"] + L["IB L"]) / 2
        op = o[rth][0]
        hi, lo = max(L["Asia H"], L["London H"]), min(L["Asia L"], L["London L"])
        loc = ("above both" if op > hi else "below both" if op < lo else
               "inside London" if L["London L"] <= op <= L["London H"] else "other")
        days.append(dict(date=d, adr=adr[d], rng=rng, loc=loc, p=np.array([L[k] for k in LEVELS]),
                         mi=mi[rth].astype(int), o=o[rth], h=h[rth], l=l[rth], c=c[rth]))
    n = pd.Series([x["date"].year for x in days]).value_counts()
    return [x for x in days if n[x["date"].year] > DONORS]                     # a year needs enough days to draw from


def score(x, start, names, off):
    """x: a day's path; off: every level's offset from the start price, in ADR (NaN = unusable or not known yet).
    Returns rows for `names` and the hit matrix."""
    k = int(np.searchsorted(x["mi"], start))
    ref, a = x["o"][k], x["adr"]
    h, l, c, mi = (x["h"][k:] - ref) / a, (x["l"][k:] - ref) / a, (x["c"][k:] - ref) / a, x["mi"][k:]
    n = len(h)
    idx = np.array([LEVELS.index(q) for q in names])
    idx = idx[np.isfinite(off[idx]) & (off[idx] != 0)]
    if not len(idx):
        return [], None
    p = off[idx]
    t = first_touch(h, l, 0.0, p)
    smax = np.r_[np.maximum.accumulate(h[::-1])[::-1], -np.inf]
    smin = np.r_[np.minimum.accumulate(l[::-1])[::-1], np.inf]
    s = np.where(p > 0, 1, -1)
    rows, mat = [], []
    hit = t >= 0
    up, dn = np.full(len(p), np.inf), np.full(len(p), -np.inf)
    for z in range(len(p)):                                                    # neighbours at least GAP away
        g = off - p[z]
        u, v = g[g >= GAP], g[g <= -GAP]
        up[z], dn[z] = p[z] + (u.min() if len(u) else np.inf), p[z] + (v.max() if len(v) else -np.inf)
    sym = first_after(h, l, t, p + SYM, p - SYM) * s
    nxt = first_after(h, l, t, up, dn) * s
    both = np.isfinite(up) & np.isfinite(dn)
    for z, i in enumerate(idx):
        r = [i, s[z], abs(p[z]), hit[z]] + [np.nan] * 8
        if hit[z]:
            T = t[z]
            e = np.searchsorted(mi, (mi[T] // 5) * 5 + 5) - 1                  # last minute of the hit's 5-minute bar
            if s[z] > 0:
                j = T + int(h[T:].argmax()); ext = h[j] - p[z]; pull = p[z] - smin[T + 1]
            else:
                j = T + int(l[T:].argmin()); ext = p[z] - l[j]; pull = smax[T + 1] - p[z]
            r[4:] = [mi[T], (c[e] - p[z]) * s[z] <= 0, (c[-1] - p[z]) * s[z] > 0, ext,
                     max(pull, 0) if T + 1 < n else np.nan, mi[j] - mi[T], sym[z], nxt[z] if both[z] else np.nan]
            mat.append((i, np.where(np.isfinite(off), (off <= smax[T + 1]) & (off >= smin[T + 1]), np.nan)))
        rows.append(r)
    return rows, mat


def work(args):
    i, donors = args
    x = DAYS[i]
    rows, num, den = [], np.zeros((2, 20, 20)), np.zeros((2, 20, 20))
    for start, names in STARTS:
        k = int(np.searchsorted(x["mi"], start))
        off = (x["p"] - x["o"][k]) / x["adr"]
        if start < 720:
            off[18:] = np.nan
        if start < 630:
            off[15:] = np.nan
        for b, src in enumerate([x] + [DAYS[j] for j in donors]):
            rr, mat = score(src, start, names, off)
            rows += [[i, b > 0] + r for r in rr]
            for q, v in mat or []:
                ok = np.isfinite(v)
                num[int(b > 0), q, ok] += v[ok]
                den[int(b > 0), q, ok] += 1
    return rows, num, den


def run(sym="nq"):
    global DAYS
    DAYS = build(sym)
    yr = np.array([d["date"].year for d in DAYS])
    rng = np.random.default_rng(7)
    jobs = [(i, rng.choice(np.setdiff1d(np.flatnonzero(yr == yr[i]), [i]), DONORS, replace=False)) for i in range(len(DAYS))]
    with Pool(os.cpu_count()) as pool:
        res = pool.map(work, jobs, chunksize=50)
    cols = ["day", "base", "lev", "side", "dist", "hit", "t_hit", "rejected", "close_beyond", "ext", "pull", "t_ext", "sym", "nxt"]
    t = pd.DataFrame([r for x in res for r in x[0]], columns=cols)
    for k, f in (("date", "date"), ("loc", "loc"), ("adr", "adr"), ("rng", "rng")):
        t[k] = np.array([d[f] for d in DAYS])[t.day]
    t["level"] = np.array(LEVELS)[t.lev]
    t["from"] = np.where(t.side > 0, "below", "above")
    t["ext_pct"], t["pull_pct"] = t.ext * t.adr / t.rng * 100, t.pull * t.adr / t.rng * 100
    t["ext_pts"], t["pull_pts"] = t.ext * t.adr, t.pull * t.adr
    t["sym_out"] = np.where(t.sym.isna() | (t.sym == 0), np.nan, t.sym > 0)
    t["out_first"] = np.where(t.nxt.isna() | (t.nxt == 0), np.nan, t.nxt > 0)
    t["period"] = np.where(t.date <= DEV_END, "dev", np.where(t.date <= HOLD_END, "holdout", "oot"))
    return t, sum(x[1] for x in res), sum(x[2] for x in res)


def rate(g, col):
    """Real vs baseline % with p."""
    a, b = g.loc[~g.base, col].dropna().astype(float), g.loc[g.base, col].dropna().astype(float)
    if len(a) < 30 or len(b) < 30:
        return len(a), np.nan, np.nan, np.nan
    pa, pb = a.mean(), b.mean()
    v = pb * (1 - pb) * (1 / len(a) + 1 / len(b))
    return len(a), pa * 100, pb * 100, 2 * norm.sf(abs(pa - pb) / np.sqrt(v)) if v > 0 else np.nan


def summarise(t, keys):
    out = []
    for v, g in t.groupby(keys, sort=False):
        r = dict(zip(keys, v))
        for c in ("hit", "rejected", "close_beyond", "sym_out", "out_first"):
            r[f"{c}_n"], r[c], r[f"{c}_base"], r[f"{c}_p"] = rate(g, c)
        x, b = g[~g.base], g[g.base]
        r.update(dist_med=x.dist.median(), t_med=x.t_hit.median(), first30=((x.t_hit < 600).sum() / max(x.hit.sum(), 1)) * 100)
        for c in ("ext_pct", "pull_pct", "t_ext", "ext_pts", "pull_pts"):
            r[c], r[f"{c}_base"] = x[c].median(), b[c].median()
        y = x[x.date >= "2026-01-01"]
        r["ext_pts_2026"], r["pull_pts_2026"] = y.ext_pts.median(), y.pull_pts.median()
        for p in ("dev", "holdout", "oot"):
            for c in ("hit", "rejected", "sym_out"):
                r[f"{c}_{p}"] = x.loc[x.period == p, c].astype(float).mean() * 100
        out.append(r)
    o = pd.DataFrame(out)
    for c in ("hit", "rejected", "close_beyond", "sym_out", "out_first"):
        ok = o[f"{c}_p"].notna()
        o.loc[ok, f"{c}_q"] = bh(o.loc[ok, f"{c}_p"])
    o["_s"] = o.level.map(LEVELS.index)
    return o.sort_values(["_s"] + [k for k in keys if k != "level"]).drop(columns="_s")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t, num, den = run()
    t["any"] = "all"
    t["bar5"] = np.where(t.rejected.isna(), "none", np.where(t.rejected == True, "rejected", "accepted"))  # noqa: E712
    tabs = {"levels": summarise(t, ["level", "any"]), "by_side": summarise(t, ["level", "from"]),
            "by_open": summarise(t[t["loc"] != "other"], ["level", "loc"]),
            "by_open_side": summarise(t[t["loc"] != "other"], ["level", "loc", "from"]),
            "after_5min": summarise(t[t.hit], ["level", "bar5"])}
    for k, v in tabs.items():
        v.round(4).to_csv(OUT / f"{k}.csv", index=False)
    with np.errstate(invalid="ignore"):
        for b, nm in ((0, "next_hit"), (1, "next_hit_baseline")):
            pd.DataFrame(num[b] / den[b] * 100, LEVELS, LEVELS).round(1).to_csv(OUT / f"{nm}.csv")
    return t, tabs


if __name__ == "__main__":
    main()
