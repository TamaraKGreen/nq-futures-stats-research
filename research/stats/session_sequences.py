"""
"If Asia / London do this, NY AM does that x% of the time" - and the same for London after Asia and NY PM after the
morning. NQ, session shapes from session_patterns.py, levels from session_profiles.py.

    python3 research/stats/session_patterns.py      # first: writes the shape of every session
    python3 research/stats/session_sequences.py

Targets and what is known when they start:
  London (02:00)  <- Asia shape; prior NY PM shape
  NY AM  (08:00)  <- Asia shape, London shape, Asia x London shapes, how London treated Asia's range
                     (took Asia high only / low only / both / stayed inside), Asia and London direction
  NY PM  (12:00)  <- NY AM shape, London shape, London x NY AM shapes, how NY AM treated London's range
Size: the ATR size third of each session (small / normal / big: range / ATR14 against the same session's last 250
      values, from session_profiles.py) is used both as a condition and as an outcome.
Outcomes: the target's shape (6), its size third (3), closes up, takes the previous session's high, takes its low.
Lift = P(outcome | condition) - P(outcome) for that target, in percentage points (the base rate is from dev).
95% CI by block bootstrap (20 trading days). Dev = to 2022, holdout = 2023 -> 2025-07-09; OOT not used.
CANDIDATE: single condition: dev n >= 100, |lift| >= 5; two-session combination: dev n >= 60, |lift| >= 8;
           and in both: dev CI excludes 0, holdout n >= 25 with the same sign.
Level touches are NOT compared with a random walk here (phase 2 found they match one closely); read them as
descriptive odds, not as a pull toward the level.
Output: research/output/session_sequences.txt, session_sequences.json (feeds the page), session_sequences_rows.csv.
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

OUT = ROOT / "research" / "output"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 30)
SHAPES = ["Early low, rally, hold", "Sell-off, then recover", "Flat start, then late rally", "Flat start, then late sell-off",
          "Rally, then fade", "Early high, sell-off, base"]
RNG = np.random.default_rng(9)
ROWS = []


def wide():
    lab = pd.read_csv(OUT / "session_pattern_labels.csv", parse_dates=["sess"])
    prof = pd.read_parquet(OUT / "session_profiles_nq.parquet")[["sess", "name", "h", "l", "o", "c", "vs_prev", "dir", "prev_ok"]]
    prof = prof.rename(columns={"name": "session"})
    d = lab.merge(prof, on=["sess", "session"], how="left")
    w = d.drop_duplicates(["sess", "session"]).pivot(index="sess", columns="session",
                                                    values=["shape", "size", "bull", "h", "l", "vs_prev", "prev_ok", "period"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w = w.rename(columns=lambda c: c.replace(" ", ""))
    # prior day's NY PM shape for London <- prior NY PM is not used; Asia's predecessor is the prior NY PM
    w["shape_prevNYPM"] = w["shape_NYPM"].shift(1)
    w["period"] = w["period_NYAM"].fillna(w["period_London"]).fillna(w["period_Asia"])
    w = w.reset_index()
    w["dir_Asia"] = w.bull_Asia.map({True: "Asia up", False: "Asia down"})
    w["dir_London"] = w.bull_London.map({True: "London up", False: "London down"})
    w["dir_NYAM"] = w.bull_NYAM.map({True: "NY AM up", False: "NY AM down"})
    return w


def boot(sess, x, B=500):
    blk = pd.factorize(sess)[0] // 20; nb = blk.max() + 1
    s = np.bincount(blk, x, nb); n = np.bincount(blk, None, nb)
    idx = RNG.integers(0, nb, (B, nb))
    return np.percentile(s[idx].sum(1) / np.maximum(n[idx].sum(1), 1), [2.5, 97.5])


def table(w, target, conds, outcomes, kind):
    """conds: list of (label, column or list of columns). outcomes: dict name -> (series of 0/1/NaN)."""
    dev = w.period == "dev"
    res = []
    for oname, y in outcomes.items():
        base = y[dev].mean()
        for clab, cols in conds:
            sub = w[cols if isinstance(cols, list) else [cols]].astype(object)
            miss = sub.isna().any(axis=1)
            key = sub.where(~sub.isna(), "").astype(str).agg(" | ".join, axis=1)
            valid = y.notna() & ~miss
            for val in sorted(key[valid].unique()):
                m = valid & (key == val)
                md, mh = m & dev, m & (w.period == "holdout")
                if md.sum() < 30:
                    continue
                ex = (y[md] - base).to_numpy(float)
                lo, hi = boot(w.sess[md].to_numpy(), ex)
                r = {"target": target, "kind": kind, "condition": clab, "value": val, "outcome": oname,
                     "dev n": int(md.sum()), "P dev": 100 * y[md].mean(), "base": 100 * base,
                     "lift": 100 * (y[md].mean() - base), "lo": 100 * lo, "hi": 100 * hi,
                     "hold n": int(mh.sum()), "P hold": 100 * y[mh].mean() if mh.sum() else np.nan,
                     "hold lift": 100 * (y[mh].mean() - base) if mh.sum() else np.nan,
                     "combo": isinstance(cols, list)}
                res.append(r); ROWS.append(r)
    return pd.DataFrame(res)


def outcomes_for(w, s, prev):
    o = {f"is {sh}": (w[f"shape_{s}"] == sh).astype(float).where(w[f"shape_{s}"].notna()) for sh in SHAPES}
    for z in ["small", "normal", "big"]:
        o[f"is {z}"] = (w[f"size_{s}"] == z).astype(float).where(w[f"size_{s}"].notna())
    o["closes up"] = w[f"bull_{s}"].map({True: 1.0, False: 0.0})
    ok = w[f"prev_ok_{s}"] == True
    o[f"takes {prev} high"] = (w[f"h_{s}"] > w[f"h_{prev}"]).astype(float).where(ok & w[f"h_{prev}"].notna())
    o[f"takes {prev} low"] = (w[f"l_{s}"] < w[f"l_{prev}"]).astype(float).where(ok & w[f"l_{prev}"].notna())
    return o


def specs():
    return [
        ("London", "Asia", [("Asia shape", "shape_Asia"), ("prior NY PM shape", "shape_prevNYPM"),
                             ("Asia vs prior NY PM range", "vs_prev_Asia"),
                             ("Asia size", "size_Asia"), ("Asia shape + Asia size", ["shape_Asia", "size_Asia"])]),
        ("NY AM", "London", [("Asia shape", "shape_Asia"), ("London shape", "shape_London"),
                              ("London vs Asia range", "vs_prev_London"), ("Asia and London direction", ["dir_Asia", "dir_London"]),
                              ("Asia shape + London shape", ["shape_Asia", "shape_London"]),
                              ("London shape + London vs Asia", ["shape_London", "vs_prev_London"]),
                              ("London size", "size_London"), ("London shape + London size", ["shape_London", "size_London"]),
                              ("Asia size + London size", ["size_Asia", "size_London"])]),
        ("NY PM", "NY AM", [("NY AM shape", "shape_NYAM"), ("London shape", "shape_London"),
                             ("NY AM vs London range", "vs_prev_NYAM"), ("London and NY AM direction", ["dir_London", "dir_NYAM"]),
                             ("London shape + NY AM shape", ["shape_London", "shape_NYAM"]),
                             ("NY AM shape + NY AM vs London", ["shape_NYAM", "vs_prev_NYAM"]),
                             ("NY AM size", "size_NYAM"), ("NY AM shape + NY AM size", ["shape_NYAM", "size_NYAM"]),
                             ("London size + NY AM size", ["size_London", "size_NYAM"])]),
    ]


def main():
    w = wide()
    specs_ = specs()
    out = [__doc__]
    page = {"shapes": SHAPES, "targets": []}
    for target, prev, conds in specs_:
        s = target.replace(" ", ""); pv = prev.replace(" ", "")
        oc = outcomes_for(w, s, pv)
        t = table(w, target, conds, oc, "seq")
        out.append("\n" + "=" * 120 + f"\n{target}: base rates (dev) - " + ", ".join(
            f"{k} {100*v[w.period=='dev'].mean():.1f}%" for k, v in oc.items()))
        # page data: for every condition value, the full outcome distribution
        tg = {"name": target, "prev": prev, "base": {k: round(100 * v[w.period == "dev"].mean(), 1) for k, v in oc.items()},
              "conditions": []}
        for clab, _ in conds:
            g = t[t.condition == clab]
            vals = []
            for val, gg in g.groupby("value", sort=False):
                vals.append({"value": val, "n": int(gg["dev n"].max()), "hold_n": int(gg["hold n"].max()),
                             "out": {r.outcome: [round(r["P dev"], 1), round(r.lift, 1), round(r.lo, 1), round(r.hi, 1),
                                                 None if pd.isna(r["P hold"]) else round(r["P hold"], 1)]
                                     for _, r in gg.iterrows()}})
            tg["conditions"].append({"label": clab, "values": vals})
        page["targets"].append(tg)

    allr = pd.DataFrame(ROWS)
    single = (~allr.combo) & (allr["dev n"] >= 100) & (allr.lift.abs() >= 5)
    combo = allr.combo & (allr["dev n"] >= 60) & (allr.lift.abs() >= 8)
    ok = (single | combo) & (np.sign(allr.lo) == np.sign(allr.hi)) & (allr["hold n"] >= 25) & \
         (np.sign(allr["hold lift"]) == np.sign(allr.lift))
    cand = allr[ok].assign(a=lambda d: d.lift.abs()).sort_values(["target", "a"], ascending=[True, False])
    out.append("\n" + "=" * 120 + f"\nCANDIDATES: {len(cand)} of {len(allr)} rows tested pass\n")
    for tgt, g in cand.groupby("target", sort=False):
        out.append(f"\n--- {tgt} ({len(g)} of {(allr.target == tgt).sum()} tested)")
        g2 = g.assign(CI=g.apply(lambda r: f"[{r.lo:+.1f}, {r.hi:+.1f}]", axis=1))
        out.append(g2[["condition", "value", "outcome", "dev n", "P dev", "base", "lift", "CI", "hold n", "P hold"]]
                   .round(1).to_string(index=False))
    page["candidates"] = cand[["target", "condition", "value", "outcome", "dev n", "P dev", "base", "lift", "lo", "hi",
                               "hold n", "P hold"]].round(1).to_dict("records")
    page["n_tested"] = len(allr)
    txt = "\n".join(out)
    (OUT / "session_sequences.txt").write_text(txt + "\n")
    (OUT / "session_sequences.json").write_text(json.dumps(page))
    allr.round(2).to_csv(OUT / "session_sequences_rows.csv", index=False)
    print(txt)


if __name__ == "__main__":
    main()
