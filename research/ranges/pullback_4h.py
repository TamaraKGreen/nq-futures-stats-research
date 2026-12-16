"""
Pullbacks into the prior 4h candle, by 20% zone.

4h candles: blocks of the CME day from 18:00 (18-22, 22-02, 02-06, 06-10, 10-14, and the 3-hour 14-17 block).
Bull candle: close - open > 10% of the range; bear: < -10%; the rest (doji) are left out.
Zones run from the candle's extreme in its own direction: for a bull candle zone 1 is the top 20% (high down to
80%), zone 5 the bottom 20%; bear candles are mirrored from the low. "Depth" = how far price has come back from that
extreme, in candle ranges (0 = at the high of a bull candle, 1 = at its low, > 1 = through it).

After the candle closes (from the next minute, through the session break, in CME trading minutes):
  p_z2..p_z5, p_thru  share that trade into zone 2..5 / through the far extreme, within the next 4h and 8h
  p_cont              share that take out the candle's extreme in its own direction (new high of a bull candle)
  before_cont_*       share that reach each zone BEFORE taking out the extreme, within one trading day
  stop zone           where the deepest pullback ended before the extreme was taken out (cases that took it out)
Grouped by where the candle closed (close zone, same 20% bands), time of day and candle size vs its normal.

Geometry baseline: each candle is paired with another candle from the same 4h block and calendar year (random
cyclic pairing). That candle's real forward path is re-anchored on this close and rescaled to this block's recent
normal range size, then measured against THIS candle's zones. It keeps the candle's geometry (close position,
size, time of day) and drops any link between the candle and what follows.
Outputs: research/output/pullback_4h/summary.csv, README.md
Run from the repo root: python3 research/ranges/pullback_4h.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd
from numba import njit, prange

from research.ranges.break_context.build import load_symbol

OUT = Path(__file__).resolve().parents[2] / "research" / "output" / "pullback_4h"
OUT.mkdir(parents=True, exist_ok=True)
LEVELS = np.array([0.2, 0.4, 0.6, 0.8, 1.0], np.float64)    # zone 2 starts at 0.2 ... "through" at 1.0
W4, W8, WDAY = 240.0, 480.0, 1380.0
BLOCK = {0: "18-22", 1: "22-02", 2: "02-06", 3: "06-10", 4: "10-14", 5: "14-17"}
DEV_END = pd.Timestamp("2022-01-01")
SEED = 11


@njit(parallel=True, cache=True)
def scan(H, L, clk, st, cend, pc, s, close, hi, lo, d):
    """Per candle: depth by 4h / 8h, time of continuation, depth before continuation, time each level is reached."""
    n = len(st)
    dep4 = np.full(n, np.nan)
    dep8 = np.full(n, np.nan)
    t_cont = np.full(n, np.nan)
    dep_bc = np.full(n, np.nan)
    t_lvl = np.full((n, 5), np.nan)
    nb = len(H)
    for i in prange(n):
        j = st[i]
        if j < 0 or j >= nb or not np.isfinite(s[i]):
            continue
        rng = hi[i] - lo[i]
        if rng <= 0:
            continue
        dep = (hi[i] - close[i]) / rng if d[i] == 1 else (close[i] - lo[i]) / rng   # price starts at the close
        for k in range(5):
            if dep >= LEVELS[k]:
                t_lvl[i, k] = 0.0
        cont = False
        seen = False
        while j < nb:
            t = clk[j] - cend[i]
            if t > WDAY:
                break
            seen = True
            ph = close[i] + (H[j] - pc[i]) * s[i]
            pl = close[i] + (L[j] - pc[i]) * s[i]
            if d[i] == 1:
                dj = (hi[i] - pl) / rng
                cj = ph > hi[i]
            else:
                dj = (ph - lo[i]) / rng
                cj = pl < lo[i]
            if cj and not cont:
                cont = True
                t_cont[i] = t
                dep_bc[i] = dep                      # deepest pullback in the minutes before the new extreme
            if dj > dep:
                dep = dj
                for k in range(5):
                    if np.isnan(t_lvl[i, k]) and dep >= LEVELS[k]:
                        t_lvl[i, k] = t
            if t <= W4:
                dep4[i] = dep
            if t <= W8:
                dep8[i] = dep
            j += 1
        if seen and not cont:
            dep_bc[i] = dep                          # never took out the extreme within the day
    return dep4, dep8, t_cont, dep_bc, t_lvl


def candles(sym):
    df, ok, _, sess_list = load_symbol(sym)
    blk = (df.since.to_numpy() // 240).astype(np.int64)
    key = df.sord.to_numpy() * 10 + blk
    brk = np.r_[0, np.flatnonzero(key[1:] != key[:-1]) + 1]
    end = np.r_[brk[1:] - 1, len(df) - 1]
    H, L = df.high.to_numpy(np.float64), df.low.to_numpy(np.float64)
    c = pd.DataFrame({
        "sess": df.sess.to_numpy()[brk], "blk": blk[brk], "i0": brk, "i1": end, "nbar": end - brk + 1,
        "open": df.open.to_numpy()[brk], "close": df.close.to_numpy()[end],
        "high": np.maximum.reduceat(H, brk), "low": np.minimum.reduceat(L, brk)})
    full = np.where(c.blk == 5, 180, 240)
    c["valid"] = c.sess.isin(ok) & (c.nbar >= 0.85 * full) & (c.high > c.low)
    c["pct"] = (c.high - c.low) / c.open
    c["trail_med"] = c.pct.where(c.valid).groupby(c.blk).transform(lambda x: x.shift(1).rolling(20, min_periods=10).median())
    c["rel"] = c.pct / c.trail_med
    return df, c


def run(sym):
    t0 = time.time()
    df, c = candles(sym)
    H, L = df.high.to_numpy(np.float64), df.low.to_numpy(np.float64)
    clk = df.clk.to_numpy().astype(np.float64)
    rng = c.high - c.low
    body = (c.close - c.open) / rng
    c["dir"] = np.where(body > 0.1, 1, np.where(body < -0.1, -1, 0))
    use = c.valid & (c.dir != 0) & c.trail_med.notna()
    c = c[use].reset_index(drop=True)
    st = (c.i1.to_numpy() + 1).astype(np.int64)
    cend = clk[c.i1.to_numpy()]
    d = c.dir.to_numpy().astype(np.int64)
    args = (c.close.to_numpy(np.float64), c.high.to_numpy(np.float64), c.low.to_numpy(np.float64), d)
    real = scan(H, L, clk, st, cend, c.close.to_numpy(np.float64), np.ones(len(c)), *args)
    # donors: same block, same year
    donor = np.full(len(c), -1)
    r = np.random.default_rng(SEED)
    for _, idx in c.groupby([c.blk, c.sess.dt.year]).groups.items():
        idx = np.asarray(idx)
        if len(idx) < 3:
            continue
        p = r.permutation(len(idx))
        donor[idx[p]] = idx[np.roll(p, 1)]
    has = donor >= 0
    dd = np.where(has, donor, 0)
    cl, tm = c.close.to_numpy(), c.trail_med.to_numpy()
    n_s = np.where(has, (cl / cl[dd]) * (tm / tm[dd]), np.nan)
    null = scan(H, L, clk, np.where(has, st[dd], -1), cend[dd], cl[dd], n_s, *args)
    out = []
    for kind, (dep4, dep8, t_cont, dep_bc, t_lvl) in (("real", real), ("baseline", null)):
        e = c[["sess", "blk", "dir", "rel", "open", "high", "low", "close"]].copy()
        e["kind"] = kind
        e["dep4"], e["dep8"], e["t_cont"], e["dep_bc"] = dep4, dep8, t_cont, dep_bc
        for k in range(5):
            e[f"t_l{k}"] = t_lvl[:, k]
        out.append(e)
    ev = pd.concat(out, ignore_index=True)
    ev["symbol"] = sym
    print(f"{sym}: {len(c)} candles, {time.time() - t0:.0f}s", flush=True)
    return ev


ZN = ["zone 1", "zone 2", "zone 3", "zone 4", "zone 5", "through"]


def summarise(ev):
    rng = ev.high - ev.low
    cz_dist = np.where(ev.dir == 1, (ev.high - ev.close) / rng, (ev.close - ev.low) / rng)   # close's depth
    ev["close_zone"] = pd.cut(cz_dist, [-1e-9, .2, .4, .6, .8, 1.0 + 1e-9], labels=["closed in zone 1", "zone 2", "zone 3", "zone 4", "zone 5"])
    ev["direction"] = np.where(ev.dir == 1, "bull", "bear")
    ev["tod"] = ev.blk.map(BLOCK)
    ev["size"] = pd.cut(ev.rel, [0, .75, 1.33, np.inf], labels=["small (< 0.75x normal)", "normal", "large (> 1.33x)"])
    ev["period"] = np.where(ev.sess < DEV_END, "2010-21", "2022-26")
    ev["year"] = ev.sess.dt.year
    f = pd.DataFrame(index=ev.index)
    for w, col in (("4h", "dep4"), ("8h", "dep8")):
        x = ev[col]
        for k, lv in enumerate(LEVELS):
            f[f"{w}_{ZN[k + 1]}"] = np.where(x.notna(), (x >= lv) * 100.0, np.nan)
        tc = ev.t_cont
        f[f"{w}_cont"] = np.where(x.notna(), (tc <= (W4 if w == "4h" else W8)) * 100.0, np.nan)
    ok = ev.dep_bc.notna()
    for k in range(5):
        tl, tc = ev[f"t_l{k}"], ev.t_cont
        f[f"bc_{ZN[k + 1]}"] = np.where(ok, ((tl.notna()) & (tc.isna() | (tl < tc))) * 100.0, np.nan)
    f["day_cont"] = np.where(ok, ev.t_cont.notna() * 100.0, np.nan)
    stop = pd.cut(ev.dep_bc.where(ev.t_cont.notna()), [-1e-9, .2, .4, .6, .8, 1.0, np.inf], labels=ZN)
    for z in ZN:
        f[f"stop_{z}"] = np.where(ev.t_cont.notna(), (stop == z) * 100.0, np.nan)
    f["dep4_p50"] = ev.dep4
    f["dep_bc_p50"] = ev.dep_bc.where(ev.t_cont.notna())
    f["t_cont_p50"] = ev.t_cont
    f["n"] = 1
    keys = ["symbol", "kind", "direction"]
    rows = []
    for split in ["all", "close_zone", "tod", "size", "period"]:
        g = ev.assign(all="all")[keys + [split]]
        grp = f.join(g).groupby(keys + [split], observed=True)
        m = grp[[c for c in f.columns if c not in ("n", "dep4_p50", "dep_bc_p50", "t_cont_p50")]].mean()
        m["dep4_p50"] = grp.dep4_p50.median()
        m["dep_bc_p50"] = grp.dep_bc_p50.median()
        m["t_cont_p50"] = grp.t_cont_p50.median()
        m["n"] = grp.n.sum()
        m = m.reset_index().rename(columns={split: "bucket"})
        m.insert(3, "split", split)
        rows.append(m)
    # also close zone x period, for the dev / test check
    g = ev[keys + ["close_zone", "period"]]
    m = f.join(g).groupby(keys + ["close_zone", "period"], observed=True)[[c for c in f.columns if c.startswith(("4h_", "bc_"))]].mean().reset_index()
    m["bucket"] = m.close_zone.astype(str) + " | " + m.period
    m = m.drop(columns=["close_zone", "period"])
    m.insert(3, "split", "close_zone x period")
    rows.append(m)
    # share of years where zone-1-close bull/bear candles beat the baseline on 4h zone-3 / before-cont zone-3
    return pd.concat(rows, ignore_index=True)


if __name__ == "__main__":
    syms = sys.argv[1:] or ["nq", "es", "gc"]
    evs = [run(s) for s in syms]
    ev = pd.concat(evs, ignore_index=True)
    ev.to_parquet(OUT / "candles.parquet", index=False)
    s = summarise(ev)
    s.to_csv(OUT / "summary.csv", index=False, float_format="%.2f")
    print("rows", len(s))
