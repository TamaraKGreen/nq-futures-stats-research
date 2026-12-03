"""
Catalogue of every percentage statistic in the session study, NQ, with dev (2010-06 -> 2022), holdout
(2023 -> 2025-07-09) and OOT (2025-07-10 -> 2026-11-24) side by side, and the matching chance / base rate.
Sessions (New York time): Asia 19-02, London 02-08, NY AM 08-12, NY PM 12-17.

    python3 research/stats/session_stats_catalog.py

Nothing here is chosen or fitted: every definition, shape group, size third, base rate and model comes from earlier
scripts and from dev. OOT is reported, not used to pick.
Each row: area, table, statistic, condition, dev n / %, holdout n / %, OOT n / %, chance % and what 'chance' is
(random walk with the session's volatility pattern, the direction-free mirror, the base rate in dev, or 50%).
Binary statistics also appear as their complement ("does not ...") so that rates under 30% are not hidden.
HIGH PERFORMERS = dev >= 70% and OOT >= 70%, dev n >= 100, OOT n >= 30. Each is labelled:
  edge        dev and OOT both >= 5 points above chance
  small edge  both above chance, but under 5 points in dev or OOT
  structural  at or below chance in dev or OOT: the rate is high, but a random walk / the base rate gives it too
Output: research/output/session_stats_catalog.csv (all rows), session_stats_catalog.json (for the summary page)
"""
import json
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
PER = ["dev", "holdout", "oot"]
ROWS = []


def add(area, table, stat, cond, frames, fn, chance=np.nan, chance_kind="", binary=True, order=0):
    """frames: dict period -> DataFrame; fn(frame) -> (n, pct)."""
    r = {"area": area, "table": table, "statistic": stat, "condition": cond, "chance %": chance, "chance is": chance_kind,
         "binary": binary, "order": order}
    for p_ in PER:
        n, v = fn(frames[p_]) if p_ in frames else (0, np.nan)
        r[f"{p_} n"], r[f"{p_} %"] = int(n), v
    ROWS.append(r)


def rate(mask_fn, sub_fn=None):
    def f(g):
        if sub_fn is not None:
            g = g[sub_fn(g)]
        m = mask_fn(g)
        return len(g), 100 * m.mean() if len(g) else np.nan
    return f


# ------------------------------------------------------------------------------------------------ 1 timing / nqstats
def timing():
    from research.scripts.build_15y import load_15y
    from research.stats.session_timing import session_arrays, var_profile, simulate, features
    nq = load_15y("nq")
    SESS = [("Asia", 1140, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020),
            ("NY 08-16 (nqstats Noon Curve window)", 480, 960), ("RTH 09:30-16 (nqstats IB window)", 570, 960)]
    for name, a, b in SESS:
        arr, meta = session_arrays(nq, name, a, b, include_oot=True)
        sim, smeta = simulate(var_profile(arr, meta))
        F, R = features(arr, meta), features(sim, smeta, tick=0.0)
        fr = {p_: F[F.period == p_] for p_ in PER}
        def rw(fn):
            return fn(R)[1]
        T = "1a. High or low first, and how the session closes"
        defs = [("low made before high", None, lambda g: g["first"] == "low first", lambda g: g["first"] != "same bar"),
                ("closes up", "low made first", lambda g: g.bull, lambda g: g["first"] == "low first"),
                ("closes down", "high made first", lambda g: ~g.bull, lambda g: g["first"] == "high first"),
                ("closes in top third", "low made first", lambda g: g.close_loc > 2 / 3, lambda g: g["first"] == "low first"),
                ("closes in bottom third", "high made first", lambda g: g.close_loc < 1 / 3, lambda g: g["first"] == "high first"),
                ("closes up", "any session", lambda g: g.bull, None)]
        if name in NAMES:
            for i, (st, cond, m, sub) in enumerate(defs):
                fn = rate(m, sub)
                add("Timing", T, f"{name}: {st}", cond or "any session", fr, fn, rw(fn), "random walk", True, i)
            T = "1b. Which quarter of the session holds the high / the low"
            for side in ("high", "low"):
                for q in (1, 2, 3, 4):
                    fn = rate(lambda g, q=q, side=side: g[f"q_{side}"] == q)
                    add("Timing", T, f"{name}: {side} made in quarter {q}", "any session", fr, fn, rw(fn), "random walk", False, q)
        # Noon curve
        T = "1c. Noon Curve (nqstats) applied to each session: high and low in opposite halves"
        for i, (st, cond, m, sub) in enumerate([
                ("high and low in opposite halves", "any session", lambda g: g.halves == "opposite halves", None),
                ("both extremes in the 1st half", "any session", lambda g: g.halves == "both 1st half", None),
                ("1st-half low, 2nd-half high", "Q2 broke Q1 high only, extremes in opposite halves",
                 lambda g: g.nc_outcome == "1st low / 2nd high", lambda g: (g.halves == "opposite halves") & (g.q2 == "broke Q1 high only")),
                ("1st-half high, 2nd-half low", "Q2 broke Q1 low only, extremes in opposite halves",
                 lambda g: g.nc_outcome == "1st high / 2nd low", lambda g: (g.halves == "opposite halves") & (g.q2 == "broke Q1 low only"))]):
            fn = rate(m, sub)
            add("nqstats by session", T, f"{name}: {st}", cond, fr, fn, rw(fn), "random walk", True, i)
        # IB
        T = "1d. Initial balance (first 60 minutes, nqstats) breaks, sessions whose next bar opens inside the IB"
        ok = lambda g: g.ib_ok
        for i, (st, cond, m, sub) in enumerate([
                ("IB high broken by the close", "any", lambda g: g.ib_high_by_end, ok),
                ("IB low broken by the close", "any", lambda g: g.ib_low_by_end, ok),
                ("either IB side broken by the close", "any", lambda g: g.ib_high_by_end | g.ib_low_by_end, ok),
                ("both IB sides broken by the close", "any", lambda g: g.ib_high_by_end & g.ib_low_by_end, ok),
                ("IB high broken first", "one side broken first", lambda g: g.ib_first_break == "high",
                 lambda g: g.ib_ok & g.ib_first_break.isin(["high", "low"])),
                ("IB high broken by the close", "IB closed above its mid", lambda g: g.ib_high_by_end,
                 lambda g: g.ib_ok & (g.ib_close_vs_mid == "above mid")),
                ("IB low broken by the close", "IB closed below its mid", lambda g: g.ib_low_by_end,
                 lambda g: g.ib_ok & (g.ib_close_vs_mid == "below mid")),
                ("IB high broken first", "IB closed above its mid", lambda g: g.ib_first_break == "high",
                 lambda g: g.ib_ok & (g.ib_close_vs_mid == "above mid") & g.ib_first_break.isin(["high", "low"])),
                ("IB low broken first", "IB closed below its mid", lambda g: g.ib_first_break == "low",
                 lambda g: g.ib_ok & (g.ib_close_vs_mid == "below mid") & g.ib_first_break.isin(["high", "low"]))]):
            fn = rate(m, sub)
            add("nqstats by session", T, f"{name}: {st}", cond, fr, fn, rw(fn), "random walk", True, i)
        print(name, file=sys.stderr)


# ------------------------------------------------------------------------------------------------ 2 levels
def levels():
    import research.stats.session_profiles_p2 as P2
    s = pd.read_parquet(OUT / "session_profiles_nq.parquet").sort_values(["sess", "slot"]).reset_index(drop=True)
    s["prev_ok"] = np.r_[False, np.diff(s.k.to_numpy()) == 1]
    pr = P2.pairs(s)
    pr["p_mid"] = (pr.p_h + pr.p_l) / 2
    T = "2a. Next session touches the previous session's levels (mirror = same-size moves with direction removed)"
    for lk, z in pr.groupby("link", sort=False):
        fr = {p_: z[z.period == p_] for p_ in PER}
        for i, (lev, col) in enumerate([("high", "p_h"), ("low", "p_l"), ("mid", "p_mid"), ("open", "p_o"), ("close", "p_c")]):
            def fn(g, col=col):
                t, b = P2.mirror(g.o, g.h, g.l, g[col]); return len(g), 100 * np.mean(t)
            def mir(g, col=col):
                t, b = P2.mirror(g.o, g.h, g.l, g[col]); return 100 * np.mean(b)
            add("Levels", T, f"{lk}: touches previous {lev}", "any", fr, fn, mir(fr["dev"]), "direction-free mirror", True, i)
        T2 = "2b. After taking the previous high / low from inside its range: closes beyond it (break) vs back inside"
        inside = lambda g: (g.o <= g.p_h) & (g.o >= g.p_l)
        add("Levels", T2, f"{lk}: closes above the previous high", "opened inside, then took the previous high", fr,
            rate(lambda g: g.c > g.p_h, lambda g: inside(g) & (g.h > g.p_h)), 50, "50%", True, 0)
        add("Levels", T2, f"{lk}: closes below the previous low", "opened inside, then took the previous low", fr,
            rate(lambda g: g.c < g.p_l, lambda g: inside(g) & (g.l < g.p_l)), 50, "50%", True, 1)
    return pr


# ------------------------------------------------------------------------------------------------ 3 size
def size(pr):
    T = "3a. Size clustering: next session's size third given the previous one's (a third each by construction)"
    for lk, z in pr.dropna(subset=["size", "p_size"]).groupby("link", sort=False):
        fr = {p_: z[z.period == p_] for p_ in PER}
        for a in ("small", "normal", "big"):
            for b in ("small", "big"):
                add("Size", T, f"{lk}: next is {b}", f"previous {a}", fr, rate(lambda g, b=b: g["size"] == b, lambda g, a=a: g.p_size == a),
                    100 / 3, "1 in 3", False, 0)
    # relative size
    d = pd.read_parquet(OUT / "session_profiles_nq.parquet")
    d = d[d.rng > 0]
    w = d.pivot(index="sess", columns="name", values="rng"); sz = d.pivot(index="sess", columns="name", values="size")
    per = d.groupby("sess").period.first()
    T = "3b. Relative size: the later session's range is bigger than the earlier session's (same day)"
    for later, earlier in [("London", "Asia"), ("NY AM", "London"), ("NY AM", "Asia"), ("NY PM", "NY AM"), ("NY PM", "London"), ("NY PM", "Asia")]:
        z = pd.DataFrame({"r": w[later] / w[earlier], "e": sz[earlier], "period": per}).dropna(subset=["r"])
        fr = {p_: z[z.period == p_] for p_ in PER}
        for cond, sub in [("any day", None), ("earlier session small", lambda g: g.e == "small"),
                          ("earlier session normal", lambda g: g.e == "normal"), ("earlier session big", lambda g: g.e == "big")]:
            add("Size", T, f"{later} bigger than {earlier}", cond, fr, rate(lambda g: g.r > 1, sub), np.nan, "", True, 0)
    # forecast
    import research.stats.session_size_forecast as SF
    dd = SF.build()
    T = "3c. Size forecast: share of sessions bigger than their usual size, by what the forecast called"
    for target in NAMES:
        g = dd[dd.name == target].copy()
        need = ["usual", "atr_pct", "gap_pct"] + [f"r{k}" for k in range(1, SF.LAGS + 1)]
        keep = g[need].notna().all(1) & g[[f"ok{k}" for k in range(1, SF.LAGS + 1)]].fillna(False).all(1) & (g[need[3:]] > 0).all(1)
        g = g.loc[keep]
        X, y = SF.design(g, target), np.log(g.rng_pct)
        dv = (g.period == "dev").to_numpy()
        b = SF.fit(X[dv], y[dv]); mult = np.exp(X @ b - X["log usual"])
        cuts = np.percentile(mult[dv], [100 / 3, 200 / 3])
        g["call"] = np.where(mult < cuts[0], "small", np.where(mult > cuts[1], "big", "normal"))
        fr = {p_: g[g.period == p_] for p_ in PER}
        for call in ("small", "normal", "big"):
            add("Size", T, f"{target}: bigger than usual", f"forecast called {call}", fr,
                rate(lambda x: x.ratio > 1, lambda x, c=call: x.call == c), 50, "about 50%", True, 0)


# ------------------------------------------------------------------------------------------------ 4 sequences
def sequences():
    import research.stats.session_sequences as SQ
    w = SQ.wide()
    frames = {}
    for p_ in PER:
        ww = w.copy(); ww["period"] = ww.period.map({"dev": "dev", p_: "holdout"}) if p_ != "dev" else ww.period
        res = []
        for target, prev, conds in SQ.specs():
            oc = SQ.outcomes_for(ww, target.replace(" ", ""), prev.replace(" ", ""))
            res.append(SQ.table(ww, target, conds, oc, p_))
        frames[p_] = pd.concat(res)
    base = frames["dev"]
    key = ["target", "condition", "value", "outcome"]
    m = base[key + ["dev n", "P dev", "base", "hold n", "P hold"]].merge(
        frames["oot"][key + ["hold n", "P hold"]].rename(columns={"hold n": "oot n", "P hold": "P oot"}), on=key, how="left")
    T = "4. If the earlier sessions did X, the next session does Y (the explorer)"
    for _, r in m.iterrows():
        binary = r.outcome.startswith("takes") or r.outcome == "closes up"
        ROWS.append({"area": "Sequences", "table": T, "statistic": f"{r.target}: {r.outcome}", "condition": f"{r.condition}: {r.value}",
                     "chance %": r.base, "chance is": "base rate (dev)", "binary": binary, "order": 0,
                     "dev n": int(r["dev n"]), "dev %": r["P dev"], "holdout n": int(r["hold n"]), "holdout %": r["P hold"],
                     "oot n": int(r["oot n"]) if pd.notna(r["oot n"]) else 0, "oot %": r["P oot"]})


# ------------------------------------------------------------------------------------------------ 5 day high / low
def day():
    import research.stats.session_profiles_p3 as P3
    s = pd.read_parquet(OUT / "session_profiles_nq.parquet")
    s = s[s.rng > 0]
    w = {c: s.pivot(index="sess", columns="name", values=c)[NAMES] for c in ["h", "l", "c", "o"]}
    ok = pd.concat(w.values(), axis=1).notna().all(1)
    per = s.groupby("sess").period.first().reindex(ok.index)
    sd = s[s.period.isin(["dev", "holdout"])]
    rH, rL, rC = P3.rw_days("nq", sd)
    rw, rwdp = P3.day_tables(rH, rL, rC, "RW")
    res = {}
    for p_ in PER:
        m = ok & (per == p_)
        o0 = w["o"]["Asia"][m].to_numpy()[:, None]
        H, L, C = [(w[c][m].to_numpy() / o0 - 1) * 100 for c in "hlc"]
        res[p_] = P3.day_tables(H, L, C, p_) + (int(m.sum()),)
    T = "5a. Which session makes the day's high / low (day = Asia open -> NY PM close)"
    for side in ("high", "low"):
        for i, nm in enumerate(NAMES):
            ROWS.append({"area": "Day high / low", "table": T, "statistic": f"day's {side} made in {nm}", "condition": "any day",
                         "chance %": 100 * rw[side][i], "chance is": "random walk (real session sizes)", "binary": False, "order": i,
                         **{f"{p_} n": res[p_][2] for p_ in PER}, **{f"{p_} %": 100 * res[p_][0][side][i] for p_ in PER}})
    T = "5b. At 02:00 / 08:00 / 12:00: a later session makes a new day high / low"
    d = rwdp
    for p_ in PER:
        d = d.merge(res[p_][1], on=["at", "price in day range", "last"])
    for _, r in d.iterrows():
        for side in ("high", "low"):
            ROWS.append({"area": "Day high / low", "table": T, "statistic": f"at {r['at']}: new day {side} later",
                         "condition": f"price in {r['price in day range']} of the day's range, {r['last']}",
                         "chance %": r[f"RW new {side} %"], "chance is": "random walk (real session sizes)", "binary": True, "order": 0,
                         **{f"{p_} n": int(r[f"{p_} n"]) for p_ in PER}, **{f"{p_} %": r[f"{p_} new {side} %"] for p_ in PER}})


# ------------------------------------------------------------------------------------------------ 6 shapes, rotation
def shapes_rotation():
    pat = json.load(open(OUT / "session_patterns.json")); oot = json.load(open(OUT / "session_oot.json"))
    T = "6a. Session shapes: share of sessions with each shape (chance = random-walk share)"
    for s_ in pat["sessions"]:
        for i, g in enumerate(s_["groups"]):
            ROWS.append({"area": "Shapes", "table": T, "statistic": f"{s_['name']}: {g['shape']}", "condition": "any session",
                         "chance %": 100 * g["rw_share"], "chance is": "random walk", "binary": False, "order": i,
                         "dev n": s_["n_dev"], "dev %": 100 * g["dev_share"], "holdout n": s_["n_hold"], "holdout %": 100 * g["hold_share"],
                         "oot n": oot["shape_n"][s_["name"]], "oot %": 100 * oot["shapes"][f"{s_['name']}|{g['shape']}"]})
    s = pd.read_parquet(OUT / "session_profiles_nq.parquet").sort_values(["sess", "slot"]).reset_index(drop=True)
    s["T"] = s.er >= 0.6
    ok2 = np.r_[False, False, (np.diff(s.k.to_numpy())[1:] == 1) & (np.diff(s.k.to_numpy())[:-1] == 1)]
    s["t1"], s["t2"] = s["T"].shift(1), s["T"].shift(2)
    z = s[ok2]
    fr = {p_: z[z.period == p_] for p_ in PER}
    T = "6b. The rotation claim: chance of a trend session (efficiency >= 0.6)"
    base = 100 * fr["dev"]["T"].mean()
    for i, (cond, sub) in enumerate([("any session", None), ("after two trend sessions", lambda g: (g.t1 == True) & (g.t2 == True)),
                                     ("after two non-trend sessions", lambda g: (g.t1 == False) & (g.t2 == False))]):
        add("Rotation claim", T, "session is a trend", cond, fr, rate(lambda g: g["T"], sub), base, "base rate (dev)", True, i)


def label(r):
    hi = r["chance %"]
    if pd.isna(hi):
        return "no benchmark"
    a, b = r["dev %"] - hi, r["oot %"] - hi
    if a >= 5 and b >= 5:
        return "edge"
    if a > 0 and b > 0:
        return "small edge"
    return "structural"


def main():
    timing()
    pr = levels()
    size(pr)
    sequences()
    day()
    shapes_rotation()
    t = pd.DataFrame(ROWS)
    # complements of binary statistics
    c = t[t.binary].copy()
    for p_ in PER:
        c[f"{p_} %"] = 100 - c[f"{p_} %"]
    c["chance %"] = 100 - c["chance %"]
    c["statistic"] = "NOT: " + c.statistic
    c["complement"] = True
    t["complement"] = False
    t = pd.concat([t, c], ignore_index=True)
    hp = t[(t["dev %"] >= 70) & (t["oot %"] >= 70) & (t["dev n"] >= 100) & (t["oot n"] >= 30)].copy()
    hp["label"] = hp.apply(label, axis=1)
    t["high performer"] = t.index.isin(hp.index)
    t["label"] = ""; t.loc[hp.index, "label"] = hp.label
    t.round(2).to_csv(OUT / "session_stats_catalog.csv", index=False)
    (OUT / "session_stats_catalog.json").write_text(json.dumps(json.loads(t.round(2).to_json(orient="records"))))
    print(f"{len(t)} rows ({(~t.complement).sum()} statistics + complements); high performers {len(hp)}:")
    print(hp.groupby(["area", "label"]).size().to_string())


if __name__ == "__main__":
    main()
