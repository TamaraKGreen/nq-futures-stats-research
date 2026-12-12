"""
1. IMPORTANCE: how much each context variable tells you beyond geometry, per symbol x range x horizon x break
   definition and measure:
     excess_b   = (actual_b - actual_all) - (baseline_b - baseline_all)          for each bucket b
     beyond     = sum_b n_b |excess_b| / sum_b n_b                                (points of % / widths)
     raw        = sum_b n_b |actual_b - actual_all| / sum_b n_b                   (includes geometry)
     holds      = share of cases (n-weighted) in buckets whose deviation from the period's overall rate has the same
                  sign in 2010-21 and 2022-26
2. PAIRS: two-way splits for the most informative variables (chosen from the importance table), actual and baseline,
   full sample.
Outputs: research/output/break_context/importance.csv.gz, pairs_<sym>.csv.gz (and .parquet copies for the export)
Run after summarise.py:  python3 research/ranges/break_context/rank.py [nq es gc]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.summarise import derive, CTX, BREAK_CTX, TF_ORDER, DEV_END
from research.ranges.break_context.engine import HORIZONS, NATURAL

OUT = Path(__file__).resolve().parents[3] / "research" / "output" / "break_context"
MEASURES = ["p_ret_mid", "p_ext1", "p_ret_far", "p_both", "p_up", "p_mid_first", "p_lvl", "p_lvl_back", "ext_p50", "dep_p50"]
PAIR_COLS = ["brk", "up", "ext1", "mid", "far", "both", "mid_first", "ext1_first", "lvl", "lvl_back"]
N_TOP = 6


def importance(s):
    rows = []
    keys = ["symbol", "tf", "horizon", "def"]
    real = s[s.kind == "real"]
    base = s[(s.kind == "baseline") & (s.period == "all")]
    for m in MEASURES:
        if m not in s:
            continue
        a = real[real.period == "all"][keys + ["context", "bucket", "n_brk", m]]
        allr = a[a.context == "all"].set_index(keys)[m].rename("r_all")
        b = base[keys + ["context", "bucket", m]].rename(columns={m: "b"})
        ball = b[b.context == "all"].set_index(keys).b.rename("b_all")
        dev = real[real.period == "dev"][keys + ["context", "bucket", m]].rename(columns={m: "dev"})
        tst = real[real.period == "test"][keys + ["context", "bucket", m]].rename(columns={m: "test"})
        devall = dev[dev.context == "all"].set_index(keys).dev.rename("dev_all")
        tstall = tst[tst.context == "all"].set_index(keys).test.rename("test_all")
        x = a[a.context != "all"].merge(b, on=keys + ["context", "bucket"], how="left") \
            .merge(dev, on=keys + ["context", "bucket"], how="left").merge(tst, on=keys + ["context", "bucket"], how="left")
        x = x.join(allr, on=keys).join(ball, on=keys).join(devall, on=keys).join(tstall, on=keys)
        x["excess"] = (x[m] - x.r_all) - (x.b - x.b_all)
        x["rawdev"] = x[m] - x.r_all
        x["agree"] = np.sign(x.dev - x.dev_all) == np.sign(x.test - x.test_all)
        x = x.dropna(subset=[m, "excess"])
        x = x[x.n_brk >= 50]
        x["w"] = x.n_brk
        g = x.groupby(keys + ["context"])
        r = pd.DataFrame({
            "beyond": g.apply(lambda d: np.average(d.excess.abs(), weights=d.w), include_groups=False),
            "raw": g.apply(lambda d: np.average(d.rawdev.abs(), weights=d.w), include_groups=False),
            "holds": g.apply(lambda d: 100 * np.average(d.agree, weights=d.w), include_groups=False),
            "buckets": g.size(), "n": g.w.sum()}).reset_index()
        r["measure"] = m
        rows.append(r)
    imp = pd.concat(rows, ignore_index=True)
    imp["group"] = np.where(imp.context.isin(BREAK_CTX), "at the break", "at the range close")
    return imp


def top_contexts(imp):
    """Most informative variables overall: median 'beyond geometry' x 'holds' over symbols / ranges, for the main
    retracement and extension measures."""
    x = imp[imp.measure.isin(["p_ret_mid", "p_ext1"]) & (imp.horizon == "2x") & (imp["def"] == "touch")]
    x = x[~x.context.isin(["tod", "bhour"])]                 # many buckets; shown on their own
    sc = x.assign(score=x.beyond * x.holds / 100).groupby("context").score.median().sort_values(ascending=False)
    return list(sc.index[:N_TOP]), sc


def pairs(sym, top):
    t0 = time.time()
    ev = pd.read_parquet(OUT / f"events_{sym}.parquet")
    ev["tf"] = ev.tf.astype(str)
    ev = ev[ev.valid_sess & ev.full_window & (ev.high > ev.low) & ev.rel.notna() & (ev.donor >= 0)].reset_index(drop=True)
    plist = [(a, b) for i, a in enumerate(top) for b in top[i + 1:]]
    out = []
    for tf in TF_ORDER:
        e = ev[ev.tf == tf]
        for h in HORIZONS:
            if e[f"hlen_{h}"].notna().mean() < 0.2:
                continue
            hl = {"h1": "1x", "h2": "2x", "h4": "4x"}.get(h) or NATURAL[tf][0 if h == "n1" else 1]
            if hl is None:
                continue
            for d in ("touch", "close"):
                for null in (False, True):
                    f = derive(e, h, d, null)
                    for c in top:
                        col = (f"{'null_' if null else ''}ctxb_{c}_{d}") if c in BREAK_CTX else f"ctx_{c}"
                        f[c] = e[col].to_numpy() if col in e else pd.NA
                    for a, b in plist:
                        if f[a].isna().all() or f[b].isna().all():
                            continue
                        g = f.groupby([a, b], observed=True)
                        r = g[[c for c in PAIR_COLS if c in f]].mean() * 100
                        r["n"] = g["n"].sum()
                        r["n_brk"] = g["brk"].sum()
                        r["ext_p50"] = g["ext"].median()
                        r["dep_p50"] = g["dep"].median()
                        r = r.reset_index().rename(columns={a: "a_bucket", b: "b_bucket"})
                        r = r.rename(columns={c: f"p_{c}" for c in PAIR_COLS})
                        r.insert(0, "b_ctx", b)
                        r.insert(0, "a_ctx", a)
                        r.insert(0, "kind", "baseline" if null else "real")
                        r.insert(0, "def", d)
                        r.insert(0, "horizon", hl)
                        r.insert(0, "tf", tf)
                        r.insert(0, "symbol", sym)
                        out.append(r)
        print(f"pairs {sym} {tf}: {time.time() - t0:.0f}s", flush=True)
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    s = pd.read_parquet(OUT / "summary.parquet")
    s["kind"] = s["kind"].fillna("baseline")
    imp = importance(s)
    imp.to_csv(OUT / "importance.csv.gz", index=False, float_format="%.4g")
    top, sc = top_contexts(imp)
    print("top contexts:", top)
    print(sc.head(15).round(2).to_string())
    (OUT / "pair_contexts.txt").write_text("\n".join(top))
    for sym in (sys.argv[1:] or ["nq", "es", "gc"]):
        p = pairs(sym, top)
        p.to_csv(OUT / f"pairs_{sym}.csv.gz", index=False, float_format="%.4g")
