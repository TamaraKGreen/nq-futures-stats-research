"""
Full rebuild of the break-context tables (events, summaries, per-slot summaries, pairs, importance) after an engine
change. Run from the repo root:  python3 research/ranges/break_context/rebuild.py [build|summ|post] [nq es gc]
  build  build.py (IB included) + IB rejection labels + HTF columns, per symbol; then cross.py (NQ <-> ES)
  summ   summary_<sym>.csv.gz and summary_slots_<sym>.csv.gz (time-of-day slots, 15m-4h)
  post   summary.parquet, importance.csv.gz, pairs_<sym>.csv.gz (pair contexts kept from pair_contexts.txt)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.build import run_symbol, OUT
from research.ranges.break_context.summarise import summarise_symbol
from research.ranges.break_context.ib import rejection_labels, IB_PAIRS
from research.ranges.break_context import htf, cross, rank


def ib_labels(sym):
    ev = pd.read_parquet(OUT / f"events_{sym}.parquet")
    isib = (ev.tf.astype(str) == "ib").to_numpy()
    for p in ("", "null_"):
        r, t = rejection_labels(ev[f"{p}touch_side"], ev[f"{p}touch_rej"])
        bad = ~isib | ((ev.donor.to_numpy() < 0) if p else False)
        r, t = pd.Series(r, dtype="string"), pd.Series(t, dtype="string")
        r[bad], t[bad] = pd.NA, pd.NA
        ev[f"{p}ctxb_ib_rej_touch"], ev[f"{p}ctxb_ib_test_touch"] = r.to_numpy(), t.to_numpy()
    ev.to_parquet(OUT / f"events_{sym}.parquet", index=False)


def main(step, syms):
    t0 = time.time()
    if step == "build":
        for s in syms:
            run_symbol(s)
            ib_labels(s)
            htf.add_columns(s)
            print(f"{s} built {time.time() - t0:.0f}s", flush=True)
        if {"nq", "es"} <= set(syms) or all((OUT / f"events_{s}.parquet").exists() for s in ("nq", "es")):
            cross.main()
    elif step == "summ":
        for s in syms:
            summarise_symbol(s).to_csv(OUT / f"summary_{s}.csv.gz", index=False, float_format="%.4g")
            print(f"{s} summary {time.time() - t0:.0f}s", flush=True)
            summarise_symbol(s, by_slot=True).to_csv(OUT / f"summary_slots_{s}.csv.gz", index=False, float_format="%.4g")
            print(f"{s} slot summary {time.time() - t0:.0f}s", flush=True)
    elif step == "post":
        allr = [pd.read_csv(OUT / f"summary_{s}.csv.gz", low_memory=False) for s in ("nq", "es", "gc")]
        s = pd.concat(allr, ignore_index=True)
        s["kind"] = s["kind"].fillna("baseline")
        s.to_parquet(OUT / "summary.parquet", index=False)
        rank.importance(s).to_csv(OUT / "importance.csv.gz", index=False, float_format="%.4g")
        top = (OUT / "pair_contexts.txt").read_text().split()
        for sym in syms:
            p = rank.pairs(sym, top, tfs=[t for t in rank.TF_ORDER if t != "ib"])
            q = rank.pairs(sym, IB_PAIRS, tfs=["ib"])
            pd.concat([p, q], ignore_index=True).to_csv(OUT / f"pairs_{sym}.csv.gz", index=False, float_format="%.4g")
            print(f"{sym} pairs {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["nq", "es", "gc"])
