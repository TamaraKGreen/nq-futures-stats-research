"""
Session profile study - PHASE 3 (plan sections 4.3, 4.5, 4.6). Asia 19-02, London 02-08, NY AM 08-12, NY PM 12-17 ET.

    python3 research/stats/session_profiles.py --symbol nq      # session table cache (also es, gc)
    python3 research/stats/session_profiles_p3.py --symbol nq   # and --symbol es, --symbol gc for the cross-checks

Shapes are the phase-1 rule-based ones (trend up/down, inside, expansion, rejection up/down, rotation); size = ATR
third (small / normal / big). Periods: dev 2010-06 -> 2022 (everything chosen here), holdout 2023 -> 2025-07-09.
The OOT window (2025-07-10 ->) is NOT used: it was spent on the earlier results (session_oot_check.py).

4.3  TWO STEPS AND THE DAY
     a. Does the session two back add anything once the last one is known?  P(next | two back, last) against
        P(next | last) - excess in points, for shapes and for sizes; candidate rule as phase 2 (dev n >= 100,
        |excess| >= 5, dev 95% block-bootstrap CI excludes 0, holdout n >= 40 same sign).
     b. Day paths: the Asia -> London -> NY AM -> NY PM sequence of shapes, in 3 groups (T = trend, J = rejection,
        R = range: rotation / inside / expansion) and in full. Observed against expected if the four sessions were
        unrelated (each session's labels shuffled across days, 300 times).
4.5  WHERE THE DAY'S HIGH AND LOW ARE MADE (day = Asia open -> NY PM close)
     a. Which session holds the day's high, the low, and both (4 x 4).
     b. At 02:00, 08:00 and 12:00: P(a later session makes a new day high / low), by where price sits in the day's
        range so far (bottom / middle / top third) and by the last session's direction.
     Benchmark: a random walk day - each session a driftless walk with that session's real intraday volatility
     pattern (session_timing.py), scaled to the session's median 2010-22 range, chained Asia -> NY PM. It has the
     right session sizes but no memory and no drift; only the gap to it is information.
4.6  SIZE AND DIRECTION LINKS between every pair of sessions (same day, plus prior NY PM -> Asia)
     a. Correlation of log(range / ATR) - raw, and after removing each session's own 20-session median (so a
        shared volatility regime is taken out and only same-day clustering is left).
     b. Direction agreement: P(both close the same way) against 50%, with a block-bootstrap CI.
Output: research/output/session_profiles_phase3_{symbol}.txt
"""
import argparse
import sys
import warnings
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
OUT = ROOT / "research" / "output"
NAMES = ["Asia", "London", "NY AM", "NY PM"]
SHAPES = ["trend up", "trend down", "inside", "expansion", "rejection up", "rejection down", "rotation"]
SIZES = ["small", "normal", "big"]
GROUP = {"trend up": "T", "trend down": "T", "rejection up": "J", "rejection down": "J",
         "rotation": "R", "inside": "R", "expansion": "R"}
RNG = np.random.default_rng(11)
pd.set_option("display.width", 230); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 80)
TXT = []
TESTED = []


def p(*a):
    s = " ".join(str(x) for x in a); TXT.append(s); print(s)


def boot_ci(sess, x, B=600):
    blk = pd.factorize(sess)[0] // 20; nb = blk.max() + 1
    s = np.bincount(blk, x, nb); n = np.bincount(blk, None, nb)
    idx = RNG.integers(0, nb, (B, nb))
    return np.percentile(s[idx].sum(1) / np.maximum(n[idx].sum(1), 1), [2.5, 97.5])


def stat(d, ex, label, section):
    d = d.assign(_x=ex).dropna(subset=["_x"])
    dv, ho = d[d.period == "dev"], d[d.period == "holdout"]
    r = {"section": section, "what": label, "dev n": len(dv), "dev excess": 100 * dv._x.mean() if len(dv) else np.nan,
         "hold n": len(ho), "hold excess": 100 * ho._x.mean() if len(ho) else np.nan, "_lo": np.nan, "_hi": np.nan}
    if len(dv) >= 100:
        r["_lo"], r["_hi"] = boot_ci(dv.sess.to_numpy(), dv._x.to_numpy())
    TESTED.append(r)


# ------------------------------------------------------------------------------------------------------ 4.3
def chain(s):
    """One row per session with the previous two sessions in the chain, when they follow on directly."""
    s = s.sort_values(["sess", "slot"]).reset_index(drop=True)
    ok1 = np.r_[False, np.diff(s.k.to_numpy()) == 1]
    ok2 = np.r_[False, False, (np.diff(s.k.to_numpy())[1:] == 1) & (np.diff(s.k.to_numpy())[:-1] == 1)]
    for lag, ok in ((1, ok1), (2, ok2)):
        for c in ["name", "shape", "size"]:
            s[f"p{lag}_{c}"] = s[c].shift(lag).where(ok)
    return s


def two_step(s):
    p("\n" + "=" * 130 + "\n4.3a DOES THE SESSION TWO BACK ADD ANYTHING ONCE THE LAST ONE IS KNOWN?")
    z = chain(s)
    z = z[z.p2_name.notna()]
    rows = []
    for nm in NAMES:
        g = z[z.name == nm]; dv = g[g.period == "dev"]
        for kind, col, labels in (("shape", "shape", SHAPES), ("size", "size", SIZES)):
            one = dv.groupby(f"p1_{col}")[col].value_counts(normalize=True)            # P(next | last), dev
            for lab in labels:
                y = (g[col] == lab).astype(float).where(g[col].notna())
                base1 = g[f"p1_{col}"].map(lambda v: one.get((v, lab), 0.0) if pd.notna(v) else np.nan)
                ex = y - base1
                for (a, b), gg in g.groupby([f"p2_{col}", f"p1_{col}"]):
                    stat(gg, ex.loc[gg.index], f"{nm}: {g.p2_name.iloc[0]} {a}, {g.p1_name.iloc[0]} {b} -> {lab}", f"4.3a {kind}")
        # how much does lag 2 add overall: share of tested cells passing, per session
    t = pd.DataFrame(TESTED)
    t = t[t.section.str.startswith("4.3a")]
    ok = cand_mask(t)
    for sec, g in t.groupby("section"):
        okk = ok[g.index]
        p(f"\n{sec}: {int(okk.sum())} of {len(g)} cells pass (dev n >= 100, |excess over P(next | last)| >= 5, CI excludes 0, "
          f"holdout same sign)")
        q = g[okk].assign(a=g["dev excess"].abs()).sort_values("a", ascending=False)
        if len(q):
            p(q[["what", "dev n", "dev excess", "hold n", "hold excess"]].round(1).head(25).to_string(index=False))
        big = g[(g["dev n"] >= 100)]
        p(f"  cells with dev n >= 100: {len(big)}; median |excess| {big['dev excess'].abs().median():.1f} pts, "
          f"share with CI excluding 0: {100*(np.sign(big._lo) == np.sign(big._hi)).mean():.0f}% (5% expected by chance)")


def day_paths(s):
    p("\n" + "=" * 130 + "\n4.3b DAY PATHS  Asia -> London -> NY AM -> NY PM, dev (holdout share alongside)")
    w = s.pivot(index="sess", columns="name", values="shape")[NAMES].dropna()
    per = s.groupby("sess").period.first().reindex(w.index)
    for lab, f in (("3 groups: T = trend, J = rejection, R = range (rotation / inside / expansion)", lambda x: GROUP[x]),
                   ("full shapes", lambda x: x)):
        g = w.map(f)
        key = g.agg(" > ".join, axis=1)
        dv = key[per == "dev"]; ho = key[per == "holdout"]; gd = g[per == "dev"]
        obs = dv.value_counts()
        sims = []
        for _ in range(300):
            sh = pd.DataFrame({c: RNG.permutation(gd[c].to_numpy()) for c in NAMES})
            sims.append(sh.agg(" > ".join, axis=1).value_counts())
        S = pd.concat(sims, axis=1).fillna(0)
        exp = S.mean(1).reindex(obs.index).fillna(0)
        pct = (S.reindex(obs.index).fillna(0).T.to_numpy() < obs.to_numpy()).mean(0) * 100
        t = pd.DataFrame({"dev n": obs, "dev %": 100 * obs / len(dv), "expected %": 100 * exp / len(dv),
                          "obs / exp": obs / exp.replace(0, np.nan), "shuffles below obs %": pct,
                          "hold %": 100 * ho.value_counts().reindex(obs.index).fillna(0) / len(ho)})
        p(f"\n{lab}: {len(dv)} dev days, {obs.size} distinct paths")
        p("Most common:\n" + t.head(15).round(2).to_string())
        sig = t[(t["dev n"] >= 30) & ((t["shuffles below obs %"] >= 99.5) | (t["shuffles below obs %"] <= 0.5))]
        sig = sig.assign(a=(np.log(sig["obs / exp"])).abs()).sort_values("a", ascending=False)
        p(f"\nPaths (dev n >= 30) more or less common than unrelated sessions would give (outside 99% of shuffles): {len(sig)}")
        if len(sig):
            p(sig.drop(columns="a").head(20).round(2).to_string())


# ------------------------------------------------------------------------------------------------------ 4.5
def rw_days(sym, s):
    """Random-walk days: each session's intraday variance pattern, scaled to its median dev range in %."""
    from research.scripts.build_15y import load_15y
    from research.stats.session_timing import session_arrays, var_profile, simulate
    df = load_15y(sym)
    SESS = [("Asia", 1140, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020)]
    hi, lo, cl = [], [], []
    base = 0.0
    for nm, a, b in SESS:
        arr, meta = session_arrays(df, nm, a, b)
        sim, _ = simulate(var_profile(arr, meta))
        h = np.nanmax(sim["h"], 1); l = np.nanmin(sim["l"], 1); c = sim["c"][:, -1]
        scale = s[(s.name == nm) & (s.period == "dev")].rng_pct.median() / np.median(h - l)
        hi.append(base + h * scale); lo.append(base + l * scale); cl.append(base + c * scale)
        base = base + c * scale
    return np.array(hi).T, np.array(lo).T, np.array(cl).T          # (n, 4), relative to the Asia open, in %


def day_tables(H, L, C, label):
    """H, L, C: (n, 4) session high / low / close in a common unit. Returns which-session tables and decision-point odds."""
    hs = H.argmax(1); ls = L.argmin(1)
    out = {"high": np.bincount(hs, minlength=4) / len(hs), "low": np.bincount(ls, minlength=4) / len(ls),
           "both": pd.crosstab(pd.Categorical(hs, range(4)), pd.Categorical(ls, range(4)), normalize=True, dropna=False).to_numpy()}
    dp = []
    for k in (1, 2, 3):                                    # after Asia (02:00), London (08:00), NY AM (12:00)
        hi0, lo0, c0 = H[:, :k].max(1), L[:, :k].min(1), C[:, k - 1]
        pos = (c0 - lo0) / np.where(hi0 > lo0, hi0 - lo0, np.nan)
        third = np.select([pos < 1 / 3, pos > 2 / 3], ["bottom third", "top third"], "middle")
        up = C[:, k - 1] > (C[:, k - 2] if k > 1 else 0)
        nh = H[:, k:].max(1) > hi0; nl = L[:, k:].min(1) < lo0
        for th in ["bottom third", "middle", "top third"]:
            for d_, dm in (("last session up", up), ("last session down", ~up), ("any", np.ones_like(up))):
                m = (third == th) & dm
                dp.append({"at": ["02:00", "08:00", "12:00"][k - 1], "price in day range": th, "last": d_, label + " n": int(m.sum()),
                           label + " new high %": 100 * nh[m].mean(), label + " new low %": 100 * nl[m].mean()})
    return out, pd.DataFrame(dp)


def day_high_low(sym, s):
    p("\n" + "=" * 130 + "\n4.5 WHERE THE DAY'S HIGH AND LOW ARE MADE (day = Asia open -> NY PM close)")
    w = {c: s.pivot(index="sess", columns="name", values=c)[NAMES] for c in ["h", "l", "c", "o"]}
    ok = pd.concat(w.values(), axis=1).notna().all(1)
    per = s.groupby("sess").period.first().reindex(ok.index)
    rH, rL, rC = rw_days(sym, s)
    rw, rwdp = day_tables(rH, rL, rC, "RW")
    res = {}
    for pr in ["dev", "holdout"]:
        m = ok & (per == pr)
        o0 = w["o"]["Asia"][m].to_numpy()[:, None]
        H, L, C = [(w[c][m].to_numpy() / o0 - 1) * 100 for c in "hlc"]
        res[pr] = day_tables(H, L, C, pr)
    t = pd.DataFrame({"high dev %": 100 * res["dev"][0]["high"], "high hold %": 100 * res["holdout"][0]["high"],
                      "high RW %": 100 * rw["high"], "low dev %": 100 * res["dev"][0]["low"],
                      "low hold %": 100 * res["holdout"][0]["low"], "low RW %": 100 * rw["low"]}, index=NAMES)
    p("\na. Which session makes the day's high / low:\n" + t.round(1).to_string())
    for lab, M in (("dev", res["dev"][0]["both"]), ("random walk", rw["both"])):
        p(f"\nHigh session (rows) x low session (columns), {lab}, % of days:\n" +
          pd.DataFrame(100 * M, index=NAMES, columns=NAMES).round(1).to_string())
    oe = pd.DataFrame(res["dev"][0]["both"] / rw["both"], index=NAMES, columns=NAMES)
    p("\nObserved / random walk:\n" + oe.round(2).to_string())
    d = res["dev"][1].merge(res["holdout"][1], on=["at", "price in day range", "last"]).merge(rwdp, on=["at", "price in day range", "last"])
    for k in ("high", "low"):
        d[f"{k} edge dev"] = d[f"dev new {k} %"] - d[f"RW new {k} %"]
        d[f"{k} edge hold"] = d[f"holdout new {k} %"] - d[f"RW new {k} %"]
    p("\nb. At each decision point: P(a later session makes a new day high / low), data vs random walk (pts):")
    cols = ["at", "price in day range", "last", "dev n", "dev new high %", "RW new high %", "high edge dev", "high edge hold",
            "dev new low %", "RW new low %", "low edge dev", "low edge hold"]
    p(d[cols].round(1).to_string(index=False))


# ------------------------------------------------------------------------------------------------------ 4.6
def links(s):
    p("\n" + "=" * 130 + "\n4.6 SIZE AND DIRECTION LINKS between sessions")
    s = s.sort_values(["sess", "slot"]).copy()
    s["lr"] = np.log(s.rng_atr)
    s["lr_dt"] = np.log(s.rng_pct) - np.log(s.groupby("name").rng_pct.transform(lambda x: x.shift(1).rolling(20, min_periods=15).median()))
    s["up"] = (s.c > s.o).astype(float).where(s.c != s.o)
    W = {c: s.pivot(index="sess", columns="name", values=c)[NAMES] for c in ["lr", "lr_dt", "up"]}
    per = s.groupby("sess").period.first()
    for c in W:
        W[c]["prior NY PM"] = W[c]["NY PM"].shift(1)
    pairs = [("prior NY PM", "Asia")] + [(a, b) for i, a in enumerate(NAMES) for b in NAMES[i + 1:]]
    rows = []
    for a, b in pairs:
        r = {"pair": f"{a} -> {b}"}
        for pr in ["dev", "holdout"]:
            m = per == pr
            for c, lab in (("lr", "size corr"), ("lr_dt", "size corr, regime removed")):
                x = W[c].loc[m, [a, b]].dropna()
                r[f"{lab} {pr}"] = np.corrcoef(x[a], x[b])[0, 1]
            x = W["up"].loc[m, [a, b]].dropna()
            same = (x[a] == x[b]).astype(float)
            r[f"same direction % {pr}"] = 100 * same.mean()
            if pr == "dev":
                lo, hi = boot_ci(x.index.to_numpy(), same.to_numpy())
                r["dev CI"] = f"[{100*lo:.1f}, {100*hi:.1f}]"
        rows.append(r)
    t = pd.DataFrame(rows).set_index("pair")
    p("\na. Size: correlation of log(range / ATR); 'regime removed' = log(range / the session's own last-20 median)")
    p(t[[c for c in t.columns if c.startswith("size")]].round(3).to_string())
    p("\nb. Direction: both sessions close the same way (50% = unrelated)")
    p(t[["same direction % dev", "dev CI", "same direction % holdout"]].round(1).to_string())


def cand_mask(t):
    return ((t["dev n"] >= 100) & (t["dev excess"].abs() >= 5) & (np.sign(t._lo) == np.sign(t._hi)) & (t["hold n"] >= 40)
            & (np.sign(t["hold excess"]) == np.sign(t["dev excess"])))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--symbol", default="nq"); a = ap.parse_args()
    s = pd.read_parquet(OUT / f"session_profiles_{a.symbol}.parquet")
    s = s[s.period.isin(["dev", "holdout"]) & (s.rng > 0)].reset_index(drop=True)
    TXT.append(__doc__)
    p(f"\nSYMBOL {a.symbol.upper()}: {s.sess.nunique()} days, {len(s)} sessions (dev + holdout)")
    two_step(s)
    day_paths(s)
    day_high_low(a.symbol, s)
    links(s)
    (OUT / f"session_profiles_phase3_{a.symbol}.txt").write_text("\n".join(TXT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
