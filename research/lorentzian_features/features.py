"""The 29 candidate features (PLAN.md section 5), each scaled to 0-1 using only past and current bars.

make_features(h, scale=1.0, cols=None) -> DataFrame, one column per feature.
`scale` multiplies every indicator length (for the +-30% stability check). Fixed-range oscillators are rescaled by
their known range; unbounded ones use a rolling 100-bar min-max (the indicator's custom-source Normalize).
"""
import numpy as np
import pandas as pd
from numba import njit

NORM_LEN = 100

FAMILIES = {
    "momentum":   ["rsi14", "rsi9", "stoch14", "cci20", "wt", "roc10", "willr14", "macd_hist"],
    "trend":      ["adx14", "ema50_slope", "dist_ema200", "aroon25", "ema20_50"],
    "volatility": ["atr_pct", "bbw20", "rv20", "range_ratio", "atr_ratio"],
    "volume":     ["relvol_hod", "mfi14", "cmf20", "obv_slope", "delta24", "vwap_dist"],
    "location":   ["pos24", "pos120", "dist_open", "range_used", "sess_phase"],
}
FAMILY_OF = {f: fam for fam, fs in FAMILIES.items() for f in fs}
ALL = [f for fs in FAMILIES.values() for f in fs]
ORDERFLOW = {"delta24"}
DEFAULT_LC = ["rsi14", "wt", "cci20", "adx14", "rsi9"]      # the indicator's default five


@njit(cache=True)
def _mean_dev(x, n):
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        m = 0.0
        for j in range(i - n + 1, i + 1):
            m += x[j]
        m /= n
        d = 0.0
        for j in range(i - n + 1, i + 1):
            d += abs(x[j] - m)
        out[i] = d / n
    return out


@njit(cache=True)
def _since_extreme(x, n, want_max):
    """Bars since the highest (lowest) value in the last n+1 bars, 0 = this bar."""
    out = np.full(len(x), np.nan)
    for i in range(n, len(x)):
        best, k = x[i - n], i - n
        for j in range(i - n, i + 1):
            if (want_max and x[j] >= best) or ((not want_max) and x[j] <= best):
                best, k = x[j], j
        out[i] = i - k
    return out


def L(n, scale):
    return max(2, int(round(n * scale)))


def rma(x, n):
    return x.ewm(alpha=1.0 / n, adjust=False).mean()


def ema(x, n):
    return x.ewm(span=n, adjust=False).mean()


def minmax(x, n=NORM_LEN):
    lo, hi = x.rolling(n, min_periods=n // 2).min(), x.rolling(n, min_periods=n // 2).max()
    rng = hi - lo
    return ((x - lo) / rng.where(rng > 0)).fillna(0.5).where(x.notna())


def fixed(x, lo, hi):
    return ((x - lo) / (hi - lo)).clip(0, 1)


def atr(h, n):
    pc = h.close.shift()
    tr = pd.concat([h.high - h.low, (h.high - pc).abs(), (h.low - pc).abs()], axis=1).max(axis=1)
    return rma(tr, n)


def rsi(c, n):
    d = c.diff()
    up, dn = rma(d.clip(lower=0), n), rma((-d).clip(lower=0), n)
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def make_features(h, scale=1.0, cols=None):
    c, hi, lo, v = h.close, h.high, h.low, h.volume.astype(float)
    want = set(cols or ALL)
    a14 = atr(h, L(14, scale))
    out = {}

    def need(name):
        return name in want

    # ---- momentum ----
    if need("rsi14"):
        out["rsi14"] = fixed(rsi(c, L(14, scale)), 0, 100)
    if need("rsi9"):
        out["rsi9"] = fixed(rsi(c, L(9, scale)), 0, 100)
    if need("stoch14"):
        n = L(14, scale)
        ll, hh = lo.rolling(n).min(), hi.rolling(n).max()
        k = 100 * (c - ll) / (hh - ll).replace(0, np.nan)
        out["stoch14"] = fixed(k.rolling(3).mean(), 0, 100)
    if need("cci20"):
        n = L(20, scale)
        tp = (hi + lo + c) / 3
        md = pd.Series(_mean_dev(tp.to_numpy(float), n), index=tp.index)
        out["cci20"] = minmax((tp - tp.rolling(n).mean()) / (0.015 * md))
    if need("wt"):
        ap = (hi + lo + c) / 3
        esa = ema(ap, L(10, scale))
        d = ema((ap - esa).abs(), L(10, scale))
        out["wt"] = minmax(ema((ap - esa) / (0.015 * d), L(11, scale)))
    if need("roc10"):
        out["roc10"] = minmax(c.pct_change(L(10, scale)))
    if need("willr14"):
        n = L(14, scale)
        ll, hh = lo.rolling(n).min(), hi.rolling(n).max()
        out["willr14"] = fixed(-100 * (hh - c) / (hh - ll).replace(0, np.nan), -100, 0)
    if need("macd_hist"):
        m = ema(c, L(12, scale)) - ema(c, L(26, scale))
        out["macd_hist"] = minmax(m - ema(m, L(9, scale)))

    # ---- trend ----
    if need("adx14"):
        n = L(14, scale)
        upm, dnm = hi.diff(), -lo.diff()
        pdm = upm.where((upm > dnm) & (upm > 0), 0.0)
        ndm = dnm.where((dnm > upm) & (dnm > 0), 0.0)
        at = atr(h, n)
        pdi, ndi = 100 * rma(pdm, n) / at, 100 * rma(ndm, n) / at
        dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
        out["adx14"] = minmax(rma(dx, n))
    if need("ema50_slope"):
        e = ema(c, L(50, scale))
        out["ema50_slope"] = minmax((e - e.shift(5)) / a14)
    if need("dist_ema200"):
        out["dist_ema200"] = minmax((c - ema(c, L(200, scale))) / a14)
    if need("aroon25"):
        n = L(25, scale)
        since_hi = pd.Series(_since_extreme(hi.to_numpy(float), n, True), index=hi.index)
        since_lo = pd.Series(_since_extreme(lo.to_numpy(float), n, False), index=lo.index)
        out["aroon25"] = fixed(100 * (since_lo - since_hi) / n, -100, 100)
    if need("ema20_50"):
        out["ema20_50"] = minmax((ema(c, L(20, scale)) - ema(c, L(50, scale))) / a14)

    # ---- volatility ----
    if need("atr_pct"):
        out["atr_pct"] = minmax(a14 / c)
    if need("bbw20"):
        n = L(20, scale)
        out["bbw20"] = minmax(4 * c.rolling(n).std() / c.rolling(n).mean())
    if need("rv20"):
        out["rv20"] = minmax(np.log(c).diff().rolling(L(20, scale)).std())
    if need("range_ratio"):
        out["range_ratio"] = minmax((hi - lo) / a14)
    if need("atr_ratio"):
        out["atr_ratio"] = minmax(a14 / atr(h, L(100, scale)))

    # ---- volume ----
    if need("relvol_hod"):
        n = L(20, scale)
        tod = h.ts.dt.hour * 60 + h.ts.dt.minute          # same time of day, previous n sessions
        base = v.groupby(tod).transform(lambda s: s.shift().rolling(n, min_periods=5).mean())
        out["relvol_hod"] = minmax(v / base.replace(0, np.nan))
    if need("mfi14"):
        n = L(14, scale)
        tp = (hi + lo + c) / 3
        mf = tp * v
        pos = mf.where(tp > tp.shift(), 0.0).rolling(n).sum()
        neg = mf.where(tp < tp.shift(), 0.0).rolling(n).sum()
        out["mfi14"] = fixed(100 - 100 / (1 + pos / neg.replace(0, np.nan)), 0, 100)
    if need("cmf20"):
        n = L(20, scale)
        mfm = ((c - lo) - (hi - c)) / (hi - lo).replace(0, np.nan)
        out["cmf20"] = fixed((mfm.fillna(0) * v).rolling(n).sum() / v.rolling(n).sum(), -1, 1)
    if need("obv_slope"):
        n = L(10, scale)
        obv = (np.sign(c.diff()).fillna(0) * v).cumsum()
        out["obv_slope"] = fixed((obv - obv.shift(n)) / v.rolling(n).sum(), -1, 1)
    if need("delta24"):
        if "delta" in h:
            n = L(24, scale)
            out["delta24"] = minmax(h.delta.rolling(n).sum() / v.rolling(n).sum())
        else:
            out["delta24"] = pd.Series(np.nan, index=h.index)
    if need("vwap_dist"):
        tp = (hi + lo + c) / 3
        vw = (tp * v).groupby(h.sess).cumsum() / v.groupby(h.sess).cumsum()
        out["vwap_dist"] = minmax((c - vw) / a14)

    # ---- location ----
    if need("pos24"):
        n = L(24, scale)
        ll, hh = lo.rolling(n).min(), hi.rolling(n).max()
        out["pos24"] = ((c - ll) / (hh - ll).replace(0, np.nan)).clip(0, 1)
    if need("pos120"):
        n = L(120, scale)
        ll, hh = lo.rolling(n).min(), hi.rolling(n).max()
        out["pos120"] = ((c - ll) / (hh - ll).replace(0, np.nan)).clip(0, 1)
    if need("dist_open"):
        so = h.open.groupby(h.sess).transform("first")
        out["dist_open"] = minmax((c - so) / a14)
    if need("range_used"):
        n = L(20, scale)
        sh, sl = hi.groupby(h.sess).cummax(), lo.groupby(h.sess).cummin()
        day = h.groupby("sess").agg(hh=("high", "max"), ll=("low", "min"))
        adr = (day.hh - day.ll).shift().rolling(n, min_periods=5).mean()
        out["range_used"] = minmax((sh - sl) / h.sess.map(adr))
    if need("sess_phase"):
        start = h.sess - pd.Timedelta(hours=6)          # 18:00 the evening before, naive
        wall = h.ts.dt.tz_localize(None)
        out["sess_phase"] = ((wall - start).dt.total_seconds() / 3600 / 23).clip(0, 1)

    df = pd.DataFrame(out)
    return df[[x for x in (cols or ALL) if x in df]]
