"""Run the stages of PLAN.md. Results go to research/lorentzian_features/results/.

    python3 run.py stage1      single features
    python3 run.py stage2      redundancy (Spearman > 0.85 on Select)
    python3 run.py stage3      family combinations (+ the indicator's default set)
    python3 run.py stage4      shortlist: Confirm, +-30% lengths, distance swap
    python3 run.py luck        circular-shift luck check of the stage-3 search
"""
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import data
import engine as E
import features as F

import os

# Bar size: LC_TF=1h (default, the original study: all-hours entries) or 1min / 2min / 5min / 15min
# (PLAN.md change log 20 Dec: Globex features and neighbours, RTH-only entries).
TF = os.environ.get("LC_TF", "1h")
RES = Path(__file__).resolve().parent / "results" / ("" if TF == "1h" else TF)
RES.mkdir(parents=True, exist_ok=True)

_CTX = {}


def ctx():
    """Shared, computed once per process: bars, features, target, split masks, vote range."""
    if not _CTX:
        h = data.nq_bars(TF)
        a14 = F.atr(h, 14).to_numpy()
        sel, conf = data.split_mask(h, "select"), data.split_mask(h, "confirm")
        if TF != "1h":
            rth = data.rth_mask(h)
            sel, conf = sel & rth, conf & rth
        fcache = data.CACHE / f"features_{TF}.parquet"
        if fcache.exists():
            X = pd.read_parquet(fcache)
        else:
            X = F.make_features(h)
            X.to_parquet(fcache)
        _CTX.update(h=h, X=X, a14=a14, tg=E.targets(h, a14), sel=sel, conf=conf, need=sel | conf,
                    t0=int(np.argmax(sel)), t1=int(np.where(conf)[0].max() + 1),
                    years=h.ts.dt.year.to_numpy())
    return _CTX


def evaluate(cols, split="select", metric="lorentzian", X=None, label=None):
    c = ctx()
    X = c["X"] if X is None else X
    label = c["tg"]["label"] if label is None else label
    v = E.votes(X[list(cols)].to_numpy(), label, c["t0"], c["t1"], metric=metric, need=c["need"])
    out = {}
    for s in ([split] if isinstance(split, str) else split):
        mask = c["sel"] if s == "select" else c["conf"]
        r = E.score(v, mask, c["tg"], c["a14"], years=c["years"])
        out.update({f"{s}_{k}": val for k, val in r.items()})
    return out


def _row(cols, **kw):
    r = evaluate(cols, **kw)
    r["features"] = "+".join(cols)
    r["k_feats"] = len(cols)
    return r


def _row_both(cols):
    return _row(cols, split=["select", "confirm"])


def stage1():
    ctx()
    sets = [[f] for f in F.ALL] + [F.DEFAULT_LC]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(_row_both, sets))
    for r, cols in zip(rows, sets):
        r["family"] = "DEFAULT" if len(cols) > 1 else F.FAMILY_OF[cols[0]]
    df = pd.DataFrame(rows).sort_values("select_mean_r", ascending=False)
    df.to_csv(RES / "stage1_single.csv", index=False)
    show = ["features", "family", "select_n", "select_mean_r", "select_gross_r", "select_edge", "select_hit",
            "select_p_long"]
    print(df[show].round(3).to_string(index=False))


def stage2(thresh=0.85):
    c = ctx()
    s1 = pd.read_csv(RES / "stage1_single.csv").set_index("features")
    corr = c["X"][c["sel"]].corr(method="spearman")
    corr.round(3).to_csv(RES / "stage2_spearman.csv")
    # Greedy by stage-1 score: keep a feature unless it is too close to one already kept.
    keep, pairs = [], []
    for f in sorted(F.ALL, key=lambda x: -s1.loc[x, "select_mean_r"]):
        clash = [k for k in keep if abs(corr.loc[f, k]) > thresh]
        if clash:
            pairs.append((clash[0], f, round(corr.loc[f, clash[0]], 3), f))
        else:
            keep.append(f)
    pd.DataFrame(pairs, columns=["a", "b", "spearman", "dropped"]).to_csv(RES / "stage2_pairs.csv", index=False)
    json.dump(keep, open(RES / "stage2_survivors.json", "w"), indent=1)
    print("pairs above", thresh)
    for p in pairs:
        print("  ", p)
    print("survivors:", len(keep))
    for fam, fs in F.FAMILIES.items():
        sv = [f for f in fs if f in keep]
        print(f"  {fam:10s} {sv}")


def family_sets():
    """Top 2 stage-2 survivors per family (by stage-1 Select score) + 'none'; every combination."""
    s1 = pd.read_csv(RES / "stage1_single.csv").set_index("features")
    keep = json.load(open(RES / "stage2_survivors.json"))
    reps = {}
    for fam, fs in F.FAMILIES.items():
        sv = sorted([f for f in fs if f in keep], key=lambda f: -s1.loc[f, "select_mean_r"])
        reps[fam] = sv[:2]
    sets = []
    for choice in itertools.product(*[[None] + reps[f] for f in F.FAMILIES]):
        cols = [x for x in choice if x]
        if cols:
            sets.append(cols)
    return reps, sets


def _eval_set(args):
    cols, shift = args
    c = ctx()
    label = c["tg"]["label"]
    if shift:
        label = np.roll(label, shift)
        tg = dict(c["tg"])
        tg.update({k: np.roll(v, shift) for k, v in c["tg"].items()})
        v = E.votes(c["X"][cols].to_numpy(), label, c["t0"], c["t1"])
        r = E.score(v, c["sel"], tg, np.roll(c["a14"], shift))
        return {"features": "+".join(cols), "select_mean_r": r["mean_r"], "select_edge": r["edge"],
                "select_n": r["n"], "shift": shift}
    # Confirm is scored too (same votes, no extra cost) but never used for ranking; see PLAN.md stage 4.
    return _row(cols, split=["select", "confirm"])


def stage3():
    reps, sets = family_sets()
    print("representatives:", reps, "| sets:", len(sets))
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(_eval_set, [(s, 0) for s in sets], chunksize=4))
    rows.append(dict(_row_both(F.DEFAULT_LC), features="DEFAULT:" + "+".join(F.DEFAULT_LC)))
    df = pd.DataFrame(rows).sort_values("select_mean_r", ascending=False)
    df.to_csv(RES / "stage3_family_sets.csv", index=False)
    show = ["features", "k_feats", "select_n", "select_mean_r", "select_gross_r", "select_edge", "select_hit",
            "select_p_long"]
    print(df[show].head(25).round(3).to_string(index=False))
    print("...\nsets with mean_r > 0 and edge > 0:",
          int(((df.select_mean_r > 0) & (df.select_edge > 0)).sum()), "of", len(df))
    d = df[df.features.str.startswith("DEFAULT")]
    print("default rank:", int(df.index.get_indexer(d.index)[0]) + 1 if len(d) else None)


def luck(n_shifts=20, seed=7):
    _, sets = family_sets()
    rng = np.random.default_rng(seed)
    c = ctx()
    n = len(c["h"])
    shifts = rng.integers(1000, n - 1000, n_shifts)
    best = []
    for i, s in enumerate(shifts):
        with ProcessPoolExecutor(4) as ex:
            rows = list(ex.map(_eval_set, [(st, int(s)) for st in sets], chunksize=4))
        df = pd.DataFrame(rows)
        ok = df[df.select_edge > 0]
        b = ok.select_mean_r.max() if len(ok) else np.nan
        best.append({"shift": int(s), "best_mean_r": b, "best_set": ok.loc[ok.select_mean_r.idxmax(), "features"]
                     if len(ok) else None, "n_positive": int(((df.select_mean_r > 0) & (df.select_edge > 0)).sum()),
                     "best_edge": df.select_edge.max(), "best_mean_r_any": df.select_mean_r.max(),
                     "median_edge": df.select_edge.median()})
        print(i, best[-1], flush=True)
        pd.DataFrame(best).to_csv(RES / "luck_shifts.csv", index=False)


if __name__ == "__main__":
    {"stage1": stage1, "stage2": stage2, "stage3": stage3, "luck": luck}[sys.argv[1]]()
