"""
Higher-timeframe alignment for 1h / 30m / 15m ranges.

For every 1h, 30m and 15m range, take the last 4h block and the last 1h bar that had CLOSED by the time the range
STARTED (no overlap with the range; across the session break the previous session's last bar is used).
A bar is bullish if close - open > 0.1 x its width, bearish if < -0.1 x width, otherwise doji.

Range-close contexts (ctx_*):
  h4_dir     prior 4h: bull / bear / doji
  h1_dir     prior 1h: bull / bear / doji                              (30m / 15m)
  htf_align  prior 4h and 1h: both bull / both bear / mixed            (30m / 15m)
  htf_own    higher timeframe vs the range's own candle                 (HTF = 4h+1h for 30m / 15m, 4h for 1h)
Break-time contexts (ctxb_*_<def>, and null_ctxb_* on the baseline path's break side):
  htf_side   break with / against the higher-timeframe direction, or HTF mixed
  h4_side    break with / against the prior 4h, or 4h doji
  h1_side    break with / against the prior 1h, or 1h doji               (30m / 15m)

Then summarises just these contexts for the 1h / 30m / 15m ranges, merges them into summary_<sym>.csv.gz and
summary.parquet, and refreshes importance.csv.gz (pairs are left as they are).
Run after build.py (and cross.py):  python3 research/ranges/break_context/htf.py [nq es gc]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.summarise import summarise_symbol

OUT = Path(__file__).resolve().parents[3] / "research" / "output" / "break_context"
TARGETS = ["1h", "30m", "15m"]
CTX = ["h4_dir", "h1_dir", "htf_align", "htf_own"]
BCTX = ["htf_side", "h4_side", "h1_side"]
DIRL = {1: "bull", -1: "bear", 0: "doji"}


def bar_dir(o, c, w):
    b = np.where(w > 0, (c - o) / np.where(w > 0, w, 1), 0.0)
    return np.where(b > 0.1, 1, np.where(b < -0.1, -1, 0))


def prior_bar(ev, g_start, tf):
    """Direction of the last `tf` bar whose end <= g_start (index-aligned with g_start)."""
    h = ev[ev.tf == tf]
    hb = pd.DataFrame({"g": h.g_end.to_numpy(), "d": bar_dir(h.open.to_numpy(), h.close.to_numpy(), (h.high - h.low).to_numpy())})
    hb = hb.sort_values("g")
    q = pd.DataFrame({"g": g_start.to_numpy(), "i": np.arange(len(g_start))}).sort_values("g")
    m = pd.merge_asof(q, hb, on="g", direction="backward", allow_exact_matches=True)
    out = np.full(len(g_start), np.nan)
    out[m.i.to_numpy()] = m.d.to_numpy()
    return out


def side_label(side, d, word):
    lab = np.where(d == 0, f"{word} doji" if word != "HTF" else "HTF mixed",
                   np.where(side == d, f"break with {word}", f"break against {word}"))
    ok = np.isin(side, (1, -1)) & np.isfinite(d)
    return pd.Series(np.where(ok, lab, None), dtype="string").to_numpy()


def add_columns(sym):
    ev = pd.read_parquet(OUT / f"events_{sym}.parquet")
    tf = ev.tf.astype(str)
    sord = pd.Series(np.unique(ev.sess.to_numpy()))
    so = pd.Series(np.arange(len(sord)), index=sord).reindex(ev.sess.to_numpy()).to_numpy()
    ev["g_start"] = so * 1440 + ev.ws.astype(float).to_numpy()
    ev["g_end"] = so * 1440 + ev.we.astype(float).to_numpy()
    tmp = ev.assign(tf=tf)
    h4 = prior_bar(tmp, ev.g_start, "4h")
    h1 = prior_bar(tmp, ev.g_start, "1h")
    tgt = tf.isin(TARGETS).to_numpy()
    small = tf.isin(["30m", "15m"]).to_numpy()
    h4 = np.where(tgt, h4, np.nan)
    h1 = np.where(small, h1, np.nan)
    both = np.where(np.isnan(h4) | np.isnan(h1), np.nan, np.where((h4 == h1) & (h4 != 0), h4, 0))
    htf = np.where(small, both, h4)                                          # 1h ranges: the 4h alone
    lab = lambda x: pd.Series(x).map(DIRL).astype("string").to_numpy()      # noqa: E731
    ev["ctx_h4_dir"] = lab(h4)
    ev["ctx_h1_dir"] = lab(h1)
    ev["ctx_htf_align"] = pd.Series(both).map({1: "4h & 1h bull", -1: "4h & 1h bear", 0: "mixed"}).astype("string").to_numpy()
    own = ev.ctx_candle.astype("string").to_numpy()
    hw = pd.Series(htf).map({1: "HTF bull", -1: "HTF bear"})
    ow = pd.Series(own).map({"up": "range up", "down": "range down"})
    ho = (hw + ", " + ow).where(hw.notna() & ow.notna())
    ho = ho.where(~(pd.Series(htf) == 0), "HTF mixed")
    ev["ctx_htf_own"] = ho.where(pd.Series(tgt)).astype("string").to_numpy()
    for p in ("", "null_"):
        for d in ("touch", "close"):
            side = ev[f"{p}{d}_side"].to_numpy()
            ev[f"{p}ctxb_htf_side_{d}"] = side_label(side, htf, "HTF")
            ev[f"{p}ctxb_h4_side_{d}"] = side_label(side, h4, "4h")
            ev[f"{p}ctxb_h1_side_{d}"] = side_label(side, h1, "1h")
            if p:
                for c in ("htf_side", "h4_side", "h1_side"):
                    col = ev[f"null_ctxb_{c}_{d}"].copy()
                    col[ev.donor.to_numpy() < 0] = pd.NA
                    ev[f"null_ctxb_{c}_{d}"] = col
    ev = ev.drop(columns=["g_start", "g_end"])
    ev.to_parquet(OUT / f"events_{sym}.parquet", index=False)
    v = ev[tf.isin(TARGETS).to_numpy() & ev.valid_sess.to_numpy()]
    for c in ("ctx_h4_dir", "ctx_htf_align", "ctx_htf_own", "ctxb_htf_side_touch"):
        print(sym, c, v[c].value_counts(normalize=True).round(3).to_dict(), flush=True)


def merge_summary(sym, new):
    f = OUT / f"summary_{sym}.csv.gz"
    old = pd.read_csv(f, low_memory=False)
    old = old[~old.context.isin(CTX + BCTX)]
    pd.concat([old, new], ignore_index=True).to_csv(f, index=False, float_format="%.4g")


if __name__ == "__main__":
    syms = sys.argv[1:] or ["nq", "es", "gc"]
    for s in syms:
        t0 = time.time()
        add_columns(s)
        new = summarise_symbol(s, tfs=TARGETS, ctx=CTX, bctx=BCTX, with_all=False)
        merge_summary(s, new)
        print(f"{s}: {len(new)} rows, {time.time() - t0:.0f}s", flush=True)
    allr = [pd.read_csv(f, low_memory=False) for f in sorted(OUT.glob("summary_*.csv.gz"))]
    s = pd.concat(allr, ignore_index=True)
    s["kind"] = s["kind"].fillna("baseline")
    s.to_parquet(OUT / "summary.parquet", index=False)
    from research.ranges.break_context.rank import importance
    importance(s).to_csv(OUT / "importance.csv.gz", index=False, float_format="%.4g")
    print("summary rows", len(s))
