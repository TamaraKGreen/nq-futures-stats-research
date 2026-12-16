"""
Forming ranges: what a range looks like part-way through, and what the rest of it does.

For every range (15m / 30m / 1h / 4h bars, Asia, London, overnight, RTH, IB, daily) and three checkpoints (a quarter,
half and three quarters of the way through), take the partial range so far - its high, low, last close and which
extreme came first - and measure what happens by the range's end:
  does the high / low extend, both, neither (the range is already complete), the near / far side (the partial extreme
  the last close is nearer to), how much the range grows, where it closes, how soon the first new extreme comes.
Also, for every range, the minute its final high and low were set (as a share of the range's length).

Geometry baseline: as in the break study, the rest of the range is replaced by a donor's real path (same timeframe,
slot and year, another session) re-anchored on the checkpoint close and scaled to this range's normal size. Actual
minus baseline is what's left once ordinary volatility and the partial range's own shape are taken out.

Run from the repo root:  python3 research/ranges/break_context/forming.py [nq es gc]
Writes research/output/break_context/forming_<sym>.csv.gz, forming_slots_<sym>.csv.gz, forming_timing_<sym>.csv.gz
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd
from numba import njit, prange

from research.ranges.break_context.build import (load_symbol, windows, attach_levels, context, pick_donors, since_of,
                                                 RTH, OUT, INTRADAY)
from research.ranges.break_context.summarise import SLOTS

TFS = ["daily", "asia", "london", "overnight", "rth", "ib", "4h", "1h", "30m", "15m"]
CPS = (0.25, 0.5, 0.75)
CP_LAB = {0.25: "a quarter in", 0.5: "halfway", 0.75: "three quarters in"}
DEV_END = pd.Timestamp("2022-01-01")

FCTX = ["all", "part_rel", "pos", "first", "dir", "prev", "tod"]
FORDER = {
    "part_rel": ["< 0.25x normal", "0.25-0.5x", "0.5-0.75x", "0.75-1x", "1-1.5x", ">= 1.5x normal"],
    "pos": ["at the low (< 10%)", "lower third", "middle third", "upper third", "at the high (>= 90%)"],
    "first": ["high made first", "same minute", "low made first"],
    "dir": ["up from the open", "near the open", "down from the open"],
    "prev": ["previous bull", "previous doji", "previous bear"],
}


@njit(parallel=True, cache=True)
def _scan(H, L, C, since, i0, i1, ws, cps, di0, di1, dsc):
    n, K = cps.shape
    out = np.full((14, n, K), np.nan)
    thl = np.full((2, n), np.nan)
    for e in prange(n):
        a, b = i0[e], i1[e]
        # minute the final high / low was first set
        fh, fl = -1e18, 1e18
        for j in range(a, b + 1):
            if H[j] > fh:
                fh = H[j]
            if L[j] < fl:
                fl = L[j]
        jh, jl = -1, -1
        for j in range(a, b + 1):
            if jh < 0 and H[j] >= fh:
                jh = j
            if jl < 0 and L[j] <= fl:
                jl = j
        thl[0, e] = since[jh] - ws[e]
        thl[1, e] = since[jl] - ws[e]
        for k in range(K):
            c = cps[e, k]
            ph, pl, pc = -1e18, 1e18, 0.0
            jph, jpl, last = -1, -1, -1
            for j in range(a, b + 1):
                if since[j] >= c:
                    break
                if H[j] > ph:
                    ph = H[j]
                    jph = j
                if L[j] < pl:
                    pl = L[j]
                    jpl = j
                pc = C[j]
                last = j
            if last < 0 or last >= b or ph <= pl:
                continue
            rh, rl = -1e18, 1e18
            tnh, tnl = np.nan, np.nan
            for j in range(last + 1, b + 1):
                if H[j] > rh:
                    rh = H[j]
                if L[j] < rl:
                    rl = L[j]
                if np.isnan(tnh) and H[j] > ph:
                    tnh = since[j] - c + 1
                if np.isnan(tnl) and L[j] < pl:
                    tnl = since[j] - c + 1
            out[0, e, k], out[1, e, k], out[2, e, k] = ph, pl, pc
            out[3, e, k] = 1.0 if jph < jpl else (-1.0 if jpl < jph else 0.0)
            out[4, e, k], out[5, e, k], out[6, e, k] = rh, rl, C[b]
            out[7, e, k], out[8, e, k] = tnh, tnl
            # baseline: the donor's own path from the same clock minute, anchored on this checkpoint close
            da, db, s = di0[e], di1[e], dsc[e]
            if da < 0 or not np.isfinite(s):
                continue
            dj = -1
            for j in range(da, db + 1):
                if since[j] >= c:
                    dj = j
                    break
            if dj <= da:
                continue
            dpc = C[dj - 1]
            bh, bl = -1e18, 1e18
            bth, btl = np.nan, np.nan
            for j in range(dj, db + 1):
                x = pc + (H[j] - dpc) * s
                y = pc + (L[j] - dpc) * s
                if x > bh:
                    bh = x
                if y < bl:
                    bl = y
                if np.isnan(bth) and x > ph:
                    bth = since[j] - c + 1
                if np.isnan(btl) and y < pl:
                    btl = since[j] - c + 1
            out[9, e, k], out[10, e, k] = bh, bl
            out[11, e, k] = pc + (C[db] - dpc) * s
            out[12, e, k], out[13, e, k] = bth, btl
    return out, thl


def _cut(x, edges, labels):
    return pd.cut(x, edges, labels=labels, right=False).astype("object")


def outcomes(ph, pl, pc, rh, rl, fc, tnh, tnl):
    """Outcome columns for one path (real or baseline). Inputs are arrays of equal length."""
    pw = ph - pl
    near_hi = (pc - pl) >= 0.5 * pw                      # last close in the upper half: the high is the near side
    hi, lo = rh > ph, rl < pl
    nr, fr = np.where(near_hi, hi, lo), np.where(near_hi, lo, hi)
    fh, fl = np.maximum(ph, rh), np.minimum(pl, rl)
    fw = fh - fl
    ext_n = np.where(near_hi, rh - ph, pl - rl) / pw
    ext_f = np.where(near_hi, pl - rl, rh - ph) / pw
    tn, tf_ = np.where(near_hi, tnh, tnl), np.where(near_hi, tnl, tnh)
    cb_n = np.where(near_hi, fc > ph, fc < pl)
    cb_f = np.where(near_hi, fc < pl, fc > ph)
    first_new = np.fmin(tnh, tnl)
    o = {
        "hi": hi, "lo": lo, "both": hi & lo, "none": ~hi & ~lo, "near": nr, "far": fr,
        "near_only": nr & ~fr, "far_only": fr & ~nr,
        "near_first": np.where(nr & fr, tn < tf_, np.nan),
        "grow": fw / pw, "done": pw / fw,
        "ext_near": np.where(nr, ext_n, np.nan), "ext_far": np.where(fr, ext_f, np.nan),
        "cl_near": cb_n, "cl_far": cb_f, "cl_inside": ~cb_n & ~cb_f,
        "t_first": first_new,
    }
    return pd.DataFrame({k: (v.astype(float) if v.dtype == bool else v) for k, v in o.items()})


def build_symbol(sym, seed=7):
    t0 = time.time()
    df, ok, isend, sess_list = load_symbol(sym)
    w = windows(df, sym)
    w["r0"], w["r1"] = since_of(RTH[sym][0]), since_of(RTH[sym][1])
    w = attach_levels(w, df)
    w = context(w, sym, sess_list, df)           # adds width / trail_med (normal size), sorted by tf, sess, slot
    w["tf"] = w.tf.astype(str)
    w = w[w.tf.isin(TFS)].reset_index(drop=True)
    w["valid"] = w.sess.isin(ok)
    w["nb"] = w.i1 - w.i0 + 1
    nmed = w.groupby(["tf", "slot", w.sess.dt.year]).nb.transform("median")
    w["full"] = (w.nb >= 0.85 * nmed)
    # previous range of the same kind: candle direction (body > 10% of the width)
    w = w.sort_values(["tf", "sess", "slot"]).reset_index(drop=True)
    body = (w.close - w.open) / (w.high - w.low).where(w.high > w.low)
    cand = np.select([body > .1, body < -.1], ["previous bull", "previous bear"], "previous doji")
    w["prev"] = pd.Series(np.where(body.isna(), None, cand)).groupby(w.tf).shift(1)
    rng = np.random.default_rng(seed)
    donor = pick_donors(w, rng)
    has = donor >= 0
    dd = np.where(has, donor, 0)
    tm, op = w.trail_med.to_numpy(), w.open.to_numpy()
    dsc = np.where(has, (op / op[dd]) * (tm / tm[dd]), np.nan)
    dur = (w.we - w.ws).to_numpy()
    cps = np.stack([w.ws.to_numpy() + np.round(dur * f) for f in CPS], axis=1).astype(np.int64)
    out, thl = _scan(df.high.to_numpy().astype(np.float64), df.low.to_numpy().astype(np.float64),
                     df.close.to_numpy().astype(np.float64), df.since.to_numpy().astype(np.int64),
                     w.i0.to_numpy().astype(np.int64), w.i1.to_numpy().astype(np.int64),
                     w.ws.to_numpy().astype(np.int64), cps,
                     np.where(has, w.i0.to_numpy()[dd], -1).astype(np.int64),
                     np.where(has, w.i1.to_numpy()[dd], -1).astype(np.int64), dsc)
    keep = (w.valid & w.full & w.trail_med.notna() & (w.high > w.low)).to_numpy()
    clock = ((1080 + w.ws) % 1440)
    w["tod"] = (clock // 60).astype(int).map("{:02d}".format) + ":" + (clock % 60).astype(int).map("{:02d}".format)
    w["period"] = np.where(w.sess < DEV_END, "dev", "test")
    # timing of the final high / low within the range
    tim = pd.DataFrame({"tf": w.tf, "tod": w.tod, "hi_frac": thl[0] / dur, "lo_frac": thl[1] / dur})[keep]
    rows = []
    for k, f in enumerate(CPS):
        ph, pl, pc = out[0, :, k], out[1, :, k], out[2, :, k]
        ok_k = keep & np.isfinite(ph)
        base = w.loc[ok_k, ["tf", "tod", "period", "prev", "open", "sess", "ws", "we"]].copy()
        base["cp"] = f
        x = {i: out[i, ok_k, k] for i in range(14)}
        pw = x[0] - x[1]
        normal = (w.trail_med.to_numpy() / 100 * op)[ok_k]
        base["part_rel"] = _cut(pw / normal, [0, .25, .5, .75, 1, 1.5, np.inf], FORDER["part_rel"])
        base["pos"] = _cut((x[2] - x[1]) / pw, [-np.inf, .1, 1 / 3, 2 / 3, .9, np.inf], FORDER["pos"])
        base["first"] = np.select([x[3] > 0, x[3] < 0], ["high made first", "low made first"], "same minute")
        mv = (x[2] - base.open.to_numpy()) / pw
        base["dir"] = np.select([mv > .1, mv < -.1], ["up from the open", "down from the open"], "near the open")
        real = outcomes(x[0], x[1], x[2], x[4], x[5], x[6], x[7], x[8])
        hasb = np.isfinite(x[9])
        nul = outcomes(x[0], x[1], x[2], x[9], x[10], x[11], x[12], x[13])
        nul.loc[~hasb, :] = np.nan
        real.index = nul.index = base.index
        rows.append(pd.concat([base.drop(columns="open"), real, nul.add_prefix("b_")], axis=1))
    ev = pd.concat(rows, ignore_index=True)
    print(f"{sym}: {len(ev):,} checkpoint rows in {time.time() - t0:.0f}s", flush=True)
    return ev, tim


MEAN_M = ["hi", "lo", "both", "none", "near", "far", "near_only", "far_only", "near_first", "cl_near", "cl_far",
          "cl_inside"]
QUANT_M = {"grow": (.5, .75, .9), "done": (.5,), "ext_near": (.5, .75), "ext_far": (.5,), "t_first": (.5,)}


def _agg(g, prefix=""):
    """Summary of one group (actual or baseline columns)."""
    o = {"n": len(g)}
    for m in MEAN_M:
        v = g[prefix + m]
        o["p_" + m] = v.mean() * 100
    for m, qs in QUANT_M.items():
        v = g[prefix + m].dropna()
        for q in qs:
            o[f"{m}_p{int(q * 100)}"] = v.quantile(q) if len(v) else np.nan
    return o


def summarise(ev, by_slot=False):
    out = []
    slot_tfs = {tf: (sl if sl is not None else sorted(ev.loc[ev.tf == tf, "tod"].unique())) for tf, sl in SLOTS.items()}
    for tf, e in ev.groupby("tf"):
        if by_slot:
            if tf not in slot_tfs:
                continue
            groups = [(s, e[e.tod == s]) for s in slot_tfs[tf]]
        else:
            groups = [("all", e)]
        for slot, es in groups:
            for cp, ec in es.groupby("cp"):
                periods = [("all", ec)] if by_slot else [("all", ec), ("dev", ec[ec.period == "dev"]),
                                                         ("test", ec[ec.period == "test"])]
                for per, ep in periods:
                    for ctx in FCTX:
                        if ctx == "tod" and (by_slot or tf not in INTRADAY):
                            continue
                        it = [("all", ep)] if ctx == "all" else list(ep.groupby(ctx))
                        for bk, g in it:
                            if len(g) < 30:
                                continue
                            for kind, pre in (("real", ""), ("baseline", "b_")):
                                if kind == "baseline" and per != "all":
                                    continue
                                gb = g if kind == "real" else g[g.b_hi.notna()]
                                if len(gb) < 30:
                                    continue
                                r = {"tf": tf, "slot": slot, "cp": cp, "period": per, "context": ctx, "bucket": bk,
                                     "kind": kind}
                                r.update(_agg(gb, pre))
                                out.append(r)
    return pd.DataFrame(out)


def timing(tim):
    """Share of ranges whose final high / low was set in each fifth of the range, by timeframe and slot (fifths divide
    every range length into whole minutes)."""
    out = []
    bins = np.linspace(0, 1, 6)
    for tf, t in tim.groupby("tf"):
        groups = [("all", t)] + ([(s, g) for s, g in t.groupby("tod")] if tf in INTRADAY else [])
        for slot, g in groups:
            if len(g) < 100:
                continue
            r = {"tf": tf, "slot": slot, "n": len(g)}
            for side in ("hi", "lo"):
                h = np.histogram(np.clip(g[f"{side}_frac"], 0, .9999), bins)[0] / len(g) * 100
                for i, v in enumerate(h):
                    r[f"{side}_d{i}"] = v
            r["p_both_first_half"] = ((g.hi_frac < .5) & (g.lo_frac < .5)).mean() * 100
            r["p_either_first_q"] = ((g.hi_frac < .25) | (g.lo_frac < .25)).mean() * 100
            r["p_either_last_q"] = ((g.hi_frac >= .75) | (g.lo_frac >= .75)).mean() * 100
            out.append(r)
    return pd.DataFrame(out)


def main(syms):
    for sym in syms:
        t0 = time.time()
        ev, tim = build_symbol(sym)
        summarise(ev).to_csv(OUT / f"forming_{sym}.csv.gz", index=False, float_format="%.4g")
        summarise(ev, by_slot=True).to_csv(OUT / f"forming_slots_{sym}.csv.gz", index=False, float_format="%.4g")
        timing(tim).to_csv(OUT / f"forming_timing_{sym}.csv.gz", index=False, float_format="%.4g")
        print(f"{sym}: summaries done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main([s.lower() for s in sys.argv[1:]] or ["nq", "es", "gc"])
