"""
"Three trending sessions in a row are rare; after two trendy sessions, the next one usually rotates."

Claim (a well-known trader): split the day into 4 sessions - Asia, Europe, US morning, US afternoon. It's rare to
get trend in three back-to-back sessions; typically rotation (consolidation) follows two trendy ones.

Sessions  (New York time, chained through time: ... US PM -> Asia -> Europe -> US AM -> US PM -> Asia ...)
          main:  Asia 18:00-02:00 | Europe 02:00-09:30 | US AM 09:30-12:00 | US PM 12:00-16:00
          alt :  Asia 18:00-03:00 | Europe 03:00-09:30 | US AM 09:30-13:00 | US PM 13:00-16:00
          yours: Asia 19:00-02:00 | London 02:00-08:00 | NY AM 08:00-12:00 | NY PM 12:00-17:00
                 (the author's own hours, from the Pine "Session Statistical Levels" indicator)
          16:00-18:00 (yours: 17:00-19:00) is not in any session. Friday PM -> Monday Asia counts as back-to-back (weekend ignored).
          A session needs >= 40% of its minutes to have a bar, otherwise it (and any chain through it) is dropped.
Trend     fixed before looking at results, three definitions:
          ER60   efficiency |close-open| / (high-low) >= 0.60      (main)
          ER50 / ER70  same with 0.50 / 0.70
          BIG    ER >= 0.50 AND range >= median range of the same session over the previous 20 days
          Rotation = not trend.
Tests     1. P(trend) in each session, unconditional.
          2. P(trend | previous two sessions were trend) vs P(trend | otherwise) - the core claim.
             Compared within the same session slot, so a slot's own base rate can't fake the effect.
             95% CI by block bootstrap (blocks of 20 trading days).
          3. How often 3 trends in a row happen vs what independent sessions would give (each slot's labels
             shuffled across days, 500 times).
          4. Direction: after two trends the SAME way, does the third continue, reverse, or rotate?
          5. "Consolidation" as a size question: range of the next session vs its usual range (20-day median of
             that slot), after two trends vs otherwise.
Data      NQ 2010-06 -> 2026-11 (15-year export + research dataset); ES and gold as cross-checks.
          Periods: 2010-2017, 2018 -> 2025-07-09, out-of-time 2025-07-10 -> (the repo's OOT window).
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.scripts.build_15y import load_15y

OUT = ROOT / "research" / "output"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
SLOTS = ["Asia", "Europe", "US AM", "US PM"]
SPLITS = {   # slot start minutes (NY wall clock); Asia starts 18:00 the evening before
    "main": [("Asia", 1080, 120), ("Europe", 120, 570), ("US AM", 570, 720), ("US PM", 720, 960)],
    "alt":  [("Asia", 1080, 180), ("Europe", 180, 570), ("US AM", 570, 780), ("US PM", 780, 960)],
    "yours": [("Asia", 1140, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020)],
}
OOT = pd.Timestamp("2025-07-10")
RNG = np.random.default_rng(7)


def period(s):
    return np.where(s < pd.Timestamp("2018-01-01"), "2010-2017",
                    np.where(s < OOT, "2018-2025.07", "OOT 2025.07-"))


def sessions(df, split):
    """One row per (sess, slot) with O/H/L/C, chained in time order."""
    naive = df.ts.dt.tz_localize(None)
    mod = (naive.dt.hour * 60 + naive.dt.minute).to_numpy()
    slot = np.full(len(df), -1)
    mins = {}
    for i, (name, a, b) in enumerate(SPLITS[split]):
        m = ((mod >= a) | (mod < b)) if a > b else ((mod >= a) & (mod < b))
        slot[m] = i
        mins[i] = (1440 - a + b) if a > b else (b - a)
    d = df.assign(slot=slot)[slot >= 0]
    g = d.groupby(["sess", "slot"], sort=True)
    s = g.agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
              n=("open", "size")).reset_index()
    s = s[s.n >= 0.4 * s.slot.map(mins)]
    s["sess"] = pd.to_datetime(s.sess).dt.tz_localize(None) if hasattr(s.sess, "dt") else pd.to_datetime(s.sess)
    # chain: position in an ideal grid of (trading-day index, slot); consecutive = grid step of 1
    days = pd.Index(sorted(s.sess.unique()))
    s["k"] = days.get_indexer(s.sess) * 4 + s.slot
    s = s.sort_values("k").reset_index(drop=True)
    s["rng"] = s.h - s.l
    s = s[s.rng > 0].reset_index(drop=True)
    s["er"] = (s.c - s.o).abs() / s.rng
    s["dir"] = np.sign(s.c - s.o)
    # usual size of this slot: median of the previous 20 days' ranges (no look-ahead)
    s["rng_med20"] = s.groupby("slot").rng.transform(lambda x: x.shift(1).rolling(20, min_periods=15).median())
    s["rel_rng"] = s.rng / s.rng_med20
    s["slot_name"] = s.slot.map({i: x[0] for i, x in enumerate(SPLITS[split])})
    s["period"] = period(s.sess)
    return s


def label(s, defn):
    if defn.startswith("ER"):
        return (s.er >= int(defn[2:]) / 100).to_numpy()
    if defn == "BIG":
        return ((s.er >= 0.5) & (s.rel_rng >= 1.0)).to_numpy()
    raise ValueError(defn)


def triples(s, t):
    """For each session with two back-to-back predecessors: (prev2, prev1, now) labels and directions."""
    k = s.k.to_numpy()
    ok = np.zeros(len(s), bool)
    ok[2:] = (k[2:] - k[1:-1] == 1) & (k[1:-1] - k[:-2] == 1)
    i = np.flatnonzero(ok)
    dirs = s.dir.to_numpy()
    return pd.DataFrame({
        "sess": s.sess.to_numpy()[i], "slot": s.slot_name.to_numpy()[i], "period": s.period.to_numpy()[i],
        "t2": t[i - 2], "t1": t[i - 1], "t0": t[i],
        "d2": dirs[i - 2], "d1": dirs[i - 1], "d0": dirs[i],
        "er0": s.er.to_numpy()[i], "rel0": s.rel_rng.to_numpy()[i],
    })


def boot_diff(tr, B=1000):
    """Block bootstrap (20 trading days) of P(T|TT) - P(T|not TT)."""
    blk = pd.factorize(tr.sess)[0] // 20
    nb = blk.max() + 1
    tt = (tr.t2 & tr.t1).to_numpy(); t0 = tr.t0.to_numpy()
    # per-block sums
    a = np.bincount(blk, tt & t0, nb); b = np.bincount(blk, tt, nb)
    c = np.bincount(blk, ~tt & t0, nb); e = np.bincount(blk, ~tt, nb)
    idx = RNG.integers(0, nb, (B, nb))
    diff = a[idx].sum(1) / b[idx].sum(1) - c[idx].sum(1) / e[idx].sum(1)
    return np.percentile(diff, [2.5, 97.5])


def cond_table(tr, by):
    rows = []
    for key, g in tr.groupby(by, sort=False) if by else [("all", tr)]:
        tt = g.t2 & g.t1
        p_tt, p_not = g.t0[tt].mean(), g.t0[~tt].mean()
        lo, hi = boot_diff(g)
        rows.append({by or "group": key, "n": len(g), "P(trend)": 100 * g.t0.mean(),
                     "n after TT": int(tt.sum()), "P(T | TT)": 100 * p_tt,
                     "P(T | TR)": 100 * g.t0[g.t2 & ~g.t1].mean(), "P(T | RT)": 100 * g.t0[~g.t2 & g.t1].mean(),
                     "P(T | RR)": 100 * g.t0[~g.t2 & ~g.t1].mean(),
                     "TT minus rest": 100 * (p_tt - p_not), "95% CI": f"[{100*lo:+.1f}, {100*hi:+.1f}]"})
    return pd.DataFrame(rows).set_index(by or "group").round(1)


def ttt_vs_shuffle(s, t, n_shuf=500):
    """Observed share of TTT among back-to-back triples vs labels shuffled within slot (independence)."""
    obs = triples(s, t)
    o = (obs.t2 & obs.t1 & obs.t0).mean()
    slot = s.slot.to_numpy(); sims = []
    for _ in range(n_shuf):
        u = t.copy()
        for j in range(4):
            m = np.flatnonzero(slot == j); u[m] = u[RNG.permutation(m)]
        x = triples(s, u); sims.append((x.t2 & x.t1 & x.t0).mean())
    sims = np.array(sims)
    return o, sims.mean(), (sims <= o).mean()


def direction_table(tr):
    tt = tr[tr.t2 & tr.t1]
    same = tt[tt.d2 == tt.d1]; opp = tt[tt.d2 != tt.d1]
    rows = []
    for name, g in [("two trends SAME way", same), ("two trends OPPOSITE ways", opp)]:
        rows.append({"after": name, "n": len(g), "rotation %": 100 * (~g.t0).mean(),
                     "3rd trend continues %": 100 * (g.t0 & (g.d0 == g.d1)).mean(),
                     "3rd trend reverses %": 100 * (g.t0 & (g.d0 != g.d1)).mean()})
    return pd.DataFrame(rows).set_index("after").round(1)


def size_table(tr):
    rows = []
    for slot, g in tr.groupby("slot", sort=False):
        g = g.dropna(subset=["rel0"]); tt = g.t2 & g.t1
        rows.append({"slot": slot, "median ER next | TT": g.er0[tt].median(), "median ER next | rest": g.er0[~tt].median(),
                     "range vs usual | TT": g.rel0[tt].median(), "range vs usual | rest": g.rel0[~tt].median(),
                     "P(range < usual) | TT %": 100 * (g.rel0[tt] < 1).mean(),
                     "P(range < usual) | rest %": 100 * (g.rel0[~tt] < 1).mean()})
    return pd.DataFrame(rows).set_index("slot").round(2)


def main(split="main"):
    out = []
    p = lambda *a: out.append(" ".join(str(x) for x in a))
    hr = lambda t: p("\n" + "=" * 110 + "\n" + t + "\n")
    data = load_15y(["nq", "es", "gc"])
    cache = {}
    for sym in ["nq", "es", "gc"]:
        for sp in SPLITS:
            cache[sym, sp] = sessions(data[data.symbol == sym], sp)
    s = cache["nq", split]
    t = label(s, "ER60")
    tr = triples(s, t)
    p(__doc__)
    p(f"NQ {split} split: {len(s):,} sessions, {s.sess.min().date()} -> {s.sess.max().date()}, "
      f"{len(tr):,} with two back-to-back predecessors")

    hr(f"1. HOW OFTEN EACH SESSION TRENDS (NQ, {split} split)")
    base = s.assign(T60=t, T50=label(s, "ER50"), T70=label(s, "ER70"), BIG=label(s, "BIG")).groupby("slot_name", sort=False)
    p((base[["T50", "T60", "T70", "BIG"]].mean() * 100).round(1).rename(
        columns=lambda c: f"% {c.replace('T', 'ER')} trend" if c != "BIG" else "% BIG trend").to_string())
    p("\nmedian efficiency ER:", base.er.median().round(2).to_dict())

    hr("2. THE CLAIM: P(trend now | previous two sessions trended)  -  NQ, ER60, " + split + " split\n"
       "   TT = trend,trend   TR = trend then rotation   RT = rotation then trend   RR = rotation,rotation\n"
       "   'TT minus rest' < 0 supports the claim. CI = 95% block bootstrap.")
    p(cond_table(tr, None).to_string())
    p("\nby the session being predicted (i.e. after the two before it):")
    p(cond_table(tr, "slot").to_string())
    p("\nby period:")
    p(cond_table(tr, "period").to_string())

    hr("3. ARE THREE TRENDS IN A ROW RARER THAN CHANCE?  (share of back-to-back triples that are T,T,T)\n"
       "   'expected' = same sessions with each slot's labels shuffled across days (independence), 500 shuffles")
    rows = []
    for d in ["ER50", "ER60", "ER70", "BIG"]:
        o, e, q = ttt_vs_shuffle(s, label(s, d))
        rows.append({"definition": d, "observed TTT %": 100 * o, "expected if independent %": 100 * e,
                     "observed / expected": o / e, "share of shuffles <= observed": q})
    p(pd.DataFrame(rows).set_index("definition").round(3).to_string())

    hr("4. DIRECTION: after two trends, what does the third session do?  (NQ, ER60)")
    p(direction_table(tr).to_string())
    p(f"\nunconditional, any session: rotation {100*(1-t.mean()):.1f}%, trend {100*t.mean():.1f}%")

    hr("5. 'CONSOLIDATION' AS SIZE: is the session after two trends smaller / less directional?  (NQ, ER60)\n"
       "   range vs usual = range / median range of that slot over the prior 20 days")
    p(size_table(tr).to_string())

    hr("6. ROBUSTNESS: TT minus rest (percentage points) and P(T | TT) vs P(trend), every combination")
    rows = []
    for (sym, sp), ss in cache.items():
        for d in ["ER50", "ER60", "ER70", "BIG"]:
            x = triples(ss, label(ss, d)); tt = x.t2 & x.t1
            lo, hi = boot_diff(x, 400)
            rows.append({"symbol": sym.upper(), "split": sp, "trend def": d, "n": len(x),
                         "P(trend)": 100 * x.t0.mean(), "P(T | TT)": 100 * x.t0[tt].mean(),
                         "P(T | RR)": 100 * x.t0[~x.t2 & ~x.t1].mean(),
                         "TT minus rest": 100 * (x.t0[tt].mean() - x.t0[~tt].mean()),
                         "95% CI": f"[{100*lo:+.1f}, {100*hi:+.1f}]"})
    p(pd.DataFrame(rows).set_index(["symbol", "split", "trend def"]).round(1).to_string())

    hr("7. ONE STEP BACK: does ONE trend predict the next session?  P(T | prev T) - P(T | prev R), by slot (NQ, ER60)")
    rows = []
    for slot, g in tr.groupby("slot", sort=False):
        rows.append({"slot": slot, "P(T | prev T)": 100 * g.t0[g.t1].mean(), "P(T | prev R)": 100 * g.t0[~g.t1].mean(),
                     "diff": 100 * (g.t0[g.t1].mean() - g.t0[~g.t1].mean())})
    p(pd.DataFrame(rows).set_index("slot").round(1).to_string())

    txt = "\n".join(out)
    (OUT / ("session_rotation.txt" if split == "main" else f"session_rotation_{split}.txt")).write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
