"""
Prior-range study tables. Purely descriptive: % of ranges, median minutes, median distances in range widths.

cells.csv.gz: one row per sym x rtype x slot x group x filter x bucket.
  group   all / open inside prior / inside upper half / inside lower half / open above prior / open below prior
  filter  '-' (no filter) or one of FILTERS; bucket = its value
report.txt: the headline cells for every range type.

Run from the repo root: python3 research/ib_prior/summarise.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "research" / "output" / "ib_prior"
RES = Path(__file__).resolve().parent / "results"
RES.mkdir(exist_ok=True)

GROUPS = {"all": None, "open inside prior": ["inside upper", "inside lower"], "inside upper half": ["inside upper"],
          "inside lower half": ["inside lower"], "open above prior": ["above"], "open below prior": ["below"]}
FILTERS = ["open_loc", "rel", "r_va", "open_va", "atr_reg", "vix_band", "width", "high_first", "took_first",
           "close_vs_prior", "first_break"]
ORDER = {
    "open_loc": ["above", "inside upper", "inside lower", "below"],
    "rel": ["above (no overlap)", "higher", "outside", "inside", "lower", "below (no overlap)"],
    "r_va": ["above VA", "overlaps VAH", "engulfs VA", "inside VA", "overlaps VAL", "below VA"],
    "open_va": ["above VA", "inside VA", "below VA"],
    "atr_reg": ["low", "mid", "high"],
    "vix_band": ["<15", "15-20", "20-30", ">=30"],
    "width": ["narrow <0.75x", "normal", "wide >=1.25x"],
    "high_first": ["high first", "low first"],
    "took_first": ["high", "low", "neither"],
    "close_vs_prior": ["above", "inside", "below"],
    "first_break": ["up", "down", "none"],
}
REL = ORDER["rel"]


def pct(x):
    x = x.dropna()
    return 100 * x.mean() if len(x) else np.nan


def med(x):
    x = x.dropna()
    return x.median() if len(x) else np.nan


def q75(x):
    x = x.dropna()
    return x.quantile(0.75) if len(x) else np.nan


def cell(g):
    n = len(g)
    r = dict(n=n, high_first=pct(g.high_first), t_high=med(g.t_high), t_low=med(g.t_low))
    for k in REL:
        r["rel_" + k.split(" ")[0]] = 100 * (g.rel == k).mean()
    r.update(took_pH=pct(g.took_pH), took_pL=pct(g.took_pL), took_both=pct(g.took_pH * g.took_pL),
             took_neither=100 * (g.took_first == "neither").mean(),
             first_high=100 * (g.took_first == "high").mean(), first_low=100 * (g.took_first == "low").mean(),
             t_took=med(g.t_took))
    one = g[g.took_first.isin(["high", "low"])]
    r["other_side_too"] = pct(one.took_pH * one.took_pL)          # took one side, then the other as well
    r["back_inside"] = pct(g.back_inside)
    for k in ["above", "inside", "below"]:
        r["close_" + k] = 100 * (g.close_vs_prior == k).mean()
    r.update(close_upper=pct(g.close_upper), w_ratio=med(g.w_ratio))
    if g.first_break.notna().any():
        fb = g.first_break
        up, dn = g[fb == "up"], g[fb == "down"]
        r.update(brk_up1=100 * (fb == "up").mean(), brk_dn1=100 * (fb == "down").mean(),
                 brk_none=100 * (fb == "none").mean(), broke_up=pct(g.broke_up), broke_dn=pct(g.broke_dn),
                 both=pct(g.both), t_up=med(g.t_up), t_dn=med(g.t_dn),
                 ext_up=med(g.ext_up[g.broke_up == 1]), ext_up75=q75(g.ext_up[g.broke_up == 1]),
                 ext_dn=med(g.ext_dn[g.broke_dn == 1]), ext_dn75=q75(g.ext_dn[g.broke_dn == 1]),
                 up_q=pct(up.fb_q), up_mid=pct(up.fb_mid), up_depth=med(up.fb_depth), up_ext=med(up.fb_ext),
                 dn_q=pct(dn.fb_q), dn_mid=pct(dn.fb_mid), dn_depth=med(dn.fb_depth), dn_ext=med(dn.fb_ext),
                 rclose_above=100 * (g.close_vs_range == "above").mean(),
                 rclose_inside=100 * (g.close_vs_range == "inside").mean(),
                 rclose_below=100 * (g.close_vs_range == "below").mean(),
                 tag_pH_after=pct(g.tag_pH_after), tag_pL_after=pct(g.tag_pL_after))
    return r


def main():
    X = pd.concat([pd.read_parquet(SRC / f"rows_{s}.parquet") for s in ("nq", "es", "gc")], ignore_index=True)
    X["high_first"] = X.high_first.astype(float)
    X["hf_lab"] = np.where(X.high_first == 1, "high first", np.where(X.high_first == 0, "low first", ""))
    out = []
    for (sym, rt, sl), G in X.groupby(["sym", "rtype", "slot"], sort=False):
        has_after = G.first_break.notna().any()
        for gname, locs in GROUPS.items():
            g0 = G if locs is None else G[G.open_loc.isin(locs)]
            if not len(g0):
                continue
            out.append(dict(sym=sym, rtype=rt, slot=sl, group=gname, filter="-", bucket="all", **cell(g0)))
            for f in FILTERS:
                if f == "open_loc" and locs is not None:
                    continue
                if f == "first_break" and not has_after:
                    continue
                col = "hf_lab" if f == "high_first" else f
                for b in ORDER[f]:
                    g = g0[g0[col] == b]
                    if len(g):
                        out.append(dict(sym=sym, rtype=rt, slot=sl, group=gname, filter=f, bucket=b, **cell(g)))
    C = pd.DataFrame(out)
    C.round(2).to_csv(RES / "cells.csv.gz", index=False)
    report(C)
    print(f"{len(C):,} cells")


def report(C):
    cols = ["n", "high_first", "first_high", "first_low", "took_neither", "took_both", "other_side_too",
            "close_above", "close_inside", "close_below", "rel_higher", "rel_lower", "rel_inside", "rel_outside"]
    acols = ["n", "high_first", "brk_up1", "brk_dn1", "brk_none", "both", "up_mid", "dn_mid", "ext_up", "ext_dn",
             "tag_pH_after", "tag_pL_after"]
    lines = ["PRIOR-RANGE STUDY. % of ranges. high_first = range high printed before its low. first_high / first_low ="
             " prior range high / low traded through first (inside the current range); took_both = both prior sides;"
             " other_side_too = took one prior side, then the other too. close_* = range close vs the prior range."
             " rel_* = current range vs prior. For opening-hour ranges (*_ib): brk_* = first break of the range after"
             " it, to the end of its session; up_mid / dn_mid = back to the range midpoint after that first break;"
             " ext_* = median extension in range widths.", ""]
    for (sym, rt, sl), G in C.groupby(["sym", "rtype", "slot"], sort=False):
        lines.append(f"===== {sym.upper()}  {rt}" + (f" slot {sl}" if rt == "4h" else ""))
        g = G[G["filter"] == "-"].set_index("group")
        lines.append(g[cols].round(1).to_string())
        if g.brk_up1.notna().any():
            lines.append(g[acols].round(1).to_string())
        if rt in ("1h", "30m"):            # per-slot filter splits: see cells.csv.gz / the explorer
            lines.append("")
            continue
        ins = G[(G.group == "open inside prior") & (G["filter"].isin(["rel", "width"]))]
        lines.append(ins.set_index(["filter", "bucket"])[cols].round(1).to_string())
        lines.append("")
    (RES / "report.txt").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
