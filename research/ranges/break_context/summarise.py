"""
Summaries of the break-context event tables: every measure by every context bucket, for the real path and the
geometry null, over the full sample and the dev (< 2022) / test (>= 2022) periods.

Input : research/output/break_context/events_<sym>.parquet  (build.py)
Output: research/output/break_context/summary.parquet          (everything, used by the explorer export)
        research/output/break_context/summary_<sym>.csv.gz     (same, per symbol, committed)
Run from the repo root: python3 research/ranges/break_context/summarise.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.engine import HORIZONS, RET_NAMES, NATURAL

OUT = Path(__file__).resolve().parents[3] / "research" / "output" / "break_context"
DEV_END = pd.Timestamp("2022-01-01")
TF_ORDER = ["daily", "asia", "london", "overnight", "rth", "4h", "1h", "30m", "15m"]
CTX = ["rel", "w_imp", "vix", "rv", "prev_rel", "on_rel", "used", "tod", "weekday", "close_pos", "candle", "pd_loc",
       # added: levels, VWAP, averages, structure, volume / flow, regime
       "pd_taken", "pd_clv", "pw_loc", "pm_loc", "on_loc", "asia_loc", "lon_loc", "va_loc", "day_pos", "day_ext",
       "open18", "open00", "openRTH", "openWk", "displace", "vwap_z", "rvwap_z", "ema_pos", "ema20_dist", "ema20_slope",
       "sma_above", "sma200", "sma20_dist", "sma50_slope", "inside", "compress", "trend10", "prev_brk", "brk_run",
       "vol_rel", "flow", "vix_ts",
       # higher-timeframe alignment (htf.py; 1h / 30m / 15m only)
       "h4_dir", "h1_dir", "htf_align", "htf_own"]
BREAK_CTX = ["tb_rel", "speed", "bvol", "bhour", "room", "lvl_type", "room_vwap", "other", "htf_side", "h1_side", "h4_side"]   # known at the break
EXT_GRID = (0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
DEP_GRID = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)
KEY_P = ("up", "mid", "ext1", "far")          # proportions that get a cluster SE and a year-consistency score


def derive(ev, h, d, null):
    """Per-event outcome columns for horizon h, break definition d, real or null path."""
    p = "null_" if null else ""
    hl = ev[f"nhlen_{h}" if null else f"hlen_{h}"].to_numpy()
    side = ev[f"{p}{d}_side"].to_numpy()
    tb = ev[f"{p}{d}_tb"].to_numpy()
    by = lambda t: np.asarray(t <= hl)                      # noqa: E731  (NaN <= x is False)
    o = {}
    brk_any = by(tb) & np.isin(side, (1, -1, 2))
    br = by(tb) & np.isin(side, (1, -1))
    o["amb"] = np.where(np.isfinite(hl), (brk_any & (side == 2)).astype(float), np.nan)
    o["brk"] = np.where(np.isfinite(hl), br.astype(float), np.nan)
    B = lambda x: np.where(br, x, np.nan)                   # noqa: E731  (only defined for breaks)
    o["up"] = B(side == 1)
    o["tb"] = B(tb)
    t_opp = ev[f"{p}{d}_t_opp"].to_numpy()
    o["both"] = B(by(t_opp))
    if d == "touch":
        o["rej"] = B(ev[f"{p}touch_rej"].to_numpy())
    ext = ev[f"{p}{d}_ext_{h}"].to_numpy()
    dep = ev[f"{p}{d}_dep_{h}"].to_numpy()
    o["ext"], o["dep"] = B(ext), B(dep)
    for x in EXT_GRID:
        o[f"ext_ge{x}"] = B(ext >= x)
    for x in DEP_GRID:
        o[f"dep_ge{x}"] = B(dep >= x)
    t_ext1 = ev[f"{p}{d}_t_ext1"].to_numpy()
    for x in ("025", "05", "1", "2"):
        o[f"ext{x}"] = B(by(ev[f"{p}{d}_t_ext{x}"].to_numpy()))
    t_mid = ev[f"{p}{d}_t_ret_mid"].to_numpy()
    for nm in RET_NAMES:
        o[f"ret_{nm}"] = B(by(ev[f"{p}{d}_t_ret_{nm}"].to_numpy()))
    o["mid"], o["far"] = o["ret_mid"], o["ret_far"]
    o["ext1"] = o["ext1"]
    o["t_mid"] = np.where(br & by(t_mid), t_mid - tb, np.nan)
    hm, he = by(t_mid), by(t_ext1)
    o["mid_first"] = B(hm & (~he | (t_mid < t_ext1)))
    o["ext1_first"] = B(he & (~hm | (t_ext1 < t_mid)))
    o["same_bar"] = B(hm & he & (t_mid == t_ext1))
    o["neither"] = B(~hm & ~he)
    o["ext_before_mid"] = np.where(br & hm, ev[f"{p}{d}_ext_at_mid"].to_numpy(), np.nan)
    o["dep_before_ext1"] = np.where(br & he, ev[f"{p}{d}_dep_at_ext1"].to_numpy(), np.nan)
    o["opp_ext"] = np.where(br & by(t_opp), dep - 1.0, np.nan)
    pos = ev[f"{p}pos_{h}"].to_numpy()
    op = np.where(side == 1, pos, 1 - pos)                  # oriented: > 1 beyond the broken edge, < 0 beyond far
    o["end_pos"] = B(op)
    o["end_beyond"] = B(op > 1)
    o["end_inside"] = B((op >= 0) & (op <= 1))
    o["end_far"] = B(op < 0)
    # excursion from the range close (every range, broken or not)
    up, dn = ev[f"{p}exc_up_{h}"].to_numpy(), ev[f"{p}exc_dn_{h}"].to_numpy()
    ok = np.isfinite(hl) & np.isfinite(up)
    A = lambda x: np.where(ok, x, np.nan)                   # noqa: E731
    o["exc_up"], o["exc_dn"], o["exc_max"] = A(up), A(dn), A(np.maximum(up, dn))
    tu, td = ev[f"{p}t_up1"].to_numpy(), ev[f"{p}t_dn1"].to_numpy()
    bu, bd = by(tu), by(td)
    o["up1_first"] = A(bu & (~bd | (tu < td)))
    o["dn1_first"] = A(bd & (~bu | (td < tu)))
    o["both1"] = A(bu & bd)
    # next structural level beyond the broken edge (room to run)
    rr = ev[f"{p}{d}_room"].to_numpy()
    t_lvl, t_back = ev[f"{p}{d}_t_lvl"].to_numpy(), ev[f"{p}{d}_t_lvl_back"].to_numpy()
    hasr = br & np.isfinite(rr)
    hl_ = by(t_lvl)
    o["room_w"] = np.where(hasr, rr, np.nan)
    o["lvl"] = np.where(hasr, hl_, np.nan)
    o["lvl_before_mid"] = np.where(hasr, hl_ & (~hm | (t_lvl < t_mid)), np.nan)
    o["ext_past_lvl"] = np.where(hasr & hl_, ext - rr, np.nan)
    o["lvl_back"] = np.where(hasr & hl_, by(t_back), np.nan)
    o["n"] = np.where(np.isfinite(hl), 1.0, np.nan)
    return pd.DataFrame(o, index=ev.index)


MEANS = (["n", "brk", "amb", "up", "both", "rej"] + [f"ext_ge{x}" for x in EXT_GRID] + [f"dep_ge{x}" for x in DEP_GRID]
         + ["ext025", "ext05", "ext1", "ext2"] + [f"ret_{n}" for n in RET_NAMES]
         + ["mid_first", "ext1_first", "same_bar", "neither", "end_beyond", "end_inside", "end_far",
            "up1_first", "dn1_first", "both1", "lvl", "lvl_before_mid", "lvl_back"])
QUANTS = {"tb": (.25, .5, .75), "ext": (.1, .25, .5, .75, .9), "dep": (.25, .5, .75, .9), "t_mid": (.25, .5, .75),
          "ext_before_mid": (.5, .75, .9), "dep_before_ext1": (.5, .75, .9), "opp_ext": (.5, .75),
          "end_pos": (.25, .5, .75), "room_w": (.5,), "ext_past_lvl": (.5, .75), "exc_up": (.5, .75, .9), "exc_dn": (.5, .75, .9), "exc_max": (.25, .5, .75, .9)}


def aggregate(f, keys):
    g = f.groupby(keys, observed=True, sort=False)
    m = [c for c in MEANS if c in f]
    res = g[m].mean() * 100
    res["n"] = g["n"].sum()
    res["n_brk"] = g["brk"].sum()
    for c, qs in QUANTS.items():
        q = g[c].quantile(list(qs)).unstack()
        q.columns = [f"{c}_p{int(round(x * 100))}" for x in q.columns]
        res = res.join(q)
    # rename probability columns
    res = res.rename(columns={c: f"p_{c}" for c in m if c != "n"})
    return res


def cluster_se(f, keys, col):
    """Cluster-robust (by session) standard error of a proportion, in percentage points."""
    x = f[keys + ["sess", col]].dropna(subset=[col])
    s = x.groupby(keys + ["sess"], observed=True)[col].agg(["sum", "count"]).reset_index()
    p = s.groupby(keys, observed=True)[["sum", "count"]].transform("sum")
    pr = p["sum"] / p["count"]
    s["r2"] = (s["sum"] - pr * s["count"]) ** 2
    t = s.groupby(keys, observed=True).agg(r2=("r2", "sum"), N=("count", "sum"))
    return 100 * np.sqrt(t.r2) / t.N


def year_consistency(f, ctx, col):
    """Share of years (>= 30 cases in the bucket) where bucket rate - that year's overall rate has the sign of the
    full-sample difference."""
    x = f[["year", ctx, col]].dropna()
    yr = x.groupby("year")[col].mean()
    b = x.groupby([ctx, "year"], observed=True)[col].agg(["mean", "count"]).reset_index()
    b = b[b["count"] >= 30]
    b["diff"] = b["mean"] - b.year.map(yr)
    full = x.groupby(ctx, observed=True)[col].mean() - x[col].mean()
    b["agree"] = np.sign(b["diff"]) == np.sign(b[ctx].map(full))
    return 100 * b.groupby(ctx, observed=True).agree.mean()


def summarise_symbol(sym, tfs=TF_ORDER, ctx=None, bctx=None, with_all=True):
    """ctx / bctx: range-close / break-time contexts to summarise (default: all); with_all: include the 'all' rows."""
    ctx = CTX if ctx is None else ctx
    bctx = BREAK_CTX if bctx is None else bctx
    t0 = time.time()
    ev = pd.read_parquet(OUT / f"events_{sym}.parquet")
    ev["tf"] = ev.tf.astype(str)
    base = ev.valid_sess & ev.full_window & (ev.high > ev.low) & ev.rel.notna() & (ev.donor >= 0)
    ev = ev[base].reset_index(drop=True)
    ev["year"] = ev.sess.dt.year
    ev["period"] = np.where(ev.sess < DEV_END, "dev", "test")
    mins = (1080 + ev.ws.astype(int)) % 1440
    ev["ctx_tod"] = np.where(ev.tf.isin(["4h", "1h", "30m", "15m"]),
                             (mins // 60).astype(str).str.zfill(2) + ":" + (mins % 60).astype(str).str.zfill(2), np.nan)
    rows = []
    for tf in tfs:
        e = ev[ev.tf == tf]
        if e.empty:
            continue
        ctxcols = {c: e[f"ctx_{c}"] for c in ctx if f"ctx_{c}" in e}
        for h in HORIZONS:
            if e[f"hlen_{h}"].notna().mean() < 0.2:
                continue
            hl_label = {"h1": "1x", "h2": "2x", "h4": "4x"}.get(h) or NATURAL[tf][0 if h == "n1" else 1]
            if hl_label is None:
                continue
            for d in ("touch", "close"):
                for null in (False, True):
                    f = derive(e, h, d, null)
                    f["sess"], f["year"], f["period"] = e.sess.to_numpy(), e.year.to_numpy(), e.period.to_numpy()
                    for c, s in ctxcols.items():
                        f[c] = s.to_numpy()
                    for c in bctx:
                        col = f"{'null_' if null else ''}ctxb_{c}_{d}"
                        if col in e:
                            f[c] = e[col].to_numpy()
                    f["all"] = "all"
                    periods = [("all", f)] if null else [("all", f), ("dev", f[f.period == "dev"]),
                                                         ("test", f[f.period == "test"])]
                    for pname, fp in periods:
                        for cx in (["all"] if with_all else []) + [c for c in ctx + bctx if c in fp]:
                            if fp[cx].isna().all():
                                continue
                            a = aggregate(fp, [cx])
                            if not null and pname == "all":
                                for col in KEY_P:
                                    a[f"se_{col}"] = cluster_se(fp, [cx], col)
                                    if cx != "all":
                                        a[f"yc_{col}"] = year_consistency(fp, cx, col)
                            a = a.reset_index().rename(columns={cx: "bucket"})
                            a.insert(0, "context", cx)
                            a.insert(0, "period", pname)
                            a.insert(0, "kind", "baseline" if null else "real")
                            a.insert(0, "def", d)
                            a.insert(0, "horizon", hl_label)
                            a.insert(0, "hkey", h)
                            a.insert(0, "tf", tf)
                            a.insert(0, "symbol", sym)
                            rows.append(a)
        print(f"{sym} {tf}: done {time.time() - t0:.0f}s", flush=True)
    out = pd.concat(rows, ignore_index=True)
    out["bucket"] = out.bucket.astype(str)
    return out


if __name__ == "__main__":
    syms = sys.argv[1:] or ["nq", "es", "gc"]
    for s in syms:
        summarise_symbol(s).to_csv(OUT / f"summary_{s}.csv.gz", index=False, float_format="%.4g")
    allr = [pd.read_csv(f, low_memory=False) for f in sorted(OUT.glob("summary_*.csv.gz"))]
    pd.concat(allr, ignore_index=True).to_parquet(OUT / "summary.parquet", index=False)
    print("rows", sum(len(r) for r in allr))
