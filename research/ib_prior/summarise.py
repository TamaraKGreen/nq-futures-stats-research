"""Tables for the prior-IB study.   python3 research/ib_prior/summarise.py
Writes research/ib_prior/results/cells.csv (every symbol x group x filter x bucket) and report.txt.

Columns (rates in % of days in the cell):
    high_first  IB high printed before the IB low (vs 50%: t_hf)
    up1 / dn1 / none   first break after the IB; rw_up1 / rw_dn1 = random walk; edge_up1 = up1 - rw_up1 (t_up1)
    broke_up / broke_dn / both, rw_both; close above / inside / below the IB
    ext_up / ext_dn  median extension beyond IBH / IBL on days that broke that side, in IB widths
    tag_pH / tag_pL  traded to the prior IB high / low after the IB
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "research" / "output" / "ib_prior"
RES = Path(__file__).resolve().parent / "results"
RES.mkdir(exist_ok=True)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)

FILTERS = [("open_loc", "Open vs prior IB"), ("rel", "Today's IB vs prior IB"), ("ib_va", "Today's IB vs prior value area"),
           ("open_va", "Open vs prior value area"), ("atr_reg", "Volatility: 14-day range vs last year"),
           ("vix_band", "Volatility: prior VIX close"), ("ib_w", "IB width vs last 20")]
ORDER = {"open_loc": ["above", "inside upper", "inside lower", "below"],
         "rel": ["above (no overlap)", "higher", "outside", "inside", "lower", "below (no overlap)"],
         "ib_va": ["above VA", "overlaps VAH", "engulfs VA", "inside VA", "overlaps VAL", "below VA"],
         "open_va": ["above VA", "inside VA", "below VA"], "atr_reg": ["low", "mid", "high"],
         "vix_band": ["<15", "15-20", "20-30", ">=30"], "ib_w": ["narrow <0.75x", "normal", "wide >=1.25x"]}


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    s = x.std(ddof=1)
    return x.mean() / (s / np.sqrt(len(x))) if len(x) > 2 and s > 0 else np.nan


def cell(g):
    n = len(g)
    r = dict(n=n)
    if n < 20:
        return r
    up = (g["first"] == "up").astype(float)
    dn = (g["first"] == "down").astype(float)
    rup = 0.5 * up + 0.5 * (g.rw_first == "up")
    rdn = 0.5 * dn + 0.5 * (g.rw_first == "down")
    hf = g.high_first.dropna()
    r.update(
        high_first=100 * hf.mean(), t_hf=tstat(hf - 0.5),
        up1=100 * up.mean(), rw_up1=100 * rup.mean(), edge_up1=100 * (up - rup).mean(), t_up1=tstat(up - rup),
        dn1=100 * dn.mean(), rw_dn1=100 * rdn.mean(), none=100 * (g["first"] == "none").mean(),
        broke_up=100 * g.broke_up.mean(), rw_broke_up=100 * g.rw_up.mean(),
        broke_dn=100 * g.broke_dn.mean(), rw_broke_dn=100 * g.rw_dn.mean(),
        both=100 * g.both.mean(), rw_both=100 * g.rw_both.mean(), t_both=tstat(g.both - g.rw_both),
        close_above=100 * (g.close_loc == "above IB").mean(), close_inside=100 * (g.close_loc == "inside IB").mean(),
        close_below=100 * (g.close_loc == "below IB").mean(),
        ext_up=g.ext_up[g.broke_up == 1].median(), ext_dn=g.ext_dn[g.broke_dn == 1].median(),
        tag_pH=100 * g.tag_pH.mean(), tag_pL=100 * g.tag_pL.mean(), ib_close_pos=g.p0_pos.median())
    return r


def main():
    X = pd.concat([pd.read_parquet(EV / f"days_{s}.parquet") for s in ("nq", "es", "gc")], ignore_index=True)
    X["inside"] = X.open_loc.str.startswith("inside")
    groups = {"all days": X, "open inside prior IB": X[X.inside], "open outside prior IB": X[~X.inside]}
    rows = []
    for sym in ("nq", "es", "gc"):
        for gname, G in groups.items():
            G = G[G.sym == sym]
            rows.append(dict(sym=sym, group=gname, filter="-", bucket="all", **cell(G)))
            for f, _ in FILTERS:
                for b in ORDER[f]:
                    rows.append(dict(sym=sym, group=gname, filter=f, bucket=b, **cell(G[G[f] == b])))
        # two-way inside opens: open half x today's IB vs prior IB
        I = X[(X.sym == sym) & X.inside]
        for half in ("inside upper", "inside lower"):
            for b in ORDER["rel"]:
                rows.append(dict(sym=sym, group=f"open {half} half", filter="rel", bucket=b,
                                 **cell(I[(I.open_loc == half) & (I.rel == b)])))
    C = pd.DataFrame(rows)
    C.to_csv(RES / "cells.csv", index=False, float_format="%.3f")

    cols = ["bucket", "n", "high_first", "up1", "rw_up1", "edge_up1", "t_up1", "dn1", "none", "both", "rw_both",
            "close_above", "close_inside", "close_below", "ext_up", "ext_dn", "tag_pH", "tag_pL"]
    lines = ["PRIOR-IB STUDY. Rates in % of days. high_first = IB high printed before IB low. up1 / dn1 = first break",
             "after the IB; rw_up1 = random walk from the IB close (same distances, direction removed); edge_up1 =",
             "up1 - rw_up1 with t over days. both / rw_both = both sides broken. ext_* = median extension in IB widths",
             "on days that broke that side. tag_pH / tag_pL = traded to the prior IB high / low after the IB.", ""]
    for sym in ("nq", "es", "gc"):
        for gname in list(groups) + ["open inside upper half", "open inside lower half"]:
            s = C[(C.sym == sym) & (C.group == gname)]
            if s.empty:
                continue
            lines.append(f"===== {sym.upper()}  {gname}")
            for f, title in [("-", "all")] + FILTERS:
                t = s[s["filter"] == f]
                if t.empty or (t.n < 20).all():
                    continue
                lines += [f"-- {title}", t[cols].round(1).to_string(index=False), ""]
    (RES / "report.txt").write_text("\n".join(lines))
    print(f"{len(C)} cells")


if __name__ == "__main__":
    main()
