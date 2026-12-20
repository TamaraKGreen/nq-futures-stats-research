"""Python copy of the free Lorentzian Classification script as wrapped in lc_strategy.pine ("Rolling window" mode),
used to run an optimiser-sized grid of settings that would be impractical through TradingView one call at a time.

Copies: MLExtensions/2 feature functions (n_rsi, n_wt, n_cci, n_adx), filters (volatility, regime, ADX), the EMA
filter, KernelFunctions/2 rationalQuadratic + gaussian, the approximate nearest-neighbour loop (persistent distance
and prediction arrays, every 4th array index skipped, k*3/4 threshold), the signal / barsHeld state machine and the
strict 4-bar and dynamic kernel exits. Orders fill at the next bar's open, 1 contract, pyramiding 1, entries reverse.

Added (not in the free script): optional ATR stop and take-profit, checked intrabar with stop-first if both are hit.
"""
import math

import numpy as np
import pandas as pd
from numba import njit

POINT_USD = 20.0
COST_PTS = 0.75  # $2.50 per side commission + 1 tick slippage per side = $15 per round trip


# ---------------------------------------------------------------- Pine building blocks
@njit(cache=True)
def _sma_seeded(x, n, alpha_is_rma):
    """Pine ta.ema / ta.rma: seeded with the SMA of the first n valid values."""
    out = np.full(x.size, np.nan)
    alpha = 1.0 / n if alpha_is_rma else 2.0 / (n + 1)
    acc = 0.0
    cnt = 0
    prev = np.nan
    for i in range(x.size):
        v = x[i]
        if np.isnan(prev):
            if np.isnan(v):
                cnt = 0
                acc = 0.0
                continue
            acc += v
            cnt += 1
            if cnt == n:
                prev = acc / n
                out[i] = prev
        else:
            if not np.isnan(v):
                prev = alpha * v + (1 - alpha) * prev
            out[i] = prev
    return out


def ema(x, n):
    return x.copy() if n == 1 else _sma_seeded(np.asarray(x, float), n, False)


def rma(x, n):
    return _sma_seeded(np.asarray(x, float), n, True)


def sma(x, n):
    s = np.convolve(np.nan_to_num(x), np.ones(n), "valid") / n
    out = np.full(len(x), np.nan)
    out[n - 1:] = s
    return out


@njit(cache=True)
def _dev(x, m, n):
    out = np.full(x.size, np.nan)
    for i in range(n - 1, x.size):
        s = 0.0
        for j in range(i - n + 1, i + 1):
            s += abs(x[j] - m[i])
        out[i] = s / n
    return out


def rsi(c, n):
    ch = np.diff(c, prepend=np.nan)
    up = rma(np.where(np.isnan(ch), np.nan, np.maximum(ch, 0)), n)
    dn = rma(np.where(np.isnan(ch), np.nan, -np.minimum(ch, 0)), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(dn == 0, 100.0, np.where(up == 0, 0.0, 100 - 100 / (1 + up / dn)))
    r[np.isnan(up) | np.isnan(dn)] = np.nan
    return r


def cci(c, n):
    m = sma(c, n)
    d = _dev(c, m, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (c - m) / (0.015 * d)


@njit(cache=True)
def normalize(x):
    """MLExtensions.normalize(src, 0, 1): running all-history min/max."""
    out = np.full(x.size, np.nan)
    lo = 10e10
    hi = -10e10
    for i in range(x.size):
        v = x[i]
        if not np.isnan(v):
            lo = min(v, lo)
            hi = max(v, hi)
            out[i] = (v - lo) / max(hi - lo, 10e-10)
    return out


@njit(cache=True)
def _adx(h, l, c, n):
    """MLExtensions n_adx / filter_adx ADX (its own Wilder-style sums, then ta.rma of DX)."""
    N = c.size
    dx = np.full(N, np.nan)
    trs = 0.0
    pls = 0.0
    mns = 0.0
    for i in range(N):
        pc = c[i - 1] if i > 0 else 0.0
        ph = h[i - 1] if i > 0 else 0.0
        pl = l[i - 1] if i > 0 else 0.0
        tr = max(max(h[i] - l[i], abs(h[i] - pc)), abs(l[i] - pc))
        up = h[i] - ph
        dn = pl - l[i]
        dmp = max(up, 0.0) if up > dn else 0.0
        dmn = max(dn, 0.0) if dn > up else 0.0
        trs = trs - trs / n + tr
        pls = pls - pls / n + dmp
        mns = mns - mns / n + dmn
        dip = pls / trs * 100
        din = mns / trs * 100
        if dip + din > 0:
            dx[i] = abs(dip - din) / (dip + din) * 100
    return dx


def adx(h, l, c, n):
    return rma(_adx(h, l, c, n), n)


def atr(h, l, c, n):
    pc = np.roll(c, 1)
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    tr[0] = h[0] - l[0]
    return tr if n == 1 else rma(tr, n)


def n_rsi(c, a, b):
    return ema(rsi(c, a), b) / 100.0


def n_cci(c, a, b):
    return normalize(ema(cci(c, a), b))


def n_wt(hlc3, a, b):
    e1 = ema(hlc3, a)
    e2 = ema(np.abs(hlc3 - e1), a)
    with np.errstate(divide="ignore", invalid="ignore"):
        ci = (hlc3 - e1) / (0.015 * e2)
    wt1 = ema(ci, b)
    wt2 = sma(wt1, 4)
    wt2[:3] = np.nan
    return normalize(wt1 - wt2)


def n_adx(h, l, c, a):
    return adx(h, l, c, a) / 100.0


FEATURE_MENU = {
    "RSI14": ("RSI", 14, 1), "RSI9": ("RSI", 9, 1), "RSI21": ("RSI", 21, 1),
    "WT10_11": ("WT", 10, 11), "WT6_8": ("WT", 6, 8),
    "CCI20": ("CCI", 20, 1), "CCI14": ("CCI", 14, 1),
    "ADX20": ("ADX", 20, 2), "ADX14": ("ADX", 14, 2),
}
DEFAULT_SET = ("RSI14", "WT10_11", "CCI20", "ADX20", "RSI9")


def feature(bars, name):
    kind, a, b = FEATURE_MENU[name]
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    if kind == "RSI":
        return n_rsi(c, a, b)
    if kind == "CCI":
        return n_cci(c, a, b)
    if kind == "WT":
        return n_wt((h + l + c) / 3, a, b)
    return n_adx(h, l, c, a)


# ---------------------------------------------------------------- filters and kernel
def regime(o, h, l, c):
    src = (o + h + l + c) / 4
    N = src.size
    v1 = np.zeros(N)
    v2 = np.zeros(N)
    k = np.zeros(N)
    slope = np.full(N, np.nan)
    for i in range(N):
        p1 = v1[i - 1] if i else 0.0
        p2 = v2[i - 1] if i else 0.0
        pk = k[i - 1] if i else 0.0
        d = src[i] - src[i - 1] if i else np.nan
        v1[i] = 0.2 * d + 0.8 * p1 if i else 0.0
        v2[i] = 0.1 * (h[i] - l[i]) + 0.8 * p2
        om = abs(v1[i] / v2[i]) if v2[i] != 0 else 0.0
        al = (-om ** 2 + math.sqrt(om ** 4 + 16 * om ** 2)) / 8
        k[i] = al * src[i] + (1 - al) * pk
        if i:
            slope[i] = abs(k[i] - k[i - 1])
    e = ema(slope, 200)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (slope - e) / e


def kernels(c, h=8, r=8.0, x=25, lag=2):
    n = x + 2
    i = np.arange(n, dtype=float)
    w1 = (1 + i ** 2 / (h ** 2 * 2 * r)) ** (-r)
    w2 = np.exp(-i ** 2 / (2 * (h - lag) ** 2))
    win = np.lib.stride_tricks.sliding_window_view(c, n)[:, ::-1]  # row j: c[j+n-1], c[j+n-2], ...
    y1 = np.full(c.size, np.nan)
    y2 = np.full(c.size, np.nan)
    y1[n - 1:] = win @ w1 / w1.sum()
    y2[n - 1:] = win @ w2 / w2.sum()
    return y1, y2


# ---------------------------------------------------------------- the classifier
@njit(cache=True, fastmath=True)
def predict(F, close, ks, window):
    """Rolling-window approximate kNN exactly as lc_strategy.pine 'Rolling window' mode. F: (n, m) features.
    Returns (len(ks), n) predictions; one pass shares the distance computations across all k values."""
    n, m = F.shape
    nk = ks.size
    y = np.zeros(n, np.int8)
    for t in range(4, n):
        if close[t - 4] < close[t]:
            y[t] = -1
        elif close[t - 4] > close[t]:
            y[t] = 1
    kmax = 0
    for j in range(nk):
        kmax = max(kmax, ks[j])
    dist = np.zeros((nk, kmax + 1))
    lab = np.zeros((nk, kmax + 1))
    size = np.zeros(nk, np.int64)
    thr_idx = np.zeros(nk, np.int64)
    for j in range(nk):
        thr_idx[j] = int(round(ks[j] * 3 / 4))
    pred = np.zeros((nk, n))
    cur = np.zeros(nk)
    last = np.empty(nk)
    for t in range(n):
        if t + 1 > window:
            for j in range(nk):
                last[j] = -1.0
            for i in range(t + 1 - window, t + 1):
                d = 0.0
                for f in range(m):
                    d += math.log(1.0 + abs(F[t, f] - F[i, f]))
                if i % 4 == 0 or not (d == d):
                    continue
                for j in range(nk):
                    if d >= last[j]:
                        last[j] = d
                        s = size[j]
                        dist[j, s] = d
                        lab[j, s] = y[i]
                        s += 1
                        if s > ks[j]:
                            last[j] = dist[j, thr_idx[j]]
                            for q in range(s - 1):
                                dist[j, q] = dist[j, q + 1]
                                lab[j, q] = lab[j, q + 1]
                            s -= 1
                        size[j] = s
            for j in range(nk):
                tot = 0.0
                for q in range(size[j]):
                    tot += lab[j, q]
                cur[j] = tot
        for j in range(nk):
            pred[j, t] = cur[j]
    return pred


# ---------------------------------------------------------------- signals, exits and fills
@njit(cache=True)
def simulate(pred, filt, ema_up, ema_dn, y1, y2, smoothing, use_kernel, dynamic, ema_on,
             o, h, l, c, atr14, sl_atr, tp_atr, split, nsplit, cost):
    """Returns per split: trades, gross points, net points, gross win points, gross loss points (net)."""
    N = c.size
    out = np.zeros((nsplit, 5))
    signal = 0
    held = 0
    sig_hist = np.zeros(N, np.int8)
    buy_ok = np.zeros(N, np.bool_)
    sell_ok = np.zeros(N, np.bool_)
    start_l = np.zeros(N, np.bool_)
    start_s = np.zeros(N, np.bool_)
    bs_red_entry = -1
    bs_red_exit = -1
    bs_grn_entry = -1
    bs_grn_exit = -1
    prev_valid_long = False
    prev_valid_short = False
    pos = 0
    entry_px = 0.0
    entry_bar = 0
    stop = 0.0
    tgt = 0.0
    pend_l = False
    pend_s = False
    pend_xl = False
    pend_xs = False
    for t in range(N):
        # ---- fills at this bar's open for orders generated at t-1's close
        if t > 0 and (pend_l or pend_s or pend_xl or pend_xs):
            px = o[t]
            if pend_l and pos != 1:
                if pos == -1:
                    g = entry_px - px
                    sp = split[entry_bar]
                    if sp >= 0:
                        out[sp, 0] += 1; out[sp, 1] += g; out[sp, 2] += g - cost
                        if g - cost > 0: out[sp, 3] += g - cost
                        else: out[sp, 4] -= g - cost
                pos = 1; entry_px = px; entry_bar = t
                stop = px - sl_atr * atr14[t - 1] if sl_atr > 0 else -1e18
                tgt = px + tp_atr * atr14[t - 1] if tp_atr > 0 else 1e18
            elif pend_s and pos != -1:
                if pos == 1:
                    g = px - entry_px
                    sp = split[entry_bar]
                    if sp >= 0:
                        out[sp, 0] += 1; out[sp, 1] += g; out[sp, 2] += g - cost
                        if g - cost > 0: out[sp, 3] += g - cost
                        else: out[sp, 4] -= g - cost
                pos = -1; entry_px = px; entry_bar = t
                stop = px + sl_atr * atr14[t - 1] if sl_atr > 0 else 1e18
                tgt = px - tp_atr * atr14[t - 1] if tp_atr > 0 else -1e18
            else:
                if pend_xl and pos == 1 and entry_bar < t:
                    g = px - entry_px
                    sp = split[entry_bar]
                    if sp >= 0:
                        out[sp, 0] += 1; out[sp, 1] += g; out[sp, 2] += g - cost
                        if g - cost > 0: out[sp, 3] += g - cost
                        else: out[sp, 4] -= g - cost
                    pos = 0
                if pend_xs and pos == -1 and entry_bar < t:
                    g = entry_px - px
                    sp = split[entry_bar]
                    if sp >= 0:
                        out[sp, 0] += 1; out[sp, 1] += g; out[sp, 2] += g - cost
                        if g - cost > 0: out[sp, 3] += g - cost
                        else: out[sp, 4] -= g - cost
                    pos = 0
        pend_l = pend_s = pend_xl = pend_xs = False
        # ---- stop / target inside this bar (stop first when both are touched)
        if pos != 0 and (sl_atr > 0 or tp_atr > 0):
            ex = np.nan
            if pos == 1:
                if l[t] <= stop:
                    ex = min(stop, o[t]) if t > entry_bar else stop
                elif h[t] >= tgt:
                    ex = max(tgt, o[t]) if t > entry_bar else tgt
                if ex == ex:
                    g = ex - entry_px
            else:
                if h[t] >= stop:
                    ex = max(stop, o[t]) if t > entry_bar else stop
                elif l[t] <= tgt:
                    ex = min(tgt, o[t]) if t > entry_bar else tgt
                if ex == ex:
                    g = entry_px - ex
            if ex == ex:
                sp = split[entry_bar]
                if sp >= 0:
                    out[sp, 0] += 1; out[sp, 1] += g; out[sp, 2] += g - cost
                    if g - cost > 0: out[sp, 3] += g - cost
                    else: out[sp, 4] -= g - cost
                pos = 0
        # ---- indicator logic on this bar's close
        p = pred[t]
        prev_sig = signal
        if p > 0 and filt[t]:
            signal = 1
        elif p < 0 and filt[t]:
            signal = -1
        changed = signal != prev_sig
        held = 0 if changed else held + 1
        sig_hist[t] = signal
        eu = ema_up[t] if ema_on else True
        ed = ema_dn[t] if ema_on else True
        buy_ok[t] = signal == 1 and eu
        sell_ok[t] = signal == -1 and ed
        new_buy = buy_ok[t] and changed
        new_sell = sell_ok[t] and changed
        last_buy = t >= 4 and buy_ok[t - 4]
        last_sell = t >= 4 and sell_ok[t - 4]
        if t >= 2 and y1[t - 2] == y1[t - 2]:
            bear_rate = y1[t - 1] > y1[t]
            bull_rate = y1[t - 1] < y1[t]
            was_bear = y1[t - 2] > y1[t - 1]
            was_bull = y1[t - 2] < y1[t - 1]
            bear_chg = bear_rate and was_bull
            bull_chg = bull_rate and was_bear
            bull_x = y2[t] > y1[t] and y2[t - 1] <= y1[t - 1]
            bear_x = y2[t] < y1[t] and y2[t - 1] >= y1[t - 1]
            bull_s = y2[t] >= y1[t]
            bear_s = y2[t] <= y1[t]
        else:
            bear_rate = bull_rate = bear_chg = bull_chg = bull_x = bear_x = bull_s = bear_s = False
        alert_bull = bull_x if smoothing else bull_chg
        alert_bear = bear_x if smoothing else bear_chg
        is_bull = (bull_s if smoothing else bull_rate) if use_kernel else True
        is_bear = (bear_s if smoothing else bear_rate) if use_kernel else True
        sl_ = new_buy and is_bull and eu
        ss_ = new_sell and is_bear and ed
        start_l[t] = sl_
        start_s[t] = ss_
        bs_red_entry = 0 if ss_ else (bs_red_entry + 1 if bs_red_entry >= 0 else -1)
        bs_red_exit = 0 if alert_bull else (bs_red_exit + 1 if bs_red_exit >= 0 else -1)
        bs_grn_entry = 0 if sl_ else (bs_grn_entry + 1 if bs_grn_entry >= 0 else -1)
        bs_grn_exit = 0 if alert_bear else (bs_grn_exit + 1 if bs_grn_exit >= 0 else -1)
        valid_short = bs_red_exit >= 0 and bs_red_entry >= 0 and bs_red_exit > bs_red_entry
        valid_long = bs_grn_exit >= 0 and bs_grn_entry >= 0 and bs_grn_exit > bs_grn_entry
        end_l_dyn = bear_chg and prev_valid_long
        end_s_dyn = bull_chg and prev_valid_short
        prev_valid_long = valid_long
        prev_valid_short = valid_short
        sl4 = t >= 4 and start_l[t - 4]
        ss4 = t >= 4 and start_s[t - 4]
        end_l_str = ((held == 4 and last_buy) or (0 < held < 4 and new_sell and last_buy)) and sl4
        end_s_str = ((held == 4 and last_sell) or (0 < held < 4 and new_buy and last_sell)) and ss4
        dyn_ok = dynamic and (not ema_on) and (not smoothing)
        pend_l = sl_
        pend_s = ss_
        pend_xl = end_l_dyn if dyn_ok else end_l_str
        pend_xs = end_s_dyn if dyn_ok else end_s_str
    return out


class Market:
    """Everything that does not depend on the classifier settings, for one bar series."""

    def __init__(self, bars, split_edges):
        self.bars = bars
        self.o, self.h, self.l, self.c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        o, h, l, c = self.o, self.h, self.l, self.c
        self.vol_ok = atr(h, l, c, 1) > np.nan_to_num(atr(h, l, c, 10), nan=np.inf)
        self.regime = np.nan_to_num(regime(o, h, l, c), nan=-np.inf)
        self.adx14 = np.nan_to_num(adx(h, l, c, 14), nan=-np.inf)
        e = ema(c, 200)
        self.ema_up = np.nan_to_num(c > e) & ~np.isnan(e)
        self.ema_dn = (c < e) & ~np.isnan(e)
        self.atr14 = np.nan_to_num(atr(h, l, c, 14))
        self.y1, self.y2 = kernels(c)
        ts = bars["ts"]
        tz = ts.dt.tz
        self.split = np.full(c.size, -1, np.int64)
        for j, (a, b) in enumerate(split_edges):
            m = (ts >= pd.Timestamp(a, tz=tz)) & (ts < pd.Timestamp(b, tz=tz))
            self.split[m.to_numpy()] = j
        self.nsplit = len(split_edges)

    def features(self, names):
        return np.column_stack([feature(self.bars, n) for n in names])

    def filt(self, vol, reg_thr, adx_thr):
        f = np.ones(self.c.size, np.bool_)
        if vol:
            f &= self.vol_ok
        if reg_thr is not None:
            f &= self.regime >= reg_thr
        if adx_thr is not None:
            f &= self.adx14 > adx_thr
        return f

    def run(self, pred, filt, smoothing=False, use_kernel=True, dynamic=False, ema_on=False, sl=0.0, tp=0.0,
            cost=COST_PTS, kern=None):
        y1, y2 = kern if kern is not None else (self.y1, self.y2)
        return simulate(pred, filt, self.ema_up, self.ema_dn, y1, y2, smoothing, use_kernel, dynamic, ema_on,
                        self.o, self.h, self.l, self.c, self.atr14, sl, tp, self.split, self.nsplit, cost)
