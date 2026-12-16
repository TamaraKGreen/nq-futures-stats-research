"""
Build the event table: one row per range (symbol x timeframe x session x slot) with its context and every outcome
measure, for the real forward path and for a matched GEOMETRY NULL.

Null: each range is paired with a random OTHER session's range of the same symbol, timeframe and clock slot in the
same calendar year. That session's forward 1-minute path is re-anchored on this range's close and rescaled by the
ratio of the two ranges' recent normal size (prior-20 same-slot median, in %). The null keeps real path behaviour
(fat tails, time-of-day volatility, the range's own geometry: width, where it closed) but cuts any link between
this range / its context and what happens next. Real minus null = information beyond geometry.

Output: research/output/break_context/events_<sym>.parquet  (not committed; ~1-2 min per symbol)
Run from the repo root:  python3 research/ranges/break_context/build.py [nq es gc]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.scripts.build_15y import load_15y
from research.ranges.break_context.engine import scan_breaks, scan_excursion, RET_NAMES, HORIZONS, NH
from research.ranges.break_context.context3 import context3
from research.ranges.break_context.context2 import extra_context, bucket_extra, room, LEVEL_GROUP, LEVELS, KEY_LEVELS

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "research" / "output" / "break_context"
OUT.mkdir(parents=True, exist_ok=True)
VOL = ROOT / "research" / "volatility" / "data" / "vol_indexes"
TICK = {"nq": 0.25, "es": 0.25, "gc": 0.1}
RTH = {"nq": (570, 960), "es": (570, 960), "gc": (500, 810)}     # minute of day [start, end)
INTRADAY = {"4h": 240, "1h": 60, "30m": 30, "15m": 15}
CONF = {"15m": 0, "30m": 1, "1h": 2, "ib": 3}                     # confirmation bar: 15m / 30m / 1h / 5m close; others 1h
DEV_END = pd.Timestamp("2022-01-01")
SEED = 7


def since_of(mod):
    return (mod - 1080) % 1440


def load_symbol(sym):
    df = load_15y(sym)
    wall = df.ts.dt.tz_localize(None)
    mod = (wall.dt.hour * 60 + wall.dt.minute).to_numpy()
    keep = (mod < 1020) | (mod >= 1080)                               # drop the 17:00-17:59 prints
    df = df.loc[keep, ["ts", "open", "high", "low", "close", "volume", "sess"]].reset_index(drop=True)
    df["mod"] = mod[keep].astype(np.int16)
    df["since"] = since_of(df["mod"]).astype(np.int16)
    sess_list = np.sort(df.sess.unique())
    df["sord"] = np.searchsorted(sess_list, df.sess.to_numpy()).astype(np.int64)
    df["clk"] = df.sord * 1380 + df.since.astype(np.int64)
    df["pos"] = np.arange(len(df))
    # valid sessions (same rule as range_descriptive): weekday, >= 85% of the symbol-year median bar count
    cnt = df.groupby("sess").size().rename("nb").reset_index()
    cnt["med"] = cnt.groupby(cnt.sess.dt.year).nb.transform("median")
    cnt["ok"] = (cnt.nb >= 0.85 * cnt.med) & (cnt.sess.dt.dayofweek < 5) & (cnt.sess > cnt.sess.min() + pd.Timedelta(days=7))
    ok = set(cnt.sess[cnt.ok])
    # confirmation bar ends (15 / 30 / 60 minute clock buckets)
    isend = np.zeros((4, len(df)), np.bool_)
    sv = df.since.to_numpy().astype(np.int64)
    so = df.sord.to_numpy()
    for k, m in enumerate((15, 30, 60, 5)):
        b = so * 10000 + sv // m
        isend[k, :-1] = b[:-1] != b[1:]
        isend[k, -1] = True
    return df, ok, isend, sess_list


def windows(df, sym):
    """All ranges as (tf, sess, slot, i0, i1, window start/end in 'since' minutes)."""
    a, b = RTH[sym]
    r0, r1 = since_of(a), since_of(b)
    parts = []

    def grp(mask, tf, slot_series, wstart, wend):
        d = df.loc[mask]
        key = [d.sess, slot_series[mask]] if slot_series is not None else [d.sess]
        g = d.groupby(key, sort=True)
        t = g.agg(i0=("pos", "first"), i1=("pos", "last"), sord=("sord", "first")).reset_index()
        if slot_series is None:
            t["slot"] = 0
        else:
            t = t.rename(columns={t.columns[1]: "slot"})
        t["tf"] = tf
        t["ws"] = wstart(t.slot) if callable(wstart) else wstart
        t["we"] = wend(t.slot) if callable(wend) else wend
        parts.append(t)

    sv = df.since
    grp(np.ones(len(df), bool), "daily", None, 0, 1380)
    grp(sv < 480, "asia", None, 0, 480)
    grp((sv >= 480) & (sv < 840), "london", None, 480, 840)
    grp(sv < r0, "overnight", None, 0, r0)
    grp((sv >= r0) & (sv < r1), "rth", None, r0, r1)
    grp((sv >= r0) & (sv < r0 + 60), "ib", None, r0, r0 + 60)          # initial balance: first RTH hour
    for tf, dur in INTRADAY.items():
        slot = (sv // dur).astype(np.int16)
        grp(np.ones(len(df), bool), tf, slot, lambda s, d=dur: s * d, lambda s, d=dur: np.minimum((s + 1) * d, 1380))
    w = pd.concat(parts, ignore_index=True)
    return w


def attach_levels(w, df):
    H, L, O, C = (df[c].to_numpy() for c in ("high", "low", "open", "close"))
    i0, i1 = w.i0.to_numpy(), w.i1.to_numpy()
    w["open"], w["close"] = O[i0], C[i1]
    hi = np.empty(len(w)); lo = np.empty(len(w))
    # windows of one timeframe never overlap: reduce over [i0, i1 + 1) pairs
    for tf, idx in w.groupby("tf").indices.items():
        o = idx[np.argsort(i0[idx])]
        cuts = np.empty(2 * len(o), np.int64)
        cuts[0::2], cuts[1::2] = i0[o], i1[o] + 1
        if cuts[-1] >= len(H):
            cuts = cuts[:-1]
        hi[o] = np.maximum.reduceat(H, cuts)[0::2]
        lo[o] = np.minimum.reduceat(L, cuts)[0::2]
    w["high"], w["low"] = hi, lo
    return w


def horizons(w, df, sess_list):
    """Checkpoint bar indexes (n, NH); -1 where the horizon is not available."""
    clk = df.clk.to_numpy()
    nb = len(clk)
    endclk = w.sord.to_numpy() * 1380 + w.we.to_numpy()
    dur = (w.we - w.ws).to_numpy()
    tf = w.tf.to_numpy()
    intr = np.isin(tf, list(INTRADAY))
    out = np.full((len(w), NH), -1, np.int64)
    sess_end = w.sord.to_numpy() * 1380 + 1380

    def idx_for(target, fits):
        j = np.searchsorted(clk, target, side="left") - 1
        ok = fits & (target <= clk[-1] + 1) & (j >= w.i1.to_numpy() + 1)
        return np.where(ok, j, -1)

    for k, m in enumerate((1, 2, 4)):
        tgt = endclk + m * dur
        fits = np.where(intr, tgt <= sess_end, True)
        out[:, k] = idx_for(tgt, fits)
    # natural horizons
    sym_r0 = w["r0"].to_numpy()
    sym_r1 = w["r1"].to_numpy()
    nat = np.full((len(w), 3), -1, np.int64)
    so = w.sord.to_numpy()
    t_eos = sess_end
    t_rth_open = so * 1380 + sym_r0
    t_11 = so * 1380 + 1020
    t_next_rth_close = (so + 1) * 1380 + sym_r1
    t_rth_close = so * 1380 + sym_r1
    # end of week: last session of the same ISO week
    sl = pd.Series(sess_list)
    wk = sl.dt.isocalendar()
    wkey = (wk.year.astype(int) * 100 + wk.week.astype(int)).to_numpy()
    last_in_week = pd.Series(np.arange(len(sl))).groupby(wkey).transform("max").to_numpy()
    t_eow = (last_in_week[so] + 1) * 1380
    true = np.ones(len(w), bool)
    # (n1, n2, n3) targets per range type; a target is used only when the range ends before it (engine.NATURAL)
    for name, tgts in [("intraday", (t_eos, t_rth_close, t_11)), ("asia", (t_rth_open, t_eos)),
                       ("london", (t_rth_open, t_eos)), ("overnight", (t_11, t_eos)), ("rth", (t_next_rth_close,)),
                       ("daily", (t_eow,)), ("ib", (t_rth_close, t_eos))]:
        m = intr if name == "intraday" else (tf == name)
        for q, tgt in enumerate(tgts):
            a = idx_for(tgt, true)
            nat[m, q] = np.where(tgt[m] > endclk[m], a[m], -1)
    out[:, 3:6] = nat
    hlen = np.where(out >= 0, clk[np.clip(out, 0, nb - 1)] - endclk[:, None] + 1, np.nan).astype(np.float32)
    return out, endclk, hlen


def context(w, sym, sess_list, df):
    w = w.sort_values(["tf", "slot", "sess"]).reset_index(drop=True)
    tick = TICK[sym]
    w["width"] = np.maximum(w.high - w.low, tick)
    w["pct"] = w.width / w.open * 100
    g = w.groupby(["tf", "slot"]).pct
    w["trail_med"] = g.transform(lambda s: s.shift(1).rolling(20, min_periods=20).median())
    w["rel"] = w.pct / w.trail_med
    # previous range of the same timeframe (previous slot; for daily / session ranges the previous session)
    w = w.sort_values(["tf", "sess", "slot"]).reset_index(drop=True)
    w["prev_rel"] = w.groupby("tf").rel.shift(1)
    # daily-level context
    d = w[w.tf == "daily"].set_index("sess")
    daily_pts_med = d.width.shift(1).rolling(20, min_periods=20).median()          # expected daily range, points
    w["exp_day_pts"] = w.sess.map(daily_pts_med)
    w["rv20"] = w.sess.map(d.trail_med)                                              # realised regime (daily, %)
    pdh, pdl = d.high.shift(1), d.low.shift(1)
    w["pdh"], w["pdl"] = w.sess.map(pdh), w.sess.map(pdl)
    on = w[w.tf == "overnight"].set_index("sess").rel
    w["on_rel"] = w.sess.map(on)
    # session-to-date range at the range end
    sH = df.groupby("sess").high.cummax().to_numpy()
    sL = df.groupby("sess").low.cummin().to_numpy()
    i1 = w.i1.to_numpy()
    w["used"] = (sH[i1] - sL[i1]) / w.exp_day_pts
    # overnight context only for ranges that start at / after the RTH open (known by then)
    after_open = (w.ws >= w.r0) & (w.ws < 1380)
    w.loc[~after_open | (w.tf.isin(["daily", "asia", "london", "overnight"])), "on_rel"] = np.nan
    w.loc[w.tf == "rth", "on_rel"] = w.loc[w.tf == "rth", "sess"].map(on)
    w.loc[w.tf == "daily", "used"] = np.nan
    # implied move: prior day's VIX (VXN for NQ)
    vix = pd.read_csv(VOL / "VIX.csv", parse_dates=["date"]).set_index("date").close.sort_index()
    vxn = pd.read_csv(VOL / "VXN.csv", parse_dates=["date"]).set_index("date").close.sort_index()

    def prior(series, dates):
        idx = series.index.searchsorted(dates.to_numpy(), side="left") - 1
        return np.where(idx >= 0, series.to_numpy()[np.clip(idx, 0, None)], np.nan)
    w["vix"] = prior(vix, w.sess)
    imp = prior(vxn if sym == "nq" else vix, w.sess)
    w["w_imp"] = w.pct / (imp / np.sqrt(252))
    return w


def bucketise(w):
    c = pd.DataFrame(index=w.index)
    c["rel"] = pd.cut(w.rel, [0, .6, .8, 1.0, 1.25, 1.6, np.inf], right=False,
                      labels=["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"])
    c["w_imp"] = w.groupby(["tf", "slot"]).w_imp.transform(
        lambda s: pd.qcut(s, 5, labels=False, duplicates="drop") + 1 if s.notna().sum() > 50 else np.nan)
    c["vix"] = pd.cut(w.vix, [0, 13, 16, 20, 25, 30, 200], right=False,
                      labels=["<13", "13-16", "16-20", "20-25", "25-30", "30+"])
    c["rv"] = pd.qcut(w.rv20, 5, labels=False) + 1
    c["prev_rel"] = pd.cut(w.prev_rel, [0, .6, 1.0, 1.6, 2.2, np.inf], right=False,
                           labels=["<0.6x", "0.6-1x", "1-1.6x", "1.6-2.2x", ">=2.2x"])
    c["on_rel"] = pd.cut(w.on_rel, [0, .6, .8, 1.0, 1.25, 1.6, np.inf], right=False,
                         labels=["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"])
    c["used"] = pd.cut(w.used, [0, .25, .5, .75, 1.0, 1.5, np.inf], right=False,
                       labels=["<25%", "25-50%", "50-75%", "75-100%", "100-150%", ">=150%"])
    c["weekday"] = w.sess.dt.dayofweek.map(dict(enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"])))
    cp = (w.close - w.low) / w.width
    c["close_pos"] = pd.cut(cp, [-0.01, 1 / 3, 2 / 3, 1.01], labels=["low third", "mid third", "high third"])
    c["candle"] = np.select([w.close > w.open, w.close < w.open], ["up", "down"], "flat")
    loc = np.select([w.close > w.pdh, w.close >= (w.pdh + w.pdl) / 2, w.close >= w.pdl, w.close < w.pdl],
                    ["above PDH", "upper half PD", "lower half PD", "below PDL"], "")
    c["pd_loc"] = pd.Series(loc, index=w.index).replace("", np.nan)
    for col in c:
        c[col] = c[col].astype("string")
    return c.add_prefix("ctx_")


def order_flow(df, w):
    """NQ only, 2020+: range delta / range volume from the research dataset (aggressor buy - sell)."""
    from research.scripts.load import load
    of = load("all")[["ts", "delta", "volume"]]
    m = df[["ts"]].merge(of, on="ts", how="left")
    dlt, vol = np.nan_to_num(m.delta.to_numpy()), np.nan_to_num(m.volume.to_numpy())
    has = m.delta.notna().to_numpy().astype(float)
    cd, cv, ch = (np.r_[0, np.cumsum(x)] for x in (dlt, vol, has))
    i0, i1 = w.i0.to_numpy(), w.i1.to_numpy() + 1
    cov = (ch[i1] - ch[i0]) / (i1 - i0)
    with np.errstate(invalid="ignore", divide="ignore"):
        imb = (cd[i1] - cd[i0]) / (cv[i1] - cv[i0])
    imb = np.where(cov >= 0.9, imb, np.nan)
    return pd.cut(pd.Series(imb), [-np.inf, -.1, -.03, .03, .1, np.inf],
                  labels=["strong sell (< -10%)", "sell (-10 to -3%)", "balanced", "buy (+3 to +10%)", "strong buy (> +10%)"])


def pick_donors(w, rng):
    """Same tf, slot and calendar year; a random other session. Returns donor row positions (-1 if none)."""
    donor = np.full(len(w), -1, np.int64)
    year = w.sess.dt.year.to_numpy()
    ok = w.trail_med.notna().to_numpy()
    keys = w.tf.astype(str) + "|" + w.slot.astype(str) + "|" + year.astype(str)
    for _, idx in pd.Series(np.arange(len(w))).groupby(keys.to_numpy()).groups.items():
        idx = np.asarray(idx)
        idx = idx[ok[idx]]
        if len(idx) < 3:
            continue
        perm = rng.permutation(len(idx))                    # random cyclic pairing: never matched to itself
        donor[idx[perm]] = idx[np.roll(perm, 1)]
    return donor


def run_symbol(sym, out_path=None):
    """out_path: where to save the events (default events_<sym>.parquet)."""
    t0 = time.time()
    df, ok, isend, sess_list = load_symbol(sym)
    w = windows(df, sym)
    w["r0"], w["r1"] = since_of(RTH[sym][0]), since_of(RTH[sym][1])
    w = attach_levels(w, df)
    w = context(w, sym, sess_list, df)
    w["valid_sess"] = w.sess.isin(ok)
    # partial windows inside valid sessions (e.g. early closes) - >= 85% of that year's usual bar count
    w["nb"] = w.i1 - w.i0 + 1
    nmed = w.groupby(["tf", "slot", w.sess.dt.year]).nb.transform("median")
    w["full_window"] = (w.nb >= 0.85 * nmed) | w.tf.isin(list(INTRADAY))
    w = w.reset_index(drop=True)
    hend, endclk, hlen = horizons(w, df, sess_list)
    vix3m = pd.read_csv(VOL / "VIX3M.csv", parse_dates=["date"]).set_index("date").close.sort_index()
    vixs = pd.read_csv(VOL / "VIX.csv", parse_dates=["date"]).set_index("date").close.sort_index()
    ts_ratio = (vixs / vix3m).dropna()
    ix = ts_ratio.index.searchsorted(w.sess.to_numpy(), side="left") - 1
    vix_ts = np.where(ix >= 0, ts_ratio.to_numpy()[np.clip(ix, 0, None)], np.nan)
    R, M = extra_context(w, df, sym, sess_list, TICK[sym], since_of(RTH[sym][0]), vix_ts)
    # room to run: nearest STRUCTURAL level (prior day / week / month and session highs and lows) beyond each edge;
    # the nearest VWAP level (session / RTH VWAP and +-1 / +-2 sd bands) is kept as a separate context
    ki = [LEVELS.index(k) for k in KEY_LEVELS]
    vi = [i for i, k in enumerate(LEVELS) if "vwap" in k]
    hw = (w.high.to_numpy(), w.low.to_numpy(), w.width.to_numpy())
    r_up, r_dn, t_up, t_dn = room(M[:, ki], *hw, TICK[sym], names=KEY_LEVELS)
    v_up, v_dn, _, _ = room(M[:, vi], *hw, TICK[sym], names=[LEVELS[i] for i in vi])
    if sym == "nq":
        R["flow"] = order_flow(df, w)
    print(f"{sym}: {len(w):,} ranges built in {time.time() - t0:.0f}s", flush=True)
    # normal 1-minute range and volume at each minute of the day (prior 20 sessions) for break speed / volume
    bar_rng = (df.high - df.low).to_numpy()
    tmp = pd.DataFrame({"mod": df["mod"].to_numpy(), "r": bar_rng, "v": df.volume.to_numpy().astype(float)})
    norm_rng = tmp.groupby("mod").r.transform(lambda x: x.shift(1).rolling(20, min_periods=10).mean()).to_numpy()
    norm_vol = tmp.groupby("mod").v.transform(lambda x: x.shift(1).rolling(20, min_periods=10).mean()).to_numpy()
    c_r, c_nr = np.r_[0, np.cumsum(bar_rng)], np.r_[0, np.cumsum(np.nan_to_num(norm_rng))]
    c_v, c_nv = np.r_[0, np.cumsum(tmp.v.to_numpy())], np.r_[0, np.cumsum(np.nan_to_num(norm_vol))]
    mod_arr = df["mod"].to_numpy()
    print(f"{sym}: minute norms in {time.time() - t0:.0f}s", flush=True)

    H, L, C = (df[c].to_numpy().astype(np.float64) for c in ("high", "low", "close"))
    clk = df.clk.to_numpy().astype(np.float64)
    hi, lo = w.high.to_numpy(), w.low.to_numpy()
    ro, rc = w.open.to_numpy(), w.close.to_numpy()
    start = (w.i1.to_numpy() + 1).astype(np.int64)
    start[start >= len(H)] = -1
    conf = w.tf.map(CONF).fillna(2).astype(np.int64).to_numpy()

    rng = np.random.default_rng(SEED)
    donor = pick_donors(w, rng)
    has = donor >= 0
    dd = np.where(has, donor, 0)
    # null path: donor's bars, re-anchored on this close and rescaled by the ratio of recent normal size (in %)
    n_start = np.where(has, start[dd], -1)
    n_hend = np.where(has[:, None], hend[dd], -1)
    n_endclk = endclk[dd].astype(np.float64)
    n_pc = rc[dd]
    tm = w.trail_med.to_numpy()
    n_s = np.where(has, (rc / rc[dd]) * (tm / tm[dd]), np.nan)

    res = {"real": {}, "null": {}}
    for kind, (st, he, ec, pc, s) in {
        "real": (start, hend, endclk.astype(np.float64), rc, np.ones(len(w))),
        "null": (n_start, n_hend, n_endclk, n_pc, n_s),
    }.items():
        out = res[kind]
        up_h, dn_h, pos_h, t_up1, t_dn1, t_hi, t_lo = scan_excursion(H, L, C, clk, hi, lo, rc, ec, st, he, pc, s)
        for k, h in enumerate(HORIZONS):
            out[f"exc_up_{h}"], out[f"exc_dn_{h}"], out[f"pos_{h}"] = up_h[:, k], dn_h[:, k], pos_h[:, k]
        out["t_up1"], out["t_dn1"] = t_up1, t_dn1
        out["t_hi"], out["t_lo"] = t_hi, t_lo
        for dname, cdef in (("touch", 0), ("close", 1)):
            (side, tb, rej, t_ext, t_ret, t_opp, ext_h, dep_h, eam, dae, jb, t_lvl, t_lvl_back,
             t_go, tmfe_h, vis_h) = scan_breaks(
                H, L, C, clk, isend, hi, lo, ro, rc, ec, st, he, pc, s, cdef, conf, r_up, r_dn)
            p = f"{dname}_"
            out[p + "side"], out[p + "tb"], out[p + "t_opp"] = side, tb, t_opp
            if cdef == 0:
                out[p + "rej"] = rej
            for q, x in enumerate(("025", "05", "1", "2")):
                out[p + f"t_ext{x}"] = t_ext[:, q]
            for q, nm in enumerate(RET_NAMES):
                out[p + f"t_ret_{nm}"] = t_ret[:, q]
            for k, h in enumerate(HORIZONS):
                out[p + f"ext_{h}"], out[p + f"dep_{h}"] = ext_h[:, k], dep_h[:, k]
                out[p + f"tmfe_{h}"], out[p + f"vis_{h}"] = tmfe_h[:, k], vis_h[:, k]
            out[p + "t_go05"], out[p + "t_go1"] = t_go[:, 0], t_go[:, 1]
            out[p + "ext_at_mid"], out[p + "dep_at_ext1"] = eam, dae
            out[p + "t_lvl"], out[p + "t_lvl_back"] = t_lvl, t_lvl_back
            rr = np.where(side == 1, r_up, np.where(side == -1, r_dn, np.nan))
            out[p + "room"] = rr.astype(np.float32)
            # ---- context known at the break (oriented by the break side)
            okb = (jb >= 4) & np.isin(side, (1, -1))
            j0, j1 = np.clip(jb - 4, 0, None), np.clip(jb + 1, 0, None)
            with np.errstate(invalid="ignore", divide="ignore"):
                spd = (c_r[j1] - c_r[j0]) / (c_nr[j1] - c_nr[j0])
                bv = (c_v[j1] - c_v[j0]) / (c_nv[j1] - c_nv[j0])
            dur = (w.we - w.ws).to_numpy()
            bt = {"tb_rel": pd.cut(tb / dur, [0, .05, .25, .5, 1, 2, np.inf], right=True,
                                   labels=["first 5% of length", "5-25%", "25-50%", "0.5-1x", "1-2x", "after 2x"]),
                  "speed": pd.cut(spd, [0, .75, 1.25, 2, 3, np.inf], labels=["< 0.75x normal", "0.75-1.25x", "1.25-2x", "2-3x", "> 3x normal"]),
                  "bvol": pd.cut(bv, [0, .75, 1.25, 2, 3, np.inf], labels=["< 0.75x normal", "0.75-1.25x", "1.25-2x", "2-3x", "> 3x normal"]),
                  "bhour": pd.Series(np.where(okb, (mod_arr[np.clip(jb, 0, None)] // 60).astype(int), -1)).map(lambda h: f"{h:02d}:00" if h >= 0 else None),
                  "room": pd.cut(rr, [0, .25, .5, 1, 2, np.inf], labels=["< 0.25 w", "0.25-0.5 w", "0.5-1 w", "1-2 w", ">= 2 w"]).astype("string"),
                  "lvl_type": pd.Series(np.where(side == 1, t_up, np.where(side == -1, t_dn, None))).map(LEVEL_GROUP),
                  "room_vwap": pd.cut(np.where(side == 1, v_up, np.where(side == -1, v_dn, np.nan)), [0, .25, .5, 1, 2, np.inf],
                                      labels=["< 0.25 w", "0.25-0.5 w", "0.5-1 w", "1-2 w", ">= 2 w"])}
            bt["room"] = pd.Series(bt["room"]).where(~(np.isin(side, (1, -1)) & np.isnan(rr)), "no level")
            bt["lvl_type"] = pd.Series(bt["lvl_type"]).where(~(np.isin(side, (1, -1)) & np.isnan(rr)), "no level")
            for k, v in bt.items():
                v = pd.Series(v).astype("string")
                v[~np.isin(side, (1, -1))] = pd.NA
                if k in ("speed", "bvol", "bhour"):
                    v[~okb] = pd.NA
                out[f"ctxb_{k}_{dname}"] = v.to_numpy()
        print(f"{sym} {kind}: scanned in {time.time() - t0:.0f}s", flush=True)

    base_cols = ["tf", "sess", "slot", "ws", "we", "open", "high", "low", "close", "width", "pct", "trail_med", "rel",
                 "prev_rel", "vix", "w_imp", "rv20", "on_rel", "used", "valid_sess", "full_window"]
    ev = w[base_cols].copy()
    ev["symbol"] = sym
    for k, h in enumerate(HORIZONS):
        ev[f"hlen_{h}"] = hlen[:, k]
        ev[f"nhlen_{h}"] = np.where(has, hlen[dd, k], np.nan).astype(np.float32)
    # null horizon length must be read against the null's own clock; it equals the real one by construction
    # (same tf and slot) except where the donor's horizon is missing
    ev["donor"] = donor
    ev = pd.concat([ev, bucketise(w), bucket_extra(R, w), context3(w, df)], axis=1)
    if "flow" in R:
        ev["ctx_flow"] = R["flow"].astype("string")
    ev["r_up"], ev["r_dn"] = r_up.astype(np.float32), r_dn.astype(np.float32)
    # previous range's break (same timeframe series): known when this range closes
    ts_ = pd.DataFrame({"tf": w.tf.astype(str), "sess": w.sess, "slot": w.slot,
                        "side": res["real"]["touch_side"], "tb": res["real"]["touch_tb"], "h1": hlen[:, 0]})
    ts_["b"] = np.where(np.isin(ts_.side, (1, -1)) & (ts_.tb <= ts_.h1), ts_.side, 0)
    ts_ = ts_.sort_values(["tf", "sess", "slot"])
    gb = ts_.groupby("tf").b
    p1, p2, p3 = gb.shift(1), gb.shift(2), gb.shift(3)
    ts_["prev_brk"] = p1.map({1: "previous broke up", -1: "previous broke down", 0: "previous no break"})
    ts_["brk_run"] = np.select([(p1 == 1) & (p2 == 1) & (p3 == 1), (p1 == -1) & (p2 == -1) & (p3 == -1), p3.isna()],
                               ["last 3 broke up", "last 3 broke down", ""], "mixed")
    ts_["brk_run"] = ts_.brk_run.replace("", pd.NA)
    ts_ = ts_.sort_index()
    ev["ctx_prev_brk"] = ts_.prev_brk.astype("string").to_numpy()
    ev["ctx_brk_run"] = ts_.brk_run.astype("string").to_numpy()
    real = pd.DataFrame(res["real"])
    null = pd.DataFrame(res["null"]).add_prefix("null_")
    ev = pd.concat([ev, real, null], axis=1)
    ev["tf"] = ev.tf.astype("category")
    ev.to_parquet(out_path or OUT / f"events_{sym}.parquet", index=False)
    print(f"{sym}: saved {len(ev):,} events, {ev.shape[1]} columns, {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["nq", "es", "gc"]):
        run_symbol(s)
