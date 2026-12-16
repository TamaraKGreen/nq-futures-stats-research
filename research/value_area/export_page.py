"""Write the explorer page research/value_area/explorer/index.html from results/*.csv (summary statistics only).

    python3 research/value_area/export_page.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
OUT = HERE / "explorer"
OUT.mkdir(exist_ok=True)


def rows(df, cols, nd=1):
    out = []
    for r in df[cols].itertuples(index=False):
        out.append([None if (isinstance(v, float) and np.isnan(v)) else (round(v, nd) if isinstance(v, float) else v)
                    for v in r])
    return out


S = pd.read_csv(RES / "summary.csv")
C = pd.read_csv(RES / "context.csv")
Y = pd.read_csv(RES / "by_year.csv")
SH = pd.read_csv(RES / "open_share.csv")
C = C[C.n >= 20].copy()
ORDER = ["<0.5 VA", "0.5-0.8", "0.8-0.95", ">=0.95 (at the edge)", "narrow <0.75x", "normal", "wide >=1.25x",
         "<0.25 VA", "0.25-0.5", "0.5-1", ">=1 VA", "first 10%", "10-25%", "25-50%", "after 50%",
         "Q1 narrowest", "Q2", "Q3", "Q4", "Q5 widest"]
C["o"] = C.bucket.map({b: i for i, b in enumerate(ORDER)})
C = C.sort_values(["sym", "rtype", "profile", "variant", "side", "context", "o"])
data = dict(
    S=rows(S, ["sym", "rtype", "profile", "variant", "side", "n_out", "trig_pct", "n", "far", "rw_far", "edge", "t_edge",
               "poc", "rw_poc", "reexit", "t_far_med", "mae_med", "mfe_far_med", "d_far_med"], 2),
    C=rows(C, ["sym", "rtype", "profile", "variant", "side", "context", "bucket", "n", "far", "rw_far", "t_edge"]),
    Y=rows(Y[Y.n >= 10], ["sym", "rtype", "profile", "side", "year", "n", "far", "rw_far"]),
    H=rows(SH, ["sym", "rtype", "profile", "above", "below", "n_ranges"]),
)
js = json.dumps(data, separators=(",", ":"))
tpl = (HERE / "explorer_template.html").read_text()
(OUT / "index.html").write_text(tpl.replace("/*DATA*/null", js))
print(f"wrote {OUT / 'index.html'} ({len(js) / 1e3:.0f} kB of data)")
