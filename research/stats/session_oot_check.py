"""
OUT-OF-TIME CHECK of the session study: every stat that survived dev (2010-06 -> 2022) and holdout (2023 -> 2025-07-09),
looked at ONCE on the untouched window 2025-07-10 -> 2026-11-24. Nothing is refitted or re-chosen here: the shape
groups, size thirds, base rates, model weights and forecast bands all come from dev, exactly as fixed before.

    python3 research/stats/session_profiles.py        # if the parquet cache is missing
    python3 research/stats/session_patterns.py        # labels OOT sessions with the dev shape groups
    python3 research/stats/session_oot_check.py

Checked
  A  Shape shares vs chance (random walk): early low-rally-hold and sell-off-recover more common, early high-sell-off
     rarer, NY AM flat-start late sell-off more common.
  B  High / low first: low first more often than a random walk; after the high comes first, the close is in the bottom
     third less often than a random walk would make it.
  C  Size clustering: P(next big | previous big) and P(next small | previous small) against the 1-in-3 base.
  D  Phase-2 candidates (one-step transitions and levels between sessions) - same rows, OOT excess.
  E  Sequence candidates ("if Asia / London do X, NY AM does Y") - same rows, OOT rate vs the dev base.
  F  Size forecast: fitted on dev, scored on OOT (miss, fit, band coverage, forecast thirds).
  G  The rotation claim (from session_rotation.py; it already reported OOT).
A row "holds" if the OOT effect has the same sign as in dev. With small OOT samples many true effects will miss
by chance, so for each block the share that holds is compared with 50% (what pure noise would give), and the
OOT size of the effect is shown next to the dev size.
Output: research/output/session_oot_check.txt
"""
import json
import sys
import warnings
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from math import comb

warnings.filterwarnings("ignore")
OUT = ROOT / "research" / "output"
NAMES = ["Asia", "London", "NY AM", "NY PM"]
pd.set_option("display.width", 230); pd.set_option("display.max_rows", 400); pd.set_option("display.max_colwidth", 90)
TXT = [__doc__]
SUMMARY = []
PAGE = {}          # OOT figures for the page (research/scripts/build_session_page.py)


def p(*a):
    s = " ".join(str(x) for x in a); TXT.append(s); print(s)


def held(dev_eff, oot_eff, oot_n, min_n=30):
    m = (oot_n >= min_n) & np.isfinite(oot_eff)
    same = (np.sign(dev_eff) == np.sign(oot_eff)) & m
    return int(same.sum()), int(m.sum())


def sign_line(label, k, n):
    pv = sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n if n else np.nan     # one-sided binomial vs 50%
    p(f"  -> {label}: {k} of {n} same sign in OOT ({100*k/max(n,1):.0f}%; noise would give ~50%, p = {pv:.3g})")
    SUMMARY.append((label, k, n, pv))


# ------------------------------------------------------------------------------------------------ A shapes
def shapes():
    p("\n" + "=" * 120 + "\nA. SHAPE SHARES vs A RANDOM WALK  (share in each period; x = share / random-walk share)")
    lab = pd.read_csv(OUT / "session_pattern_labels.csv")
    pat = json.load(open(OUT / "session_patterns.json"))
    rows = []
    for s in pat["sessions"]:
        z = lab[lab.session == s["name"]]
        for g in s["groups"]:
            o = z[z.period == "oot"]
            sh_o = (o["shape"] == g["shape"]).mean()
            rows.append({"session": s["name"], "shape": g["shape"], "RW %": 100 * g["rw_share"],
                         "dev %": 100 * g["dev_share"], "hold %": 100 * g["hold_share"], "OOT %": 100 * sh_o, "OOT n": len(o),
                         "dev x": g["dev_share"] / g["rw_share"], "OOT x": sh_o / g["rw_share"]})
    t = pd.DataFrame(rows)
    PAGE["shapes"] = {f"{r.session}|{r['shape']}": round(r["OOT %"] / 100, 4) for _, r in t.iterrows()}
    PAGE["shape_n"] = {s_: int(n) for s_, n in t.groupby("session")["OOT n"].first().items()}
    key = {"Early low, rally, hold": "more", "Sell-off, then recover": "more", "Early high, sell-off, base": "less"}
    t["claim"] = t["shape"].map(key)
    t.loc[(t.session == "NY AM") & (t["shape"] == "Flat start, then late sell-off"), "claim"] = "more"
    p(t.round(2).to_string(index=False))
    c = t[t.claim.notna()]
    ok = ((c.claim == "more") & (c["OOT x"] > 1)) | ((c.claim == "less") & (c["OOT x"] < 1))
    p("\nThe claimed shapes (more / less common than chance):")
    p(c.assign(holds=ok)[["session", "shape", "claim", "dev x", "OOT x", "holds"]].round(2).to_string(index=False))
    # pooled over sessions: the up-drift asymmetry as one number
    pool = c.groupby("shape")[["dev %", "OOT %", "RW %"]].mean()
    pool["dev x"] = pool["dev %"] / pool["RW %"]; pool["OOT x"] = pool["OOT %"] / pool["RW %"]
    p("\nAverage over the four sessions:\n" + pool.round(2).to_string())
    sign_line("A shapes beat / trail chance as claimed", int(ok.sum()), len(c))


# ------------------------------------------------------------------------------------------------ B timing
def timing(prof):
    p("\n" + "=" * 120 + "\nB. HIGH / LOW FIRST  (random-walk values from session_timing_nq.txt)")
    rw = {}
    for line in (OUT / "session_timing_nq.txt").read_text().splitlines():
        f = line.split()
        if len(f) >= 9 and f[0] in ("Asia", "London") and f[1] == "RW" or (len(f) >= 10 and " ".join(f[:2]) in ("NY AM", "NY PM") and f[2] == "RW"):
            nm = f[0] if f[1] == "RW" else " ".join(f[:2]); v = [float(x) for x in f[-6:]]
            rw.setdefault(nm, v)
    rows = []
    for nm in NAMES:
        for per in ["dev", "holdout", "oot"]:
            z = prof[(prof.name == nm) & (prof.period == per) & (prof.rng > 0)]
            lf, hf = z[z["first"] == "low"], z[z["first"] == "high"]
            rows.append({"session": nm, "period": per, "n": len(z), "low first %": 100 * (z["first"] == "low").mean(),
                         "RW low first %": rw[nm][0],
                         "high first -> close bottom third %": 100 * (hf.clv <= 1 / 3).mean(), "RW bottom third %": rw[nm][4],
                         "closes up %": 100 * (z.c > z.o).mean()})
    t = pd.DataFrame(rows)
    p(t.round(1).to_string(index=False))
    o = t[t.period == "oot"]
    k1 = int((o["low first %"] > o["RW low first %"]).sum()); k2 = int((o["high first -> close bottom third %"] < o["RW bottom third %"]).sum())
    p(f"\nOOT: low first more often than the random walk in {k1} of 4 sessions; close in bottom third after high-first "
      f"less often than the random walk in {k2} of 4.")
    sign_line("B high/low-first edges", k1 + k2, 8)


# ------------------------------------------------------------------------------------------------ C size clustering
def clustering(pr):
    p("\n" + "=" * 120 + "\nC. SIZE CLUSTERING  P(next size | previous size), %  (base = 1 in 3)")
    rows = []
    for lk, z in pr.dropna(subset=["size", "p_size"]).groupby("link", sort=False):
        for per in ["dev", "holdout", "oot"]:
            q = z[z.period == per]
            rows.append({"link": lk, "period": per, "n": len(q),
                         "big | prev big": 100 * (q[q.p_size == "big"]["size"] == "big").mean(),
                         "small | prev big": 100 * (q[q.p_size == "big"]["size"] == "small").mean(),
                         "small | prev small": 100 * (q[q.p_size == "small"]["size"] == "small").mean(),
                         "big | prev small": 100 * (q[q.p_size == "small"]["size"] == "big").mean()})
    t = pd.DataFrame(rows)
    p(t.round(1).to_string(index=False))
    o = t[t.period == "oot"]
    k = int((o["big | prev big"] > 33.3).sum() + (o["small | prev small"] > 33.3).sum()
            + (o["small | prev big"] < 33.3).sum() + (o["big | prev small"] < 33.3).sum())
    sign_line("C size clustering cells", k, 16)


# ------------------------------------------------------------------------------------------------ D phase 2
def phase2(prof):
    p("\n" + "=" * 120 + "\nD. PHASE-2 CANDIDATES (one-step transitions, levels between sessions): dev | holdout | OOT excess, points")
    import research.stats.session_profiles_p2 as P2
    orig = P2.stat

    def stat(df, ex, label, section, extra=None):           # phase 2's own stat, plus the OOT excess
        r = orig(df, ex, label, section, extra)
        d = df.assign(_x=ex).dropna(subset=["_x"]); o = d[d.period == "oot"]._x
        r["OOT n"] = len(o); r["OOT"] = 100 * o.mean() if len(o) else np.nan
        return r
    P2.stat = stat
    s = prof.sort_values(["sess", "slot"]).reset_index(drop=True)
    s["prev_ok"] = np.r_[False, np.diff(s.k.to_numpy()) == 1]
    pr = P2.pairs(s)
    P2.transitions(pr, []); P2.levels(s, pr, [])
    t = pd.DataFrame(P2.TESTED).rename(columns={"dev excess": "dev", "hold excess": "hold"})
    ok = ((t["dev n"] >= 100) & (t["dev"].abs() >= 5) & (np.sign(t._lo) == np.sign(t._hi)) & (t["hold n"] >= 40)
          & (np.sign(t["hold"]) == np.sign(t["dev"])))     # the phase-2 candidate rule, unchanged
    c = t[ok].assign(a=lambda d: d["dev"].abs()).sort_values("a", ascending=False)
    c["holds"] = np.where(c["OOT n"] < 30, "few", np.where(np.sign(c.OOT) == np.sign(c["dev"]), "yes", "NO"))
    p(c[["section", "what", "dev n", "dev", "hold n", "hold", "OOT n", "OOT", "holds"]].round(1).to_string(index=False))
    k, n = held(c["dev"].to_numpy(), c.OOT.to_numpy(), c["OOT n"].to_numpy())
    sign_line("D phase-2 candidates", k, n)
    for sec, g in c.groupby("section"):
        k, n = held(g["dev"].to_numpy(), g.OOT.to_numpy(), g["OOT n"].to_numpy())
        p(f"     {sec:22}: {k} of {n}")
    return pr


# ------------------------------------------------------------------------------------------------ E sequences
def sequences():
    p("\n" + "=" * 120 + "\nE. SEQUENCE CANDIDATES (if Asia / London do X ...): rate in dev | holdout | OOT vs the dev base")
    import research.stats.session_sequences as SQ
    seq = json.load(open(OUT / "session_sequences.json"))
    cand = pd.DataFrame(seq["candidates"])
    w = SQ.wide()
    w["period"] = w.period.map({"dev": "dev", "holdout": "x", "oot": "holdout"})     # table() reads 'holdout' as the check window
    res = []
    for target, prev, conds in SQ.specs():
        oc = SQ.outcomes_for(w, target.replace(" ", ""), prev.replace(" ", ""))
        res.append(SQ.table(w, target, conds, oc, "oot"))
    r = pd.concat(res)[["target", "condition", "value", "outcome", "hold n", "P hold"]].rename(columns={"hold n": "OOT n", "P hold": "P OOT"})
    PAGE["explorer"] = {f"{x.target}|{x.condition}|{x.value}|{x.outcome}": [int(x["OOT n"]), None if pd.isna(x["P OOT"]) else round(float(x["P OOT"]), 1)]
                        for _, x in r.iterrows()}
    c = cand.merge(r, on=["target", "condition", "value", "outcome"], how="left")
    c["OOT lift"] = c["P OOT"] - c["base"]
    c["kind"] = np.select([c.outcome.str.match(r"is (small|normal|big)$"), c.outcome.str.startswith("takes"),
                           c.outcome == "closes up"], ["size", "level", "direction"], "shape")
    c["holds"] = np.where(c["OOT n"].fillna(0) < 30, "few", np.where(np.sign(c["OOT lift"]) == np.sign(c.lift), "yes", "NO"))
    for kind, g in c.groupby("kind"):
        k, n = held(g.lift.to_numpy(), g["OOT lift"].to_numpy(), g["OOT n"].fillna(0).to_numpy())
        sign_line(f"E sequence candidates, {kind}", k, n)
        corr = np.corrcoef(g.lift[g["OOT n"] >= 30], g["OOT lift"][g["OOT n"] >= 30])[0, 1] if (g["OOT n"] >= 30).sum() > 2 else np.nan
        p(f"     average |lift| dev {g.lift.abs().mean():.1f} pts, OOT in the dev direction {np.mean(np.sign(g.lift) * g['OOT lift']):.1f} pts; "
          f"correlation of dev and OOT lifts {corr:.2f}")
    top = c[c["OOT n"] >= 30].assign(a=c.lift.abs()).sort_values("a", ascending=False).groupby("kind").head(8)
    p("\nLargest candidates of each kind (OOT n >= 30):")
    p(top[["kind", "target", "condition", "value", "outcome", "dev n", "P dev", "base", "lift", "P hold", "OOT n", "P OOT", "OOT lift", "holds"]]
      .round(1).to_string(index=False))
    lead = c[(c.outcome == "closes up")]
    p("\nThe direction leads:")
    p(lead[["target", "condition", "value", "dev n", "P dev", "base", "P hold", "OOT n", "P OOT", "holds"]].round(1).to_string(index=False))
    c.round(2).to_csv(OUT / "session_oot_sequences.csv", index=False)


# ------------------------------------------------------------------------------------------------ F size forecast
def forecast():
    p("\n" + "=" * 120 + "\nF. SIZE FORECAST - fitted on dev, scored on holdout and OOT")
    import research.stats.session_size_forecast as SF
    d = SF.build()
    rows, thirds = [], []
    for target in NAMES:
        g = d[d.name == target].copy()
        need = ["usual", "atr_pct", "gap_pct"] + [f"r{k}" for k in range(1, SF.LAGS + 1)]
        keep = g[need].notna().all(1) & g[[f"ok{k}" for k in range(1, SF.LAGS + 1)]].fillna(False).all(1) & (g[need[3:]] > 0).all(1)
        g = g.loc[keep]
        X, y = SF.design(g, target), np.log(g.rng_pct)
        dv = (g.period == "dev").to_numpy()
        b = SF.fit(X[dv], y[dv]); c0 = np.median(y[dv] - X["log usual"][dv])
        pf, pu = X @ b, X["log usual"] + c0
        q = {k: np.percentile((y - pf)[dv], k) for k in (10, 25, 75, 90)}
        for per in ["dev", "holdout", "oot"]:
            m = (g.period == per).to_numpy()
            su, sf = SF.scores(y[m], pu[m], q), SF.scores(y[m], pf[m], q)
            rows.append({"session": target, "period": per, "n": int(m.sum()), "miss usual %": su["median abs error %"],
                         "miss forecast %": sf["median abs error %"], "fit usual": su["R2"], "fit forecast": sf["R2"],
                         "in 50% band": sf["in 50% band"], "in 80% band": sf["in 80% band"]})
            if per == "oot":
                mult = np.exp(pf[m] - X["log usual"][m]); real = g.ratio[m]
                cut = pd.qcut(mult, 3, labels=["called small", "called normal", "called big"])
                tt = pd.DataFrame({"m": mult, "r": real}).groupby(cut, observed=True).agg(
                    n=("r", "size"), forecast=("m", "median"), actual=("r", "median"), bigger=("r", lambda s: 100 * (s > 1).mean()))
                tt.insert(0, "session", target); thirds.append(tt.reset_index().rename(columns={"m": "group", "index": "group"}))
    t = pd.DataFrame(rows)
    PAGE["forecast"] = {r.session: {"miss usual %": r["miss usual %"], "miss forecast %": r["miss forecast %"], "fit usual": r["fit usual"],
                                    "fit forecast": r["fit forecast"], "in 80% band": r["in 80% band"], "n": r.n}
                        for _, r in t[t.period == "oot"].iterrows()}
    p(t.to_string(index=False))
    p("\nOOT sessions split by what the forecast called (x their usual range; 'bigger' = % actually bigger than usual):")
    p(pd.concat(thirds).round(2).to_string(index=False))
    o = t[t.period == "oot"]
    k = int((o["miss forecast %"] < o["miss usual %"]).sum() + (o["fit forecast"] > o["fit usual"]).sum())
    sign_line("F forecast beats 'usual only' (miss and fit, 4 sessions)", k, 8)


def rotation():
    p("\n" + "=" * 120 + "\nG. ROTATION CLAIM (session_rotation_yours.txt already reported OOT, unchanged):")
    for line in (OUT / "session_rotation_yours.txt").read_text().splitlines():
        if line.startswith(("all ", "2010-2017", "2018-2025.07", "OOT 2025.07-")):
            p("  " + line)
            if line.startswith("OOT"):
                break


def main():
    prof = pd.read_parquet(OUT / "session_profiles_nq.parquet")
    o = prof[prof.period == "oot"]
    p(f"\nOOT window: {o.sess.min().date()} -> {o.sess.max().date()}, {o.sess.nunique()} trading days, {len(o)} sessions")
    shapes()
    timing(prof)
    pr = phase2(prof)
    clustering(pr)
    sequences()
    forecast()
    rotation()
    p("\n" + "=" * 120 + "\nSUMMARY - share of rows whose OOT effect has the dev sign (noise ~50%)")
    for lab, k, n, pv in SUMMARY:
        p(f"  {lab:60} {k:4} of {n:<4} {100*k/max(n,1):5.0f}%   p = {pv:.2g}")
    (OUT / "session_oot_check.txt").write_text("\n".join(TXT) + "\n")
    z = prof[(prof.period == "oot") & (prof.rng > 0)]
    PAGE["size_pct"] = {n: {"median": float(g.rng_pct.median()), "mean": float(g.rng_pct.mean()), "n": len(g)} for n, g in z.groupby("name")}
    PAGE["window"] = [str(z.sess.min().date()), str(z.sess.max().date())]
    (OUT / "session_oot.json").write_text(json.dumps(PAGE))


if __name__ == "__main__":
    main()
