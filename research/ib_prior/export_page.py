"""Write the explorer page research/ib_prior/explorer/index.html from results/cells.csv (summary statistics only).

    python3 research/ib_prior/export_page.py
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

WC = ["n", "high_first", "first_high", "first_low", "took_neither", "took_both", "other_side_too", "back_inside",
      "close_above", "close_inside", "close_below", "close_upper", "rel_above", "rel_higher", "rel_outside",
      "rel_inside", "rel_lower", "rel_below", "t_high", "t_low", "t_took", "w_ratio"]
AC = ["brk_up1", "brk_dn1", "brk_none", "both", "t_up", "t_dn", "up_q", "up_mid", "up_ext", "dn_q", "dn_mid", "dn_ext",
      "ext_up", "ext_up75", "ext_dn", "ext_dn75", "rclose_above", "rclose_inside", "rclose_below", "tag_pH_after",
      "tag_pL_after"]
TWO = {"w_ratio", "up_ext", "dn_ext", "ext_up", "ext_up75", "ext_dn", "ext_dn75"}


def val(c, v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    return round(float(v), 2) if c in TWO else int(round(float(v)))


C = pd.read_csv(HERE / "results" / "cells.csv.gz")
data = {}
for r in C.itertuples(index=False):
    key = f"{r.sym}|{r.rtype}|{r.slot}|{r.group}"
    cols = WC + (AC if not np.isnan(r.brk_up1) else [])
    row = [r.bucket] + [val(c, getattr(r, c)) for c in cols]
    data.setdefault(key, {}).setdefault(r.filter, []).append(row)
js = json.dumps(dict(WC=WC, AC=AC, D=data), separators=(",", ":"))
b64 = base64.b64encode(gzip.compress(js.encode(), 9)).decode()
tpl = (HERE / "explorer_template.html").read_text()
(OUT / "index.html").write_text(tpl.replace("/*DATA*/", b64))
print(f"wrote {OUT / 'index.html'} ({len(js) / 1e3:.0f} kB of data, {len(b64) / 1e3:.0f} kB gzipped)")
