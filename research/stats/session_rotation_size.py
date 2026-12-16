"""
Session rotation, part 2: consolidation measured by SIZE - range in % of price and in ATR.

Follow-up to session_rotation.py. There a "rotation" was a session with low efficiency (|close-open| / range < 0.6).
Here a rotation / consolidation is a SMALL session:
    range %     = (high - low) / open x 100
    range ATR   = (high - low) / ATR14, ATR14 = 14-day mean true range of the futures day (18:00-17:00), ending the
                  day BEFORE the session's trading day (known before the session starts, no look-ahead)
    small       = in the bottom third of that same session's own last 250 values (rolling, no look-ahead), so Asia is
                  compared with Asia, NY AM with NY AM. Done separately for range % and range ATR.
    big         = top third, same way.
A "trendy" session (what the two previous sessions must be), three ways:
    DIR      efficiency >= 0.60                                  (directional, as in part 1)
    BIG      range ATR in the top third                          (expansion, size only)
    DIR+BIG  efficiency >= 0.50 and range ATR in the top third   (a real trend: directional AND large)
Question: after two trendy sessions back to back, is the next one more often SMALL than usual?
          Baseline = the same session after anything else ("rest"), and after two non-trendy sessions (RR).
          If sessions were unrelated, P(small) would be about 33% everywhere.
Sessions: the author's hours (Asia 19:00-02:00, London 02:00-08:00, NY AM 08:00-12:00, NY PM 12:00-17:00) as the main
          view; part 1's hours and ES / gold as robustness.
Caveat:   NQ/ES 15-year data are raw front-month, so the true range of a roll day includes the roll gap; that inflates
          ATR a little for the 14 days after each of the ~4 rolls a year. Range % has no such problem.
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.scripts.build_15y import load_15y
from research.stats.session_rotation import sessions, triples, SPLITS

OUT = ROOT / "research" / "output"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
RNG = np.random.default_rng(11)


def atr14(df):
    d = df.groupby("sess").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d.index = pd.to_datetime(d.index).tz_localize(None) if getattr(d.index, "tz", None) else pd.to_datetime(d.index)
    pc = d.c.shift(1)
    tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(14, min_periods=14).mean().shift(1)          # known before the day starts


def add_size(s, atr):
    s = s.copy()
    s["atr"] = s.sess.map(atr)
    s["rpct"] = 100 * s.rng / s.o
    s["ratr"] = s.rng / s.atr
    for col in ["rpct", "ratr"]:
        g = s.groupby("slot")[col]
        q1 = g.transform(lambda x: x.shift(1).rolling(250, min_periods=100).quantile(1 / 3))
        q2 = g.transform(lambda x: x.shift(1).rolling(250, min_periods=100).quantile(2 / 3))
        s[f"small_{col}"] = np.where(q1.isna(), np.nan, (s[col] < q1).astype(float))
        s[f"big_{col}"] = np.where(q2.isna(), np.nan, (s[col] > q2).astype(float))
    return s


def trendy(s, defn):
    if defn == "DIR":
        return (s.er >= 0.6).to_numpy()
    if defn == "BIG":
        return (s.big_ratr == 1).to_numpy()
    if defn == "DIR+BIG":
        return ((s.er >= 0.5) & (s.big_ratr == 1)).to_numpy()
    raise ValueError(defn)


def frame(s, defn):
    tr = triples(s, trendy(s, defn))
    k = s.k.to_numpy(); ok = np.zeros(len(s), bool)
    ok[2:] = (k[2:] - k[1:-1] == 1) & (k[1:-1] - k[:-2] == 1)
    i = np.flatnonzero(ok)
    for c in ["small_rpct", "small_ratr", "rpct", "ratr"]:
        tr[c] = s[c].to_numpy()[i]
    return tr.dropna(subset=["small_rpct", "small_ratr", "ratr"]).reset_index(drop=True)


def boot(tr, ycol, B=600):
    """Block bootstrap (20 trading days): P(y | TT) - P(y | rest)."""
    blk = pd.factorize(tr.sess)[0] // 20; nb = blk.max() + 1
    tt = (tr.t2 & tr.t1).to_numpy(); y = tr[ycol].to_numpy()
    a = np.bincount(blk, tt * y, nb); b = np.bincount(blk, tt, nb)
    c = np.bincount(blk, ~tt * y, nb); e = np.bincount(blk, ~tt, nb)
    idx = RNG.integers(0, nb, (B, nb))
    lo, hi = np.percentile(a[idx].sum(1) / b[idx].sum(1) - c[idx].sum(1) / e[idx].sum(1), [2.5, 97.5])
    return f"[{100*lo:+.1f}, {100*hi:+.1f}]"


def table(tr, by=None):
    rows = []
    for key, g in (tr.groupby(by, sort=False) if by else [("all", tr)]):
        tt = g.t2 & g.t1; rr = ~g.t2 & ~g.t1
        r = {by or "group": key, "n after TT": int(tt.sum())}
        for y, lab in [("small_ratr", "ATR"), ("small_rpct", "%")]:
            r[f"small {lab} | TT"] = 100 * g[y][tt].mean()
            r[f"small {lab} | RR"] = 100 * g[y][rr].mean()
            r[f"small {lab} | rest"] = 100 * g[y][~tt].mean()
            r[f"{lab}: TT-rest"] = 100 * (g[y][tt].mean() - g[y][~tt].mean())
            r[f"{lab}: 95% CI"] = boot(g, y)
        rows.append(r)
    return pd.DataFrame(rows).set_index(by or "group").round(1)


def medians(tr):
    rows = []
    for slot, g in tr.groupby("slot", sort=False):
        tt = g.t2 & g.t1; rr = ~g.t2 & ~g.t1
        rows.append({"slot": slot,
                     "range ATR | TT": g.ratr[tt].median(), "range ATR | RR": g.ratr[rr].median(),
                     "range ATR | rest": g.ratr[~tt].median(),
                     "range % | TT": g.rpct[tt].median(), "range % | RR": g.rpct[rr].median(),
                     "range % | rest": g.rpct[~tt].median()})
    return pd.DataFrame(rows).set_index("slot").round(3)


def main():
    out = []
    p = lambda *a: out.append(" ".join(str(x) for x in a))
    hr = lambda t: p("\n" + "=" * 120 + "\n" + t + "\n")
    data = load_15y(["nq", "es", "gc"])
    cache = {}
    for sym in ["nq", "es", "gc"]:
        d = data[data.symbol == sym]; atr = atr14(d)
        for sp in ["yours", "main"]:
            cache[sym, sp] = add_size(sessions(d, sp), atr)
    s = cache["nq", "yours"]
    p(__doc__)
    p(f"NQ, author's hours: {len(s):,} sessions {s.sess.min().date()} -> {s.sess.max().date()}")

    hr("1. TYPICAL SIZE OF EACH SESSION (NQ, author's hours) - median range in % of price and in ATR14")
    p(s.groupby("slot_name", sort=False).agg(**{"range % median": ("rpct", "median"), "range ATR median": ("ratr", "median"),
      "range % 2010-17": ("rpct", lambda x: x[s.loc[x.index, "sess"] < "2018"].median()),
      "range % 2023+": ("rpct", lambda x: x[s.loc[x.index, "sess"] >= "2023"].median())}).round(3).to_string())

    for defn in ["DIR", "BIG", "DIR+BIG"]:
        tr = frame(s, defn)
        hr(f"2.{['DIR', 'BIG', 'DIR+BIG'].index(defn) + 1}  TRENDY = {defn}   -  P(next session is SMALL), %. "
           f"Small = bottom third of its own last 250. ~33% = no effect.\n"
           f"   TT = previous two trendy, RR = previous two not trendy, rest = anything but TT. "
           f"TT-rest > 0 supports 'consolidation after two trends'.")
        p(table(tr).to_string())
        p("\nby the session being predicted:")
        p(table(tr, "slot").to_string())
        p("\nby period:")
        p(table(tr, "period").to_string())
        p("\nmedian size of the next session:")
        p(medians(tr).to_string())

    hr("3. ROBUSTNESS - P(small by ATR | TT) minus P(small by ATR | rest), and the same by range %, percentage points")
    rows = []
    for (sym, sp), ss in cache.items():
        for defn in ["DIR", "BIG", "DIR+BIG"]:
            tr = frame(ss, defn); tt = tr.t2 & tr.t1
            rows.append({"symbol": sym.upper(), "hours": "author" if sp == "yours" else "part-1 main",
                         "trendy": defn, "n after TT": int(tt.sum()),
                         "small ATR | TT": 100 * tr.small_ratr[tt].mean(), "small ATR | rest": 100 * tr.small_ratr[~tt].mean(),
                         "ATR: TT-rest": 100 * (tr.small_ratr[tt].mean() - tr.small_ratr[~tt].mean()),
                         "ATR 95% CI": boot(tr, "small_ratr", 400),
                         "%: TT-rest": 100 * (tr.small_rpct[tt].mean() - tr.small_rpct[~tt].mean()),
                         "% 95% CI": boot(tr, "small_rpct", 400)})
    p(pd.DataFrame(rows).set_index(["symbol", "hours", "trendy"]).round(1).to_string())

    hr("4. ONE STEP BACK - is it the last session alone? P(next small by ATR) after ONE big (top-third ATR) session vs not")
    tr = frame(s, "BIG")
    rows = []
    for slot, g in tr.groupby("slot", sort=False):
        rows.append({"slot": slot, "small | prev big": 100 * g.small_ratr[g.t1].mean(),
                     "small | prev not big": 100 * g.small_ratr[~g.t1].mean(),
                     "big | prev big": 100 * (g.t0[g.t1]).mean(), "big | prev not big": 100 * g.t0[~g.t1].mean()})
    p(pd.DataFrame(rows).set_index("slot").round(1).to_string())

    txt = "\n".join(out)
    (OUT / "session_rotation_size.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
