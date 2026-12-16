"""
Export the forming-range summaries for the explorer's forming page (explorer/forming.html).
One file per symbol, explorer/data/forming_<sym>.gzb64.txt: gzip-compressed JSON stored as base64 text (the artifact
host serves text types only), holding the all-slot table, the per-slot table and the high / low timing table.
Run from the repo root after forming.py:  python3 research/ranges/break_context/export_forming.py
"""
import base64
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.build import OUT
from research.ranges.break_context.forming import FORDER, TFS

DST = Path(__file__).resolve().parent / "explorer" / "data"
KEY = ["tf", "slot", "cp", "period", "context", "bucket", "kind"]


def pack(df, cols):
    """Rows as lists: key columns first, then values (% to 1 decimal, others to 3 significant figures)."""
    out = []
    for r in df[KEY + cols].itertuples(index=False):
        row = list(r[:len(KEY)])
        for c, v in zip(cols, r[len(KEY):]):
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                row.append(None)
            elif c == "n":
                row.append(int(v))
            elif c.startswith("p_"):
                row.append(round(float(v), 1))
            else:
                row.append(float(f"{v:.3g}"))
        out.append(row)
    return out


def put(name, obj):
    raw = gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), compresslevel=9, mtime=0)
    (DST / name).write_bytes(base64.b64encode(raw))


def main():
    for sym in ("nq", "es", "gc"):
        m = pd.read_csv(OUT / f"forming_{sym}.csv.gz", low_memory=False)
        s = pd.read_csv(OUT / f"forming_slots_{sym}.csv.gz", low_memory=False)
        t = pd.read_csv(OUT / f"forming_timing_{sym}.csv.gz", low_memory=False)
        cols = [c for c in m.columns if c not in KEY]
        tcols = list(t.columns)
        js = {"cols": cols, "main": pack(m, cols), "slot": pack(s, cols),
              "timing": {"cols": tcols, "rows": [[(round(float(v), 2) if isinstance(v, float) else v) for v in r]
                                                 for r in t.itertuples(index=False)]},
              "tfs": [tf for tf in TFS if tf in set(m.tf)],
              "slots": {tf: sorted(g.slot.unique().tolist()) for tf, g in s.groupby("tf")},
              "buckets": FORDER}
        put(f"forming_{sym}.gzb64.txt", js)
        print(sym, (DST / f"forming_{sym}.gzb64.txt").stat().st_size / 1e6, "MB")


if __name__ == "__main__":
    main()
