"""Write the explorer page research/hourly_levels/explorer/index.html from results/cells.csv.gz (summary stats only).

    python3 research/hourly_levels/export_page.py
"""
import base64
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "explorer"
OUT.mkdir(exist_ok=True)


def v(x, nd):
    return None if (x is None or (isinstance(x, float) and np.isnan(x))) else round(float(x), nd)


C = pd.read_csv(HERE / "results" / "cells.csv.gz")
D = {}
for r in C.itertuples(index=False):
    D.setdefault(f"{r.sym}|{r.slot}|{r.level}|{r.win}", {}).setdefault(r.filter, []).append(
        [r.bucket, int(r.n), v(r.reach, 1), v(r.t_med, 0), v(r.mae_w, 2), v(r.mae_w75, 2), v(r.mae_pts, 2),
         v(r.mae_pts75, 2)])
js = json.dumps(D, separators=(",", ":"))
b64 = base64.b64encode(gzip.compress(js.encode(), 9)).decode()
tpl = (HERE / "explorer_template.html").read_text()
(OUT / "index.html").write_text(tpl.replace("/*DATA*/", b64))
print(f"wrote {OUT / 'index.html'} ({len(js) / 1e3:.0f} kB of data, {len(b64) / 1e3:.0f} kB gzipped)")
