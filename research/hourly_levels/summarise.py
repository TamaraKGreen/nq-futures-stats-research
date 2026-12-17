"""
Hourly level retracement tables. Purely descriptive.

cells.csv.gz: one row per sym x source hour x level x window x filter x bucket with
  n        hours in the cell
  reach    % that traded back to the level inside the window
  t_med    median minutes from the start to the level (hours that reached it)
  mae_w, mae_w75   median / 75th percentile move the other way before reaching it, in widths of the source hour
  mae_pts, mae_pts75   the same in points
Windows: next (the next hour), to11 (to 11:00), rth (to the RTH close), day (to 17:00), rth_only (RTH open to close,
for hours ending at or before the RTH open). The hour's close is left out of the windows that start at the hour's
end (it is the starting price) and kept for rth_only.

Run from the repo root: python3 research/hourly_levels/summarise.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "research" / "output" / "hourly_levels"
RES = Path(__file__).resolve().parent / "results"
RES.mkdir(exist_ok=True)
FILTERS = ["loc", "dist_b", "side", "hour_dir", "width", "atr_reg", "vix_band", "dow"]
DIST = ["<0.25 w", "0.25-0.5 w", "0.5-1 w", "1-2 w", ">=2 w"]


def window(R, name):
    if name == "rth_only":
        X = R[R.lim_r.notna()].copy()
        X["t_"], X["lim"], X["mw"], X["mp"], X["d"], X["side_"], X["loc"] = (
            X.t_r, X.lim_r, X.mae_w_r, X.mae_pts_r, X.dist_r, X.side_r, X.rth_loc)
    else:
        lim = {"next": "lim_next", "to11": "lim_11", "rth": "lim_rth", "day": "lim_day"}[name]
        X = R[R[lim].notna() & (R.level != "close")].copy()
        X["t_"], X["lim"], X["mw"], X["mp"], X["d"], X["side_"], X["loc"] = (
            X.t, X[lim], X.mae_w, X.mae_pts, X.dist, X.side, X.start_loc)
    X["hit"] = (X.t_ < X.lim).astype(float)
    X.loc[X.hit == 0, ["t_", "mw", "mp"]] = np.nan
    a = X.d.abs()
    X["dist_b"] = np.select([a < 0.25, a < 0.5, a < 1, a < 2], DIST[:4], DIST[4])
    X["side"] = np.where(X.side_ == "above", "level above start", "level below start")
    X["win"] = name
    return X[["sym", "slot", "level", "win", "hit", "t_", "mw", "mp", "loc", "dist_b", "side", "hour_dir", "width",
              "atr_reg", "vix_band", "dow"]]


def agg(X, keys):
    g = X.groupby(keys, sort=False)
    out = g.agg(n=("hit", "size"), reach=("hit", "mean"), t_med=("t_", "median"), mae_w=("mw", "median"),
                mae_pts=("mp", "median"))
    q = g[["mw", "mp"]].quantile(0.75).rename(columns={"mw": "mae_w75", "mp": "mae_pts75"})
    out = out.join(q).reset_index()
    out["reach"] *= 100
    return out


def main():
    R = pd.concat([pd.read_parquet(SRC / f"rows_{s}.parquet") for s in ("nq", "es", "gc")], ignore_index=True)
    base = ["sym", "slot", "level", "win"]
    parts = []
    for wname in ["next", "to11", "rth", "day", "rth_only"]:
        X = window(R, wname)
        a = agg(X, base)
        a["filter"], a["bucket"] = "-", "all"
        parts.append(a)
        for f in FILTERS:
            b = agg(X[X[f] != ""], base + [f]).rename(columns={f: "bucket"})
            b["filter"] = f
            parts.append(b)
        print(wname, len(X), flush=True)
    C = pd.concat(parts, ignore_index=True)
    C = C[["sym", "slot", "level", "win", "filter", "bucket", "n", "reach", "t_med", "mae_w", "mae_w75", "mae_pts",
           "mae_pts75"]]
    C.round(3).to_csv(RES / "cells.csv.gz", index=False)
    # readable headline: reach % by hour x level, per window
    lines = ["HOURLY LEVEL RETRACEMENTS. % of hours whose level traded again inside the window. Rows: source hour"
             " (New York time). n per cell about 2,900-4,000.", ""]
    A = C[C["filter"] == "-"]
    for (sym, win), g in A.groupby(["sym", "win"], sort=False):
        t = g.pivot(index="slot", columns="level", values="reach")
        t = t[[c for c in ["high", "75%", "mid", "25%", "low", "open", "close"] if c in t]]
        t.index = [f"{(18 + s) % 24:02d}:00" for s in t.index]
        lines += [f"===== {sym.upper()}  window {win}", t.round(1).to_string(), ""]
    (RES / "report.txt").write_text("\n".join(lines))
    print(f"{len(C):,} cells")


if __name__ == "__main__":
    main()
