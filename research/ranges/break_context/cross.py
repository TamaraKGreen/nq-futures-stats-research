"""
NQ vs ES at the moment of the break (break-time context), added to events_nq / events_es.

For each break, look at the OTHER index's same range (same timeframe, session and slot; the windows are identical)
and its own break of the same definition, measured from the same range close:
  "other broke same side first"   the other index had already broken (at or before this minute) the same way
  "other broke opposite first"    it had already broken the other way
  "other not yet broken"          it had not broken by this minute
For the geometry baseline the break time comes from the baseline path, compared with the other index's real breaks
in the donor session, so both sides of the comparison share one forward path.
Run after build.py for nq and es:  python3 research/ranges/break_context/cross.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[3] / "research" / "output" / "break_context"
LAB = {0: "other not yet broken", 1: "other broke same side first", 2: "other broke opposite first"}


def state(side, tb, o_side, o_tb):
    ok = np.isin(side, (1, -1)) & np.isfinite(tb)
    o_ok = np.isin(o_side, (1, -1)) & np.isfinite(o_tb) & (o_tb <= tb)
    s = np.where(o_ok & (o_side == side), 1, np.where(o_ok, 2, 0))
    return pd.Series(np.where(ok, pd.Series(s).map(LAB), None), dtype="string")


def main():
    cols = ["tf", "sess", "slot", "donor"] + [f"{k}{d}_{v}" for k in ("", "null_") for d in ("touch", "close") for v in ("side", "tb")]
    ev = {s: pd.read_parquet(OUT / f"events_{s}.parquet") for s in ("nq", "es")}
    for me, other in (("nq", "es"), ("es", "nq")):
        a, b = ev[me], ev[other]
        a_keys = a[["tf", "sess", "slot"]].astype({"tf": str})
        ob = b[["tf", "sess", "slot", "touch_side", "touch_tb", "close_side", "close_tb"]].astype({"tf": str})
        m = a_keys.merge(ob, on=["tf", "sess", "slot"], how="left")
        dkeys = a_keys.iloc[np.clip(a.donor.to_numpy(), 0, None)].reset_index(drop=True)
        md = dkeys.merge(ob, on=["tf", "sess", "slot"], how="left")
        for d in ("touch", "close"):
            a[f"ctxb_other_{d}"] = state(a[f"{d}_side"].to_numpy(), a[f"{d}_tb"].to_numpy(),
                                         m[f"{d}_side"].to_numpy(), m[f"{d}_tb"].to_numpy()).to_numpy()
            ns = state(a[f"null_{d}_side"].to_numpy(), a[f"null_{d}_tb"].to_numpy(),
                       md[f"{d}_side"].to_numpy(), md[f"{d}_tb"].to_numpy())
            ns[a.donor.to_numpy() < 0] = pd.NA
            a[f"null_ctxb_other_{d}"] = ns.to_numpy()
        a.to_parquet(OUT / f"events_{me}.parquet", index=False)
        print(me, a[f"ctxb_other_touch"].value_counts(normalize=True).round(3).to_dict())


if __name__ == "__main__":
    main()
