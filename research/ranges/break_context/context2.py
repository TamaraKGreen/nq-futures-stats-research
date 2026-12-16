"""
Extra range-close context and the level set for ROOM TO RUN. Everything is known when the range closes.

Levels (frozen at the range close; a level is only used once it exists):
  prior day high / low / close, prior week high / low, prior month high / low
  session opens: 18:00, 00:00 (after midnight), RTH open (after the open), weekly open
  Asia / London / overnight high and low (once each session is over; not for the session itself)
  session VWAP (18:00) and RTH VWAP (after the open), each with +-1 / +-2 sd bands
  chart-timeframe EMA 20 / 50 (session ranges use the 1-hour chart), daily SMA 20 / 50 / 200 (prior closes)
  prior session value area (VAH / POC / VAL, 70% of volume)
"""
import numpy as np
import pandas as pd

LEVEL_GROUP = {
    "PDH": "prior day", "PDL": "prior day", "PDC": "prior day",
    "PWH": "prior week / month", "PWL": "prior week / month", "PMH": "prior week / month", "PML": "prior week / month",
    "open18": "opens", "open00": "opens", "openRTH": "opens", "openWk": "opens",
    "asiaH": "session high / low", "asiaL": "session high / low", "lonH": "session high / low",
    "lonL": "session high / low", "onH": "session high / low", "onL": "session high / low",
    "vwap": "VWAP / bands", "vwap+1": "VWAP / bands", "vwap-1": "VWAP / bands", "vwap+2": "VWAP / bands",
    "vwap-2": "VWAP / bands", "rvwap": "VWAP / bands", "rvwap+1": "VWAP / bands", "rvwap-1": "VWAP / bands",
    "rvwap+2": "VWAP / bands", "rvwap-2": "VWAP / bands",
    "ema20": "moving average", "ema50": "moving average", "sma20": "moving average", "sma50": "moving average",
    "sma200": "moving average", "VAH": "value area", "POC": "value area", "VAL": "value area",
}
LEVELS = list(LEVEL_GROUP)
KEY_LEVELS = ["PDH", "PDL", "PWH", "PWL", "PMH", "PML", "asiaH", "asiaL", "lonH", "lonL", "onH", "onL"]


def _cut(x, edges, labels):
    return pd.cut(x, edges, labels=labels, right=False).astype("string")


def _loc(c, hi, lo, names):
    """Close vs a high / low pair: above, upper half, lower half, below."""
    mid = (hi + lo) / 2
    out = np.select([c > hi, c >= mid, c >= lo, c < lo], names, "")
    out = pd.Series(out).replace("", pd.NA)
    out[np.isnan(hi) | np.isnan(lo)] = pd.NA
    return out.astype("string")


def value_areas(df, tick):
    """POC / VAH / VAL of every session (70% of volume), from 1-minute typical price x volume."""
    tp = ((df.high + df.low + df.close) / 3).to_numpy()
    v = df.volume.to_numpy().astype(float)
    so = df.sord.to_numpy()
    cut = np.flatnonzero(np.diff(so)) + 1
    starts = np.r_[0, cut]
    ends = np.r_[cut, len(so)]
    res = {}
    for a, b in zip(starts, ends):
        p, vv = tp[a:b], v[a:b]
        if vv.sum() <= 0 or b - a < 30:
            continue
        lo, hi = p.min(), p.max()
        step = max(tick, (hi - lo) / 40)
        k = ((p - lo) / step).astype(int)
        hist = np.bincount(k, weights=vv)
        poc = int(hist.argmax())
        i = j = poc
        tot, acc = hist.sum(), hist[poc]
        while acc < 0.7 * tot and (i > 0 or j < len(hist) - 1):
            up = hist[j + 1] if j < len(hist) - 1 else -1
            dn = hist[i - 1] if i > 0 else -1
            if up >= dn:
                j += 1; acc += up
            else:
                i -= 1; acc += dn
        res[so[a]] = (lo + (poc + .5) * step, lo + (j + 1) * step, lo + i * step)
    return res


def extra_context(w, df, sym, sess_list, tick, r0, vix_ts):
    """Returns (raw values, bucketed contexts, level matrix (n, L))."""
    n = len(w)
    c, hi, lo = w.close.to_numpy(), w.high.to_numpy(), w.low.to_numpy()
    width = np.maximum(hi - lo, tick)
    i1 = w.i1.to_numpy()
    we = w.we.to_numpy()
    tf = w.tf.astype(str).to_numpy()
    so = w.sord.to_numpy()
    edp = w.exp_day_pts.to_numpy()
    endclk = so * 1380 + we
    R = {}
    LV = {k: np.full(n, np.nan) for k in LEVELS}

    # ------------------------------------------------------------- bar-level cumulative series
    H, L, C, V = (df[k].to_numpy().astype(float) for k in ("high", "low", "close", "volume"))
    tp = (H + L + C) / 3
    g = df.sord
    sH = df.high.groupby(g).cummax().to_numpy()
    sL = df.low.groupby(g).cummin().to_numpy()

    def vw(mask):
        vv = np.where(mask, V, 0.0)
        cv = pd.Series(vv).groupby(g.to_numpy()).cumsum().to_numpy()
        cpv = pd.Series(vv * tp).groupby(g.to_numpy()).cumsum().to_numpy()
        cp2 = pd.Series(vv * tp * tp).groupby(g.to_numpy()).cumsum().to_numpy()
        with np.errstate(invalid="ignore", divide="ignore"):
            m = cpv / cv
            sd = np.sqrt(np.maximum(cp2 / cv - m * m, 0))
        m[cv <= 0] = np.nan
        return m, sd
    vwap, vsd = vw(np.ones(len(df), bool))
    rvw, rsd = vw(df.since.to_numpy() >= r0)
    sv, ssd = vwap[i1], vsd[i1]
    rv_known = we > r0
    rv, rsd_ = np.where(rv_known, rvw[i1], np.nan), np.where(rv_known, rsd[i1], np.nan)
    for nm, m, s_ in (("vwap", sv, ssd), ("rvwap", rv, rsd_)):
        LV[nm] = m
        for k in (1, 2):
            LV[f"{nm}+{k}"], LV[f"{nm}-{k}"] = m + k * s_, m - k * s_
    with np.errstate(invalid="ignore", divide="ignore"):
        R["vwap_z"] = np.where(ssd > 0, (c - sv) / ssd, np.nan)
        R["rvwap_z"] = np.where(rsd_ > 0, (c - rv) / rsd_, np.nan)

    # ------------------------------------------------------------- opens
    first = df.groupby("sord").open.first()
    o18 = first.reindex(so).to_numpy()
    sv_ = df.since.to_numpy()
    o00 = df[sv_ >= 360].groupby("sord").open.first().reindex(so).to_numpy()
    orth = df[sv_ >= r0].groupby("sord").open.first().reindex(so).to_numpy()
    sl = pd.Series(sess_list)
    iso = sl.dt.isocalendar()
    wkey = (iso.year.astype(int) * 100 + iso.week.astype(int)).to_numpy()
    wk_first = pd.Series(np.arange(len(sl))).groupby(wkey).transform("min").to_numpy()
    owk = first.reindex(wk_first[so]).to_numpy()
    LV["open18"], LV["openWk"] = o18, owk
    LV["open00"] = np.where(we > 360, o00, np.nan)
    LV["openRTH"] = np.where(we > r0, orth, np.nan)
    R["open18"], R["open00"], R["openRTH"], R["openWk"] = (c - o18), (c - LV["open00"]), (c - LV["openRTH"]), (c - owk)
    R["displace"] = (c - o18) / edp

    # ------------------------------------------------------------- prior day / week / month
    d = w[w.tf == "daily"].sort_values("sess").set_index("sord")
    dd = d[["open", "high", "low", "close"]]
    pd_ = dd.shift(1)
    LV["PDH"], LV["PDL"], LV["PDC"] = (pd_[k].reindex(so).to_numpy() for k in ("high", "low", "close"))
    R["pd_clv"] = ((pd_.close - pd_.low) / (pd_.high - pd_.low)).reindex(so).to_numpy()
    s_hi, s_lo = sH[i1], sL[i1]
    R["pdh_taken"] = s_hi >= LV["PDH"]
    R["pdl_taken"] = s_lo <= LV["PDL"]
    dsess = pd.Series(sess_list[d.index.to_numpy()], index=d.index)
    for code, key in (("W", dsess.dt.isocalendar().year.astype(int) * 100 + dsess.dt.isocalendar().week.astype(int)),
                      ("M", dsess.dt.year * 100 + dsess.dt.month)):
        gr = dd.groupby(key.to_numpy())
        agg = pd.DataFrame({"h": gr.high.max(), "l": gr.low.min()})
        prev = agg.shift(1)
        k_all = key.reindex(so).to_numpy()
        # sessions without a daily row (rare) inherit nothing
        LV[f"P{code}H"] = prev.h.reindex(k_all).to_numpy()
        LV[f"P{code}L"] = prev.l.reindex(k_all).to_numpy()
    # daily SMAs on prior closes
    dc = dd.close
    for k in (20, 50, 200):
        LV[f"sma{k}"] = dc.rolling(k, min_periods=k).mean().shift(1).reindex(so).to_numpy()
    sma50_10 = dc.rolling(50, min_periods=50).mean().shift(11).reindex(so).to_numpy()
    R["sma_above"] = sum((c > LV[f"sma{k}"]).astype(float) for k in (20, 50, 200))
    R["sma_above"][np.isnan(LV["sma200"])] = np.nan
    R["sma200"] = np.where(np.isnan(LV["sma200"]), np.nan, (c > LV["sma200"]).astype(float))
    R["sma20_dist"] = (c - LV["sma20"]) / edp
    R["sma50_slope"] = (LV["sma50"] - sma50_10) / edp

    # ------------------------------------------------------------- session highs / lows of the same day
    for t, key, end in (("asia", "asia", 480), ("london", "lon", 840), ("overnight", "on", None)):
        s = w[w.tf == t].set_index("sord")
        hh, ll = s.high.reindex(so).to_numpy(), s.low.reindex(so).to_numpy()
        known = (we >= (end if end is not None else r0)) & (tf != t) & (tf != "daily")
        LV[f"{key}H"], LV[f"{key}L"] = np.where(known, hh, np.nan), np.where(known, ll, np.nan)
    R["on_loc"] = _loc(c, LV["onH"], LV["onL"], ["above ONH", "upper half ON", "lower half ON", "below ONL"])
    R["asia_loc"] = _loc(c, LV["asiaH"], LV["asiaL"], ["above Asia H", "upper half Asia", "lower half Asia", "below Asia L"])
    R["lon_loc"] = _loc(c, LV["lonH"], LV["lonL"], ["above London H", "upper half London", "lower half London", "below London L"])
    R["pw_loc"] = _loc(c, LV["PWH"], LV["PWL"], ["above PWH", "upper half PW", "lower half PW", "below PWL"])
    R["pm_loc"] = _loc(c, LV["PMH"], LV["PML"], ["above PMH", "upper half PM", "lower half PM", "below PML"])

    # ------------------------------------------------------------- position within the day so far
    with np.errstate(invalid="ignore", divide="ignore"):
        R["day_pos"] = np.where(s_hi > s_lo, (c - s_lo) / (s_hi - s_lo), np.nan)
    at_h, at_l = hi >= s_hi - tick / 2, lo <= s_lo + tick / 2
    day_ext = np.select([at_h & at_l, at_h, at_l], ["made day high and low", "made day high", "made day low"], "inside day range")
    R["day_ext"] = np.where(tf == "daily", None, day_ext)

    # ------------------------------------------------------------- prior value area
    va = value_areas(df, tick)
    poc = np.array([va.get(s - 1, (np.nan,) * 3)[0] for s in so])
    vah = np.array([va.get(s - 1, (np.nan,) * 3)[1] for s in so])
    val = np.array([va.get(s - 1, (np.nan,) * 3)[2] for s in so])
    LV["POC"], LV["VAH"], LV["VAL"] = poc, vah, val
    va_loc = np.select([c > vah, c >= poc, c >= val, c < val], ["above VAH", "VA upper half", "VA lower half", "below VAL"], "")
    R["va_loc"] = pd.Series(va_loc).replace("", pd.NA).where(~np.isnan(poc), pd.NA)

    # ------------------------------------------------------------- chart-timeframe EMAs, ATR, structure
    w2 = w[["tf", "sess", "slot", "close", "high", "low"]].assign(width=width, endclk=endclk, idx=np.arange(n))
    w2 = w2.sort_values(["tf", "sess", "slot"])
    gt = w2.groupby("tf", sort=False)
    w2["ema20"] = gt.close.transform(lambda s: s.ewm(span=20, adjust=False, min_periods=20).mean())
    w2["ema50"] = gt.close.transform(lambda s: s.ewm(span=50, adjust=False, min_periods=50).mean())
    w2["ema20_5"] = gt.ema20.shift(5)
    w2["atr"] = gt.width.transform(lambda s: s.rolling(14, min_periods=14).mean())
    w2["close10"] = gt.close.shift(10)
    w2["ph"], w2["pl"], w2["pw"] = gt.high.shift(1), gt.low.shift(1), gt.width.shift(1)
    w2["min3"] = gt.width.transform(lambda s: s.rolling(4, min_periods=4).min())
    w2["min7"] = gt.width.transform(lambda s: s.rolling(7, min_periods=7).min())
    w2["narrow3"] = (w2.width < w2.pw) & (gt.width.shift(1) < gt.width.shift(2)) & (gt.width.shift(2) < gt.width.shift(3))
    w2 = w2.sort_values("idx")
    ema20, ema50, ema20_5, atr = (w2[k].to_numpy().copy() for k in ("ema20", "ema50", "ema20_5", "atr"))
    # session ranges use the latest 1-hour bar that ended at or before the range end
    sess_m = np.isin(tf, ["asia", "london", "overnight", "rth", "ib"])
    h1 = w2[w2.tf == "1h"].sort_values("endclk")
    q = pd.DataFrame({"endclk": endclk[sess_m], "idx": np.flatnonzero(sess_m)}).sort_values("endclk")
    mm = pd.merge_asof(q, h1[["endclk", "ema20", "ema50", "ema20_5", "atr"]], on="endclk", direction="backward")
    for k, arr in (("ema20", ema20), ("ema50", ema50), ("ema20_5", ema20_5), ("atr", atr)):
        arr[mm.idx.to_numpy()] = mm[k].to_numpy()
    LV["ema20"], LV["ema50"] = ema20, ema50
    R["ema_pos"] = np.select([(c > ema20) & (c > ema50), (c < ema20) & (c < ema50)], ["above both", "below both"], "between")
    R["ema_pos"] = np.where(np.isnan(ema50), None, R["ema_pos"])
    R["ema20_dist"] = (c - ema20) / atr
    R["ema20_slope"] = (ema20 - ema20_5) / atr
    own_atr = w2.atr.to_numpy()   # the range's own series (for trend)
    R["trend10"] = (c - w2.close10.to_numpy()) / own_atr
    ph, pl = w2.ph.to_numpy(), w2.pl.to_numpy()
    R["inside"] = np.select([(hi <= ph) & (lo >= pl), (hi > ph) & (lo < pl), (hi > ph), (lo < pl)],
                            ["inside", "outside", "higher", "lower"], "")
    R["inside"] = np.where(np.isnan(ph), None, R["inside"])
    nr7 = width <= w2.min7.to_numpy()
    nr4 = width <= w2.min3.to_numpy()
    R["compress"] = np.select([nr7, nr4, w2.narrow3.to_numpy()], ["NR7", "NR4", "3 narrowing"], "none")

    # ------------------------------------------------------------- volume
    cv = np.r_[0, np.cumsum(V)]
    rvol = cv[i1 + 1] - cv[w.i0.to_numpy()]
    vs = pd.Series(rvol)
    key = w.tf.astype(str) + "|" + w.slot.astype(str)
    order = np.lexsort((w.sess.to_numpy(), key.to_numpy()))
    vs_sorted = vs.iloc[order]
    tm = vs_sorted.groupby(key.iloc[order].to_numpy()).transform(lambda s: s.shift(1).rolling(20, min_periods=20).median())
    R["vol_rel"] = (vs / tm.sort_index()).to_numpy()
    R["range_vol"] = rvol

    # ------------------------------------------------------------- VIX term structure
    R["vix_ts"] = vix_ts

    # ------------------------------------------------------------- level matrix for room to run
    M = np.column_stack([LV[k] for k in LEVELS])
    return pd.DataFrame(R, index=w.index), M


def bucket_extra(R, w):
    b = pd.DataFrame(index=R.index)
    zl = ["<-2sd", "-2 to -1sd", "-1 to 0sd", "0 to +1sd", "+1 to +2sd", ">+2sd"]
    ze = [-np.inf, -2, -1, 0, 1, 2, np.inf]
    b["vwap_z"] = _cut(R.vwap_z, ze, zl)
    b["rvwap_z"] = _cut(R.rvwap_z, ze, zl)
    ab = lambda x: pd.Series(np.where(np.isnan(x), None, np.where(x > 0, "above", "below")), index=R.index).astype("string")  # noqa: E731
    b["open18"], b["open00"], b["openRTH"], b["openWk"] = ab(R.open18), ab(R.open00), ab(R.openRTH), ab(R.openWk)
    b["displace"] = _cut(R.displace, [-np.inf, -1, -.5, -.15, .15, .5, 1, np.inf],
                         ["< -1 ATR", "-1 to -0.5", "-0.5 to -0.15", "near open", "+0.15 to +0.5", "+0.5 to +1", "> +1 ATR"])
    b["pd_clv"] = _cut(R.pd_clv, [-.01, 1 / 3, 2 / 3, 1.01], ["closed low third", "closed mid third", "closed high third"])
    t = np.select([R.pdh_taken & R.pdl_taken, R.pdh_taken, R.pdl_taken], ["both taken", "PDH taken", "PDL taken"], "neither taken")
    b["pd_taken"] = pd.Series(t, index=R.index).astype("string")
    b["sma_above"] = R.sma_above.map({0.0: "below all 3", 1.0: "above 1 of 3", 2.0: "above 2 of 3", 3.0: "above all 3"}).astype("string")
    b["sma200"] = R.sma200.map({0.0: "below 200", 1.0: "above 200"}).astype("string")
    b["sma20_dist"] = _cut(R.sma20_dist, [-np.inf, -2, -1, -.25, .25, 1, 2, np.inf],
                           ["< -2 ATR", "-2 to -1", "-1 to -0.25", "near", "+0.25 to +1", "+1 to +2", "> +2 ATR"])
    b["sma50_slope"] = _cut(R.sma50_slope, [-np.inf, -.5, .5, np.inf], ["falling", "flat", "rising"])
    for k in ("on_loc", "asia_loc", "lon_loc", "pw_loc", "pm_loc", "va_loc", "day_ext", "ema_pos", "inside", "compress"):
        b[k] = pd.Series(R[k], index=R.index).astype("string")
    b["day_pos"] = _cut(R.day_pos, [-.01, 1 / 3, 2 / 3, 1.01], ["low third of day", "middle third", "top third of day"])
    b["ema20_dist"] = _cut(R.ema20_dist, [-np.inf, -2, -1, -.25, .25, 1, 2, np.inf],
                           ["< -2 ATR", "-2 to -1", "-1 to -0.25", "near", "+0.25 to +1", "+1 to +2", "> +2 ATR"])
    b["ema20_slope"] = _cut(R.ema20_slope, [-np.inf, -.25, .25, np.inf], ["falling", "flat", "rising"])
    b["trend10"] = _cut(R.trend10, [-np.inf, -3, -1, 1, 3, np.inf], ["down > 3 ATR", "down 1-3", "flat", "up 1-3", "up > 3 ATR"])
    b["vol_rel"] = _cut(R.vol_rel, [0, .6, .8, 1.0, 1.25, 1.6, np.inf], ["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"])
    b["vix_ts"] = _cut(R.vix_ts, [0, .85, .92, 1.0, np.inf], ["< 0.85 (steep contango)", "0.85-0.92", "0.92-1.00", ">= 1.00 (inverted)"])
    return b.add_prefix("ctx_")


def room(M, hi, lo, width, tick, names=LEVELS):
    """Nearest level beyond each edge: distance in widths and its group (NaN / None if none)."""
    with np.errstate(invalid="ignore"):
        up = np.where(M > hi[:, None] + tick / 2, (M - hi[:, None]) / width[:, None], np.inf)
        dn = np.where(M < lo[:, None] - tick / 2, (lo[:, None] - M) / width[:, None], np.inf)
    iu, idn = up.argmin(1), dn.argmin(1)
    ru, rd = up[np.arange(len(hi)), iu], dn[np.arange(len(hi)), idn]
    names = np.array(names)
    tu = np.where(np.isfinite(ru), names[iu], None)
    td = np.where(np.isfinite(rd), names[idn], None)
    return np.where(np.isfinite(ru), ru, np.nan), np.where(np.isfinite(rd), rd, np.nan), tu, td
