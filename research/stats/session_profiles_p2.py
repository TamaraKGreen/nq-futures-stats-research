"""
Session profile study - phase 2: transitions (plan 4.2) and levels between sessions (plan 4.4).

    python3 research/stats/session_profiles_p2.py [--symbol nq]

Uses the session table from session_profiles.py (rebuilt if the cache is missing). Discovery on dev (to 2022);
holdout (2023 -> 2025-07-09) shown next to it for every row. OOT is not used.

Every stat is the average "excess" over a benchmark, per session:
  transitions      1[next shape = X] - P(X) for that session in dev          (benchmark: the session's own base rate)
  level touches    1[touched] - mirror, mirror = 0.5 x 1[up move >= d] + 0.5 x 1[down move >= d]: the same session's
                   up and down moves from its open, applied to the level's distance d with the direction taken away.
                   Excess > 0 = price went to the level more often than its size alone explains (a pull).
                   Note NQ's upward drift adds a little to every level above the open.
  break vs sweep   1[closed beyond the level | touched it] - 0.5. For a driftless random walk, a price that has
                   touched a level closes beyond it half the time.
95% CI by block bootstrap (blocks of 20 trading days).

A row is a CANDIDATE if: dev n >= 100, |dev excess| >= 5 points, the dev CI excludes 0, holdout n >= 40 and the holdout
excess has the same sign. The count of rows tested is printed with the candidates, so luck can be judged.
"""
import argparse
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.stats.session_profiles import build, CACHE, NAMES, SHAPES, OUT

pd.set_option("display.width", 260); pd.set_option("display.max_rows", 600); pd.set_option("display.max_columns", 40)
RNG = np.random.default_rng(3)
SIZES = ["small", "normal", "big"]
TESTED = []                                                    # every row computed, for the candidate list


def boot_ci(sess, x, B=600):
    blk = pd.factorize(sess)[0] // 20; nb = blk.max() + 1
    s = np.bincount(blk, x, nb); n = np.bincount(blk, None, nb)
    idx = RNG.integers(0, nb, (B, nb))
    m = s[idx].sum(1) / np.maximum(n[idx].sum(1), 1)
    return np.percentile(m, [2.5, 97.5])


def stat(df, ex, label, section, extra=None):
    """df rows with sess, period; ex = per-row excess (array, NaN = not applicable)."""
    d = df.assign(_x=ex).dropna(subset=["_x"])
    dv, ho = d[d.period == "dev"], d[d.period == "holdout"]
    r = {"section": section, "what": label, "dev n": len(dv), "dev excess": 100 * dv._x.mean() if len(dv) else np.nan}
    if len(dv) >= 30:
        lo, hi = boot_ci(dv.sess.to_numpy(), dv._x.to_numpy())
        r["dev 95% CI"] = f"[{100*lo:+.1f}, {100*hi:+.1f}]"; r["_lo"], r["_hi"] = lo, hi
    else:
        r["dev 95% CI"] = ""; r["_lo"] = r["_hi"] = np.nan
    r["hold n"] = len(ho); r["hold excess"] = 100 * ho._x.mean() if len(ho) else np.nan
    if extra:
        r.update(extra(dv, ho))
    TESTED.append(r)
    return r


def show(rows, cols=None):
    t = pd.DataFrame(rows)
    keep = [c for c in t.columns if not c.startswith("_") and c != "section"]
    return t[cols or keep].round(1).to_string(index=False)


def pairs(s):
    """One row per session that directly follows the previous one, with the previous session's fields as p_*."""
    i = np.flatnonzero(s.prev_ok.to_numpy())
    cur = s.iloc[i].reset_index(drop=True)
    prv = s.iloc[i - 1].reset_index(drop=True)
    for c in ["name", "shape", "size", "dir", "h", "l", "o", "c", "mid", "rng", "er", "clv"]:
        cur["p_" + c] = prv[c].to_numpy()
    cur["link"] = cur.p_name + " -> " + cur.name
    return cur


def mirror(o, h, l, level):
    """Touch indicator and direction-free benchmark for a level at a signed distance from the session open."""
    up, dn = h - o, o - l
    d = (level - o).abs()
    above = level >= o
    touched = np.where(above, h >= level, l <= level).astype(float)
    bench = 0.5 * (up >= d) + 0.5 * (dn >= d)
    return touched, bench


# ---------------------------------------------------------------------------------------------------- 4.2
def transitions(pr, out):
    p = out.append
    links = [f"{a} -> {b}" for a, b in zip(["NY PM"] + NAMES[:-1], NAMES)]
    dev = pr[pr.period == "dev"]
    p("\n" + "=" * 130 + "\n4.2 TRANSITIONS - next session's shape given the previous session's shape\n")
    p("Cells: P(next shape | previous shape) in dev, in %. Bold idea: compare each cell with the 'base' row "
      "(the next session's own rate). Lifts that pass the candidate rules are listed at the end.")
    for lk in links:
        z = dev[dev.link == lk]
        t = pd.crosstab(z.p_shape, z["shape"], normalize="index").reindex(index=SHAPES, columns=SHAPES) * 100
        t.loc["base"] = z["shape"].value_counts(normalize=True).reindex(SHAPES) * 100
        t["n"] = z.groupby("p_shape").size().reindex(SHAPES).tolist() + [len(z)]
        p(f"\n{lk}  (dev)"); p(t.round(1).to_string())
    p("\n" + "-" * 130 + "\nSIZE -> SIZE  (P(next size | previous size), dev, %)")
    for lk in links:
        z = dev[(dev.link == lk) & dev["size"].notna() & dev.p_size.notna()]
        t = pd.crosstab(z.p_size, z["size"], normalize="index").reindex(index=SIZES, columns=SIZES) * 100
        t["n"] = z.groupby("p_size").size().reindex(SIZES)
        p(f"\n{lk}"); p(t.round(1).to_string())

    # dependence strength: Cramer's V vs shuffled
    p("\n" + "-" * 130 + "\nHOW STRONGLY IS THE NEXT SESSION TIED TO THE PREVIOUS ONE?  Cramer's V (0 = unrelated), dev, "
      "vs the 99th percentile of 200 shuffles")
    rows = []
    for lk in links:
        z = dev[dev.link == lk].dropna(subset=["size", "p_size"])
        r = {"link": lk}
        for a, b, lab in [("p_shape", "shape", "shape->shape"), ("p_size", "size", "size->size"),
                          ("p_dir", "dir", "direction->direction")]:
            v = cramers_v(z[a], z[b])
            sh = [cramers_v(z[a], z[b].sample(frac=1, random_state=k).to_numpy()) for k in range(200)]
            r[lab] = round(v, 3); r[lab + " 99% null"] = round(np.percentile(sh, 99), 3)
        rows.append(r)
    p(pd.DataFrame(rows).to_string(index=False))

    # lift rows for the candidate scan: shape->shape, size->size, size->shape, shape x size -> shape
    base = {(nm, sh): (dev[dev.name == nm]["shape"] == sh).mean() for nm in NAMES for sh in SHAPES}
    bsz = {(nm, sz): (dev[dev.name == nm]["size"] == sz).mean() for nm in NAMES for sz in SIZES}
    for lk in links:
        z = pr[pr.link == lk]; nm = lk.split(" -> ")[1]
        for sh in SHAPES:
            ex = (z["shape"] == sh).astype(float) - base[nm, sh]
            for ps in SHAPES:
                stat(z[z.p_shape == ps], ex[z.p_shape == ps], f"{lk}: prev {ps} -> next {sh}", "4.2 shape")
            for pz in SIZES:
                stat(z[z.p_size == pz], ex[z.p_size == pz], f"{lk}: prev {pz} -> next {sh}", "4.2 size->shape")
        for sz in SIZES:
            ex = (z["size"] == sz).astype(float).where(z["size"].notna()) - bsz[nm, sz]
            for pz in SIZES:
                stat(z[z.p_size == pz], ex[z.p_size == pz], f"{lk}: prev {pz} -> next {sz}", "4.2 size")
            for ps in SHAPES:
                stat(z[z.p_shape == ps], ex[z.p_shape == ps], f"{lk}: prev {ps} -> next {sz}", "4.2 shape->size")
        # direction continuation after trends / rejections
        same = (z.dir == z.p_dir).astype(float) - 0.5
        for ps in ["trend up", "trend down", "rejection up", "rejection down"]:
            stat(z[z.p_shape == ps], same[z.p_shape == ps], f"{lk}: prev {ps} -> next closes same direction", "4.2 direction")


def cramers_v(a, b):
    t = pd.crosstab(np.asarray(a), np.asarray(b)).to_numpy().astype(float)
    n = t.sum(); e = t.sum(1, keepdims=True) * t.sum(0, keepdims=True) / n
    chi2 = ((t - e) ** 2 / np.where(e > 0, e, 1)).sum()
    k = min(t.shape) - 1
    return np.sqrt(chi2 / n / k) if k > 0 else np.nan


# ---------------------------------------------------------------------------------------------------- 4.4
def levels(s, pr, out):
    p = out.append
    p("\n" + "=" * 130 + "\n4.4 LEVELS BETWEEN SESSIONS\n")

    # A. previous session's levels: touch vs mirror, and break vs sweep
    p("A. The PREVIOUS session's levels. touch % = actual; mirror % = what the same-size move with the direction "
      "removed would give; excess = touch - mirror.\n   close beyond % = of the sessions that touched the level, "
      "share that closed beyond it (random walk: 50%).")
    rows = []
    for nm in NAMES:
        z = pr[pr.name == nm]
        lk = z.link.iloc[0]
        for lev, col in [("prev high", "p_h"), ("prev low", "p_l"), ("prev mid", "p_mid"), ("prev open", "p_o")]:
            t, b = mirror(z.o, z.h, z.l, z[col])
            r = stat(z, t - b, f"{lk}: touches {lev}", "4.4A touch",
                     extra=lambda dv, ho, t=t, b=b, z=z: {"touch %": 100 * t[z.period == "dev"].mean(),
                                                          "mirror %": 100 * b[z.period == "dev"].mean()})
            rows.append(r)
        for lev, col, sgn in [("prev high", "p_h", 1), ("prev low", "p_l", -1)]:
            touched = (z.h >= z[col]) if sgn > 0 else (z.l <= z[col])
            beyond = ((z.c > z[col]) if sgn > 0 else (z.c < z[col])).astype(float) - 0.5
            ex = beyond.where(touched & ((z.o < z[col]) if sgn > 0 else (z.o > z[col])))   # opened inside, then took it
            r = stat(z, ex, f"{lk}: took {lev} from inside -> closes beyond it", "4.4A break",
                     extra=lambda dv, ho: {"close beyond %": 50 + 100 * dv._x.mean()})
            rows.append(r)
    p(show(rows, ["what", "dev n", "touch %", "mirror %", "close beyond %", "dev excess", "dev 95% CI", "hold n", "hold excess"]))

    # A2. by previous shape (does the previous session's profile change the pull to its own levels?)
    p("\nA2. Same, split by the PREVIOUS session's shape (excess over mirror, or over 50% for close-beyond), dev | holdout")
    rows = []
    for nm in NAMES:
        z = pr[pr.name == nm]; lk = z.link.iloc[0]
        th, bh = mirror(z.o, z.h, z.l, z.p_h); tl, bl = mirror(z.o, z.h, z.l, z.p_l)
        tm, bm = mirror(z.o, z.h, z.l, z.p_mid)
        for ps in SHAPES:
            m = z.p_shape == ps
            r = {"link": lk, "prev shape": ps, "n": int((m & (z.period == "dev")).sum())}
            for lab, t, b in [("prev high", th, bh), ("prev low", tl, bl), ("prev mid", tm, bm)]:
                x = stat(z[m], (t - b)[m], f"{lk}: prev {ps} -> touches {lab}", "4.4A2 touch")
                r[f"{lab} touch-mirror dev"] = x["dev excess"]; r[f"{lab} hold"] = x["hold excess"]
            rows.append(r)
    p(pd.DataFrame(rows).round(1).to_string(index=False))

    # B. earlier sessions of the same futures day
    p("\nB. EARLIER SESSIONS OF THE SAME DAY: does a later session go to an earlier session's high / low more than its "
      "size explains?")
    w = s.pivot_table(index="sess", columns="name", values=["o", "h", "l", "c"], aggfunc="first")
    rows = []
    for later, earlier in [("NY AM", "Asia"), ("NY PM", "Asia"), ("NY PM", "London")]:
        z = s[s.name == later].set_index("sess")
        eh, el = w[("h", earlier)].reindex(z.index), w[("l", earlier)].reindex(z.index)
        zz = z.reset_index()
        for lab, lev in [(f"{earlier} high", eh), (f"{earlier} low", el)]:
            lev = lev.to_numpy()
            ok = ~np.isnan(lev)
            t, b = mirror(zz.o, zz.h, zz.l, pd.Series(lev))
            ex = pd.Series(np.where(ok, t - b, np.nan))
            rows.append(stat(zz, ex, f"{later}: touches {lab}", "4.4B touch",
                             extra=lambda dv, ho, t=t, b=b, zz=zz, ok=ok: {
                                 "touch %": 100 * t[(zz.period == "dev") & ok].mean(),
                                 "mirror %": 100 * b[(zz.period == "dev") & ok].mean()}))
    p(show(rows, ["what", "dev n", "touch %", "mirror %", "dev excess", "dev 95% CI", "hold n", "hold excess"]))

    # C. combined patterns: how London treated Asia -> what NY AM does with London's and Asia's levels;
    #    how NY AM treated London -> NY PM
    p("\nC. COMBINED PATTERNS: what the previous session did to ITS previous session -> where the next session goes "
      "(touch - mirror, points)")
    for a, b_, c_ in [("Asia", "London", "NY AM"), ("London", "NY AM", "NY PM")]:
        rows = []
        zc = s[s.name == c_].set_index("sess")
        zb = s[s.name == b_].set_index("sess").reindex(zc.index)
        za = s[s.name == a].set_index("sess").reindex(zc.index)
        zz = zc.reset_index()
        pattern = zb.vs_prev.to_numpy()                       # what b did to a
        for lab, lev in [(f"{b_} high", zb.h), (f"{b_} low", zb.l), (f"{a} high", za.h), (f"{a} low", za.l)]:
            lev = pd.Series(lev.to_numpy())
            t, bb = mirror(zz.o, zz.h, zz.l, lev)
            ex = pd.Series(np.where(lev.notna(), t - bb, np.nan))
            for pat in ["took high only", "took low only", "took both", "inside"]:
                m = pd.Series(pattern == pat)
                x = stat(zz[m], ex[m], f"{b_} {pat} of {a} -> {c_} touches {lab}", "4.4C combo",
                         extra=lambda dv, ho, t=t, m=m, zz=zz: {"touch %": 100 * t[m & (zz.period == "dev")].mean()})
                rows.append({"pattern": f"{b_} {pat} of {a}", "level": lab, "dev n": x["dev n"],
                             "touch %": x.get("touch %"), "excess": x["dev excess"], "95% CI": x["dev 95% CI"],
                             "hold n": x["hold n"], "hold excess": x["hold excess"]})
        p(f"\n{c_} after {b_} vs {a}:")
        p(pd.DataFrame(rows).round(1).to_string(index=False))


# ---------------------------------------------------------------------------------------------------- candidates
def candidates(out, sym="nq"):
    p = out.append
    t = pd.DataFrame(TESTED)
    ok = ((t["dev n"] >= 100) & (t["dev excess"].abs() >= 5) & (np.sign(t._lo) == np.sign(t._hi))
          & (t["hold n"] >= 40) & (np.sign(t["hold excess"]) == np.sign(t["dev excess"])))
    c = t[ok].copy()
    c["abs"] = c["dev excess"].abs()
    p("\n" + "=" * 130 + f"\nCANDIDATES: {len(c)} of {len(t)} rows tested pass (dev n>=100, |excess|>=5 pts, CI excludes 0, "
      f"holdout same sign with n>=40)\n")
    for sec, g in c.sort_values("abs", ascending=False).groupby("section", sort=False):
        p(f"\n[{sec}]  {len(g)} of {(t.section == sec).sum()} tested")
        p(g[["what", "dev n", "dev excess", "dev 95% CI", "hold n", "hold excess"]].round(1).to_string(index=False))
    t.drop(columns=["_lo", "_hi"]).to_csv(OUT / ("session_profiles_phase2_all_rows" + ("" if sym == "nq" else "_" + sym) + ".csv"), index=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--symbol", default="nq"); a = ap.parse_args()
    path = Path(str(CACHE).format(sym=a.symbol))
    s = pd.read_parquet(path) if path.exists() else build(a.symbol)
    s = s[s.period != "oot"].reset_index(drop=True)            # OOT is not used in phase 2
    s["prev_ok"] = np.r_[False, np.diff(s.k.to_numpy()) == 1]
    pr = pairs(s)
    out = [__doc__]
    transitions(pr, out)
    levels(s, pr, out)
    candidates(out, a.symbol)
    txt = "\n".join(out)
    (OUT / f"session_profiles_phase2_{a.symbol}.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
