"""
VIX/VIX3M regime splits, checked against the plan's six rules. NQ, with ES and gold for rule 5.

    python3 research/stats/session_regime_rules.py

Regime   VIX / VIX3M at the last close before the session's trading day (session_profiles.add_regime; cut points fixed in
         phase 1, before any of this): calm < 0.9, normal 0.9-1, stressed >= 1 (curve inverted). Also "not calm"
         (>= 0.9, normal + stressed together), because the stressed group is small: about 35 sessions of each type in
         the holdout, under rule 1's 40, so no single-session stressed row can pass on its own.
         All four sessions of a trading day share one regime value.
Families (each row's "excess" is per session, in points):
  A  regime effect   the session's own shape / size third / direction in the regime, vs that session's dev rate over
                     ALL regimes. "Does the regime change how sessions look?"
  B  drift           close in the bottom third after the high came first, and top third after the low came first, vs a
                     driftless random walk with the session's volatility pattern (session_timing.simulate).
                     "Does 'up moves hold, down moves get bought' change with the regime?"
  C  phase-2 links   every phase-2 row (shape / size transitions, direction, level touches vs the mirror, break vs
                     sweep), recomputed inside the regime with the regime's own base rates.
                     "Does a link hold (or appear) inside one regime?"
Rules (plan section 5): 1 dev n >= 100, holdout n >= 40; 2 |dev excess| >= 5 pts, holdout same sign; 3 dev 95% block-
bootstrap interval excludes 0; 4 touches are already vs the mirror / random walk; 5 same sign on ES or gold with its own
interval excluding 0; 6 same sign under every alternative shape definition (rows that use rule-based shapes only).
Also shown: the same row over all regimes ("all"), and "regime adds" = regime excess - all-regime excess.
OOT (2025-07-10 -> 2026-11-24) is reported, not used to choose; it was already looked at once.
Output: research/output/session_regime_rules.txt and session_regime_rules.csv (every row)
"""
import re
import sys
import warnings
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
import research.stats.session_profiles as SP
import research.stats.session_profiles_p2 as P2

OUT = ROOT / "research" / "output"
NAMES = SP.NAMES
SHAPES = SP.SHAPES
REGIMES = {"calm": lambda r: r == "calm (<0.9)", "normal": lambda r: r == "normal (0.9-1)",
           "stressed": lambda r: r == "stressed (>=1)", "not calm": lambda r: r.isin(["normal (0.9-1)", "stressed (>=1)"]),
           "all": lambda r: r.notna()}
ALT = [("trend .50", {"trend_er": .5}), ("trend .70", {"trend_er": .7}), ("wick .67", {"wick": .67}),
       ("wick .80", {"wick": .8}), ("inside/expansion first", {"relational_first": True})]
SHAPE_WORDS = ("trend", "inside", "expansion", "rejection", "rotation")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 80)
ORIG = P2.stat


def stat(df, ex, label, section, extra=None):
    r = ORIG(df, ex, label, section, extra)
    d = df.assign(_x=ex).dropna(subset=["_x"]); o = d[d.period == "oot"]._x
    r["OOT n"] = len(o); r["OOT excess"] = 100 * o.mean() if len(o) else np.nan
    return r


P2.stat = stat


def load(sym, alt=None):
    s = pd.read_parquet(OUT / f"session_profiles_{sym}.parquet").sort_values(["sess", "slot"]).reset_index(drop=True)
    if alt:
        s["shape"] = SP.shape(s, **alt)
    s["prev_ok"] = np.r_[False, np.diff(s.k.to_numpy()) == 1]
    return s


def rw_drift(sym):
    from research.scripts.build_15y import load_15y
    from research.stats.session_timing import session_arrays, var_profile, simulate, features
    df = load_15y(sym)
    out = {}
    for nm, a, b in [("Asia", 1140, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020)]:
        arr, meta = session_arrays(df, nm, a, b)
        sim, sm = simulate(var_profile(arr, meta))
        R = features(sim, sm, tick=0.0)
        out[nm] = {"high": (R.close_loc[R["first"] == "high first"] < 1 / 3).mean(),
                   "low": (R.close_loc[R["first"] == "low first"] > 2 / 3).mean()}
    return out


def family_a(s):
    dev = s[s.period == "dev"]
    for nm in NAMES:
        z0 = s[s.name == nm]; d0 = dev[dev.name == nm]
        for reg, f in REGIMES.items():
            z = z0[f(z0.regime)]
            for sh in SHAPES:
                P2.stat(z, (z["shape"] == sh).astype(float) - (d0["shape"] == sh).mean(), f"{nm}: is {sh}", f"A shape|{reg}")
            for sz in ("small", "big"):
                ok = z["size"].notna()
                P2.stat(z, ((z["size"] == sz).astype(float) - (d0["size"] == sz).mean()).where(ok), f"{nm}: is {sz}", f"A size|{reg}")
            P2.stat(z, (z.dir == 1).astype(float) - (d0.dir == 1).mean(), f"{nm}: closes up", f"A direction|{reg}")


def family_b(s, rw):
    for nm in NAMES + ["all sessions"]:
        z0 = s if nm == "all sessions" else s[s.name == nm]
        for reg, f in REGIMES.items():
            z = z0[f(z0.regime)]
            ch = z.name.map({k: v["high"] for k, v in rw.items()}); cl = z.name.map({k: v["low"] for k, v in rw.items()})
            P2.stat(z, ((z.clv < 1 / 3).astype(float) - ch).where(z["first"] == "high"),
                    f"{nm}: high first -> closes in bottom third (vs random walk)", f"B drift|{reg}")
            P2.stat(z, ((z.clv > 2 / 3).astype(float) - cl).where(z["first"] == "low"),
                    f"{nm}: low first -> closes in top third (vs random walk)", f"B drift|{reg}")


def family_c(s):
    pr_all = P2.pairs(s)
    pr_all["p_mid"] = (pr_all.p_h + pr_all.p_l) / 2
    for reg, f in REGIMES.items():
        if reg == "all":
            continue
        pr = pr_all[f(pr_all.regime)].reset_index(drop=True)
        ss = s[f(s.regime)].reset_index(drop=True)
        n0 = len(P2.TESTED)
        P2.transitions(pr, []); P2.levels(ss, pr, [])
        for r in P2.TESTED[n0:]:
            r["section"] = f"C {r['section']}|{reg}"
    # all regimes, for comparison (same code, whole sample)
    n0 = len(P2.TESTED)
    P2.transitions(pr_all, []); P2.levels(s, pr_all, [])
    for r in P2.TESTED[n0:]:
        r["section"] = f"C {r['section']}|all"


def run(sym, alt=None, rw=None, families="ABC"):
    P2.TESTED.clear()
    s = load(sym, alt)
    if "A" in families:
        family_a(s)
    if "B" in families:
        family_b(s, rw)
    if "C" in families:
        family_c(s)
    t = pd.DataFrame(P2.TESTED)
    t["family"] = t.section.str.split("|").str[0]
    t["regime"] = t.section.str.split("|").str[1]
    return t


def ci_sign(lo, hi):
    return np.where(lo > 0, 1, np.where(hi < 0, -1, 0))


def main():
    key = ["family", "regime", "what"]
    rw = {sym: rw_drift(sym) for sym in ("nq", "es", "gc")}
    print("random walk done", file=sys.stderr)
    t = run("nq", rw=rw["nq"])
    print("nq done", len(t), file=sys.stderr)
    t["sign"] = np.sign(t["dev excess"])
    for sym in ("es", "gc"):
        o = run(sym, rw=rw[sym])
        o[f"{sym.upper()} excess"] = o["dev excess"]; o[f"{sym}_ok"] = ci_sign(o._lo, o._hi)
        t = t.merge(o[key + [f"{sym.upper()} excess", f"{sym}_ok"]], on=key, how="left")
        print(sym, "done", file=sys.stderr)
    alls = t[t.regime == "all"][["family", "what", "dev excess"]].rename(columns={"dev excess": "all-regime excess"})
    t = t.merge(alls, on=["family", "what"], how="left")
    t["regime adds"] = t["dev excess"] - t["all-regime excess"]
    t["rule1"] = (t["dev n"] >= 100) & (t["hold n"] >= 40)
    t["rule2"] = (t["dev excess"].abs() >= 5) & (np.sign(t["hold excess"]) == t.sign)
    t["rule3"] = ci_sign(t._lo, t._hi) == t.sign
    t["rule5"] = ((np.sign(t["ES excess"]) == t.sign) & (t.es_ok == t.sign)) | ((np.sign(t["GC excess"]) == t.sign) & (t.gc_ok == t.sign))
    uses_shape = t.what.str.contains("|".join(SHAPE_WORDS))
    t["rule6"] = True
    cand = t.rule1 & t.rule2 & t.rule3
    for lab, kw in ALT:
        a = run("nq", alt=kw, rw=rw["nq"], families="AC")[key + ["dev excess"]].rename(columns={"dev excess": lab})
        t = t.merge(a, on=key, how="left")
        t["rule6"] &= ~uses_shape | (np.sign(t[lab]) == t.sign)
        print(lab, "done", file=sys.stderr)
    t["uses shape"] = uses_shape
    t["final"] = cand & t.rule5 & t.rule6
    t["OOT same sign"] = np.sign(t["OOT excess"]) == t.sign
    # a regime row is NEW information only if it differs from the all-regime row
    t["new"] = t["final"] & (t.regime != "all") & ((t["regime adds"].abs() >= 5) | ~t.merge(
        t[t.regime == "all"][["family", "what", "final"]].rename(columns={"final": "all final"}), on=["family", "what"], how="left")["all final"].fillna(False).to_numpy())
    t.drop(columns=["_lo", "_hi", "sign"]).round(2).to_csv(OUT / "session_regime_rules.csv", index=False)

    cols = ["what", "regime", "dev n", "dev excess", "dev 95% CI", "hold n", "hold excess", "OOT n", "OOT excess",
            "ES excess", "GC excess", "all-regime excess", "regime adds"]
    txt = [__doc__]
    reg = t[t.regime != "all"]
    txt.append("ROWS TESTED (regime rows, NQ): " + ", ".join(f"{f} {n}" for f, n in reg.groupby("family").size().items())
               + f"; total {len(reg)}")
    txt.append("Rule 1 alone, per regime (rows with dev n >= 100 and holdout n >= 40):\n"
               + reg.groupby("regime").rule1.agg(["sum", "size"]).to_string())
    txt.append("\nPass rules 1-3 / all six, per regime and family:\n" + reg.assign(r123=cand[reg.index]).groupby(["family", "regime"])
               [["r123", "final", "new"]].sum().to_string())
    for fam in sorted(reg.family.unique()):
        f = reg[reg.final & (reg.family == fam)].copy()
        f["abs"] = f["regime adds"].abs()
        txt.append("\n" + "=" * 140 + f"\n{fam}: rows passing all six rules ({len(f)}), new = differs from all regimes by >= 5 pts "
                   "or does not pass over all regimes\n")
        if len(f):
            txt.append(f.sort_values(["new", "abs"], ascending=False)[cols + ["new", "OOT same sign"]].round(1).to_string(index=False))
    b = t[t.family == "B drift"]
    txt.append("\n" + "=" * 140 + "\nB drift, every regime (excess vs random walk, points; negative on 'high first' rows = down moves bought):\n"
               + b[["what", "regime", "dev n", "dev excess", "dev 95% CI", "hold n", "hold excess", "OOT n", "OOT excess",
                    "ES excess", "GC excess", "final"]].round(1).to_string(index=False))
    (OUT / "session_regime_rules.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print("\n".join(txt[1:]))


if __name__ == "__main__":
    main()
