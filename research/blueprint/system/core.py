"""Shared code for phases 3-5 (PLAN §14-16): the two candidate systems, their exit variants, the direction-neutral
control, vol-scaled costs and the summary statistics.

C1  S1 ORB continuation -> T3 close back across EMA9 (1m)
C2  S4 IB fade (narrow IB) -> T4 EMA9/21 cross (1m)
Entries are exactly as in phase 2b (entries/run_phase2b.py): first trigger per setup instance, next 1m open, 09:31-15:44.
"""
import numpy as np
import pandas as pd

from engine.data import load_split, SLIP, TICK, COST_PTS, PT_VALUE
from engine.levels import build_levels
from engine import sim
from entries import signals as S
from entries import setups as SU
from entries.triggers import build_all

CANDS = {"C1": ("S1 ORB cont", "T3 EMA9 reclaim"), "C2": ("S4 IB fade", "T4 EMA9/21 cross")}
DEFAULT_EXIT = {"C1": ("struct", "1.5R", 30), "C2": ("struct", "setup", 30)}
STOPS = ("struct", "0.05atr", "0.08atr")
TARGETS = ("1.0R", "1.5R", "2.0R", "setup", "scale")
HOLDS = (10, 20, 30)
FIT_END = pd.Timestamp("2023-07-09")
HALF = pd.Timestamp("2022-10-01")


# ------------------------------------------------------------------------------------------------- context / candidates
def context(split):
    d, L = build_levels(load_split(split))
    ctx = S.Ctx(d, L)
    ctx.split_arr = d.split.to_numpy()
    ctx.T = build_all(ctx)
    return ctx


def candidates(ctx, name, narrow_ib, split):
    """One row per entry candidate (before one-position-at-a-time), with the features phase 4 uses."""
    setup, trig = CANDS[name]
    inst = SU.build(ctx, 0.0, narrow_ib)              # narrow-ORB threshold only matters for S2, not used here
    inst = inst[inst.setup == setup]
    ev = ctx.T[trig]
    lowmin = pd.Series(ctx.l).rolling(10, min_periods=1).min().to_numpy()
    highmax = pd.Series(ctx.h).rolling(10, min_periods=1).max().to_numpy()
    L = ctx.L
    vr, vd = L.vwap_rth.to_numpy(float), L.vwap_day.to_numpy(float)
    rows = []
    for r in inst.itertuples(index=False):
        arr = ev[0] if r.side == 1 else ev[1]
        k = np.flatnonzero(arr[r.start:r.end])
        if not len(k):
            continue
        j = r.start + k[0]
        e = j + 1
        if e >= ctx.n or ctx.sess[e] != ctx.sess[j] or not (S.WIN0 <= ctx.hm[e] <= S.WIN1):
            continue
        if ctx.split_arr[e] != split:
            continue
        ref = ctx.o[e]
        atr = ctx.atr[e]
        stop = lowmin[j] - TICK if r.side == 1 else highmax[j] + TICK
        f = S.FLOOR_ATR * atr
        stop = min(stop, ref - f) if r.side == 1 else max(stop, ref + f)
        a = j - (ctx.hm[j] - 570)                     # 09:30 bar of this session (bars are contiguous in RTH)
        orb_w = ctx.h[a:a + 15].max() - ctx.l[a:a + 15].min() if ctx.hm[a] == 570 else np.nan
        s = r.side
        rows.append(dict(
            e=e, j=j, side=s, stop_struct=stop, tgt=r.target, sess=pd.Timestamp(ctx.sess[j]), atr=atr,
            f_mins=ctx.hm[j] - 570, f_orb_w=orb_w / atr, f_stop=abs(ref - stop) / atr, f_wait=j - r.start,
            f_vwap_rth=s * (ctx.c[j] - vr[j]) / atr, f_vwap_day=s * (ctx.c[j] - vd[j]) / atr,
            f_move5=s * (ctx.c[j] - ctx.c[max(j - 5, 0)]) / atr))
    return pd.DataFrame(rows)


def add_day_features(c, days):
    """gap / ATR (signed by side) and overnight range / ATR from the bias cache (known at 09:30)."""
    dd = days.set_index(pd.to_datetime(days.sess))[["gap_atr", "on_range_atr"]]
    x = c.join(dd, on="sess")
    x["f_gap"] = x.side * x.gap_atr
    x["f_on"] = x.on_range_atr
    return x.drop(columns=["gap_atr", "on_range_atr"])


# ---------------------------------------------------------------------------------------------------------- exits
def _scale(B, e, side, stop, t2, hold):
    """3 of 5 contracts at 1R, 2 at t2 (at least 1R); stop to break-even from the bar after 1R fills.
    Worked in side-normalised prices (shorts negated) so one long-only loop serves both."""
    last = B.last_rth[e]
    if last < e:
        return None
    sg = side
    O = sg * B.o
    Hn = B.h if sg == 1 else -B.l
    Ln = B.l if sg == 1 else -B.h
    C = sg * B.c
    fill = O[e] + SLIP
    st = sg * stop
    risk = fill - st
    if risk <= 0 or risk > sim.MAX_STOP:
        return None
    t1 = fill + risk
    r2 = min(max(sg * t2 - fill, risk), sim.MAX_TARGET)
    tt2 = fill + r2
    end = min(e + hold - 1, last)
    ex = {"A": None, "B": None}            # (price, slipped?)
    be = False
    mae = mfe = 0.0
    k = e
    for k in range(e, end + 1):
        cur = fill if be else st
        mae = min(mae, Ln[k] - fill)
        mfe = max(mfe, Hn[k] - fill)
        hit = None
        if k > e and O[k] <= cur:
            hit = O[k] - SLIP
        elif Ln[k] <= cur:
            hit = cur - SLIP
        if hit is not None:
            for leg in ("A", "B"):
                if ex[leg] is None:
                    ex[leg] = (hit, True)
            break
        if ex["A"] is None and Hn[k] >= t1 + TICK:
            ex["A"] = (t1, False)
            be = True
        if ex["B"] is None and Hn[k] >= tt2 + TICK:
            ex["B"] = (tt2, False)
        if ex["A"] is not None and ex["B"] is not None:
            break
    for leg in ("A", "B"):
        if ex[leg] is None:
            ex[leg] = (C[end] - SLIP, True)
            k = end
    gA, gB = ex["A"][0] - fill, ex["B"][0] - fill
    gross = (3 * gA + 2 * gB) / 5
    slip_n = 1 + (3 * ex["A"][1] + 2 * ex["B"][1]) / 5
    why = "target" if not (ex["A"][1] or ex["B"][1]) else ("stop" if gross < 0 else "mixed")
    net = gross - COST_PTS
    return dict(i_fill=e, i_exit=k, side=side, fill=sg * fill, stop=stop, target=sg * tt2, exit=np.nan, why=why,
                risk=risk, gross=gross, net=net, R=net / risk, mins=k - e + 1, mae=mae, mfe=mfe, slip_n=slip_n)


def stop_for(ctx, e, side, stop_struct, kind):
    if kind == "struct":
        return stop_struct
    k = 0.05 if kind == "0.05atr" else 0.08
    return ctx.o[e] + side * SLIP - side * k * ctx.atr[e]


def one(B, e, side, stop, tgt_kind, setup_tgt, hold):
    if tgt_kind.endswith("R"):
        x = sim.trade(B, e, side, stop, r_mult=float(tgt_kind[:-1]), max_hold=hold)
    elif tgt_kind == "setup":
        x = sim.trade(B, e, side, stop, target=setup_tgt, max_hold=hold)
    else:
        x = _scale(B, e, side, stop, setup_tgt, hold)
    if x is not None and "slip_n" not in x:
        x["slip_n"] = 1 + (x["why"] != "target")
    return x


def run_variant(ctx, c, stop_kind, tgt_kind, hold, control=True):
    """One position at a time, as in phases 2 / 2b. Adds the direction-neutral control (same bar, same bracket)."""
    rows, busy = [], -1
    for r in c.sort_values("e", kind="stable").itertuples(index=False):
        if r.e <= busy:
            continue
        stop = stop_for(ctx, r.e, r.side, r.stop_struct, stop_kind)
        x = one(ctx.B, r.e, r.side, stop, tgt_kind, r.tgt, hold)
        if x is None:
            continue
        d = r._asdict()
        d.update(x)
        if control:
            nets = []
            fill = ctx.o[r.e] + r.side * SLIP
            dist = abs(r.tgt - fill)
            for s2 in (1, -1):
                f2 = ctx.o[r.e] + s2 * SLIP
                y = one(ctx.B, r.e, s2, f2 - s2 * x["risk"], tgt_kind, f2 + s2 * dist, hold)
                if y is not None:
                    nets.append(y["net"])
            d["ctrl"] = np.mean(nets) if len(nets) == 2 else np.nan
        rows.append(d)
        busy = x["i_exit"]
    tr = pd.DataFrame(rows)
    if len(tr):
        tr["sess"] = pd.to_datetime(tr.sess)
    return tr


def vol_scaled(tr, dev_atr):
    """Net with commission and every slippage tick scaled by session ATR / median Dev ATR (PLAN §16)."""
    sc = tr.atr / dev_atr
    return tr.gross + tr.slip_n * SLIP - (tr.slip_n * SLIP + COST_PTS) * sc


# ---------------------------------------------------------------------------------------------------------- stats
def stats(tr, col="net"):
    if len(tr) < 5:
        return dict(n=len(tr))
    net = tr[col].to_numpy()
    months = max((tr.sess.max() - tr.sess.min()).days / 30.44, 1)
    gw, gl = net[net > 0].sum(), -net[net < 0].sum()
    yr = tr.groupby(tr.sess.dt.year)[col].sum()
    out = dict(n=len(tr), per_mo=len(tr) / months, win=100 * (net > 0).mean(), net=net.mean(),
               t_net=net.mean() / (net.std(ddof=1) / np.sqrt(len(net))), pf=gw / gl if gl else np.inf,
               tot=net.sum(), usd_mo=net.sum() * PT_VALUE / months,
               yrs_pos=f"{int((yr > 0).sum())}/{len(yr)}")
    if "ctrl" in tr:
        ed = (tr[col] - tr.ctrl).dropna().to_numpy()
        if len(ed) > 2:
            out.update(edge=ed.mean(), t_edge=ed.mean() / (ed.std(ddof=1) / np.sqrt(len(ed))))
    eq = np.cumsum(net) * PT_VALUE
    out["max_dd_usd"] = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    out["worst_day_usd"] = float(tr.groupby("sess")[col].sum().min() * PT_VALUE)
    if "mae" in tr:
        out.update(mae_med=tr.mae.median(), mfe_med=tr.mfe.median(), mins=tr.mins.mean(), risk=tr.risk.median())
    return out
