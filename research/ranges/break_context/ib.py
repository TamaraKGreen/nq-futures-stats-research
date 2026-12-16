"""
Initial balance (IB) rejection study, on the break-context engine.

IB = the first RTH hour (NQ / ES 09:30-10:30, GC 08:20-09:20). Its first test after the IB closes is the engine's
first "touch" break: the first 1-minute bar trading beyond the IB high or low. The 5-minute bar holding that touch
decides rejection:
  rejected   the 5-minute bar closes back inside the IB
  accepted   it closes beyond the tested edge
Break-time contexts added (touch breaks; the baseline path is classified the same way):
  ib_rej   rejected / accepted
  ib_test  IB high rejected / IB high accepted / IB low rejected / IB low accepted
Every outcome of the engine (back to the IB edge, quarters, mid and far side; extension beyond the tested edge;
other side breaks; order of mid vs 1x extension; end of window) is then available by these and by every other
context, beside the geometry baseline. The "close" break definition for the IB uses 5-minute closes beyond an edge.

Since the clock-horizon rebuild, build.py includes the IB in its main run and rebuild.py adds these labels in
place (rebuild.ib_labels); the steps below are how the IB was first added to an older events table.
Steps (run from the repo root):  python3 research/ranges/break_context/ib.py [nq es gc]
  1. build.py with the IB included, written to a scratch file; only the IB rows are kept and appended to
     events_<sym>.parquet (existing rows are left exactly as they are; baseline partners are re-indexed)
  2. rejection contexts; cross.py (NQ <-> ES) refreshed
  3. IB summaries merged into summary_<sym>.csv.gz / summary.parquet; importance.csv.gz refreshed;
     IB pairwise splits appended to pairs_<sym>.csv.gz
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.build import run_symbol, OUT
from research.ranges.break_context.summarise import summarise_symbol
from research.ranges.break_context import rank, cross

IB_PAIRS = ["ib_test", "rel", "speed", "vol_rel", "on_rel", "other", "tb_rel"]   # the explorer's pair set, plus the test


def rejection_labels(side, rej):
    side = np.asarray(side)
    rej = np.asarray(rej, dtype=float)
    ok = np.isin(side, (1, -1)) & np.isfinite(rej)
    r = np.where(rej == 1, "rejected", "accepted")
    edge = np.where(side == 1, "IB high", "IB low")
    test = np.char.add(np.char.add(edge.astype(str), " "), r.astype(str))
    return (pd.Series(np.where(ok, r, None), dtype="string").to_numpy(),
            pd.Series(np.where(ok, test, None), dtype="string").to_numpy())


def build_ib(sym):
    t0 = time.time()
    with tempfile.TemporaryDirectory(dir="/tmp/claude-0/s/469196316591/scratchpad") as td:
        ev = run_symbol(sym, out_path=Path(td) / f"full_{sym}.parquet")
    ev["tf"] = ev.tf.astype(str)
    pos = np.flatnonzero(ev.tf.to_numpy() == "ib")
    ib = ev.iloc[pos].reset_index(drop=True)
    base = pd.read_parquet(OUT / f"events_{sym}.parquet")
    base["tf"] = base.tf.astype(str)
    if (base.tf == "ib").any():                      # rerun: IB rows sit at the end; drop them
        k = np.flatnonzero(base.tf.to_numpy() == "ib")
        assert k.min() == len(base) - len(k), "IB rows are expected at the end of the events table"
        base = base[base.tf != "ib"].reset_index(drop=True)
    remap = pd.Series(len(base) + np.arange(len(pos)), index=pos)
    d = ib.donor.to_numpy()
    ib["donor"] = np.where(d >= 0, remap.reindex(d).fillna(-1).to_numpy(), -1).astype(np.int64)
    assert (ib.donor[ib.donor >= 0] >= len(base)).all()
    for p in ("", "null_"):
        r, t = rejection_labels(ib[f"{p}touch_side"], ib[f"{p}touch_rej"])
        ib[f"{p}ctxb_ib_rej_touch"], ib[f"{p}ctxb_ib_test_touch"] = r, t
        if p:
            m = ib.donor.to_numpy() < 0
            for c in ("ctxb_ib_rej_touch", "ctxb_ib_test_touch"):
                col = ib[f"null_{c}"].copy()
                col[m] = pd.NA
                ib[f"null_{c}"] = col
    out = pd.concat([base, ib], ignore_index=True)
    out["tf"] = out.tf.astype("category")
    out.to_parquet(OUT / f"events_{sym}.parquet", index=False)
    v = ib[ib.valid_sess & ib.full_window]
    print(f"{sym}: {len(ib)} IB rows appended ({time.time() - t0:.0f}s);",
          v.ctxb_ib_test_touch.value_counts(normalize=True).round(3).to_dict(), flush=True)


def summarise_ib(sym):
    new = summarise_symbol(sym, tfs=["ib"])
    f = OUT / f"summary_{sym}.csv.gz"
    old = pd.read_csv(f, low_memory=False)
    old = old[old.tf != "ib"]
    pd.concat([old, new], ignore_index=True).to_csv(f, index=False, float_format="%.4g")
    p = rank.pairs(sym, IB_PAIRS, tfs=["ib"])
    f = OUT / f"pairs_{sym}.csv.gz"
    old = pd.read_csv(f, low_memory=False)
    old = old[old.tf != "ib"]
    pd.concat([old, p], ignore_index=True).to_csv(f, index=False, float_format="%.4g")


if __name__ == "__main__":
    syms = sys.argv[1:] or ["nq", "es", "gc"]
    for s in syms:
        build_ib(s)
    if {"nq", "es"} <= set(syms):
        cross.main()
    for s in syms:
        summarise_ib(s)
    allr = [pd.read_csv(f, low_memory=False) for f in sorted(OUT.glob("summary_*.csv.gz"))]
    s = pd.concat(allr, ignore_index=True)
    s["kind"] = s["kind"].fillna("baseline")
    s.to_parquet(OUT / "summary.parquet", index=False)
    rank.importance(s).to_csv(OUT / "importance.csv.gz", index=False, float_format="%.4g")
    print("done; summary rows", len(s))
