"""
Descriptive statistics of RANGE SIZE (high - low) for NQ, ES and GC on the 15-year 1-minute data.

Timeframes
  daily    CME session 18:00 -> 16:59 ET (17:00-17:59 prints dropped for every year)
  asia     18:00 -> 01:59 ET
  london   02:00 -> 07:59 ET
  rth      NQ / ES 09:30 -> 15:59 ET, GC (COMEX pit hours) 08:20 -> 13:29 ET
  overnight 18:00 -> the RTH open
  4h       clock blocks from 18:00: 18, 22, 02, 06, 10, 14 (the 14:00 block is 3 hours: 14:00-16:59)
  1h, 30m, 15m clock-aligned bars, anchored on 18:00

Units
  pct      range / open * 100 (comparable across 15 years and symbols)
  pts      range in points (shown for the latest 12 months only, where it is directly usable)
  rel      range / median of the previous 20 ranges of the SAME slot (same clock window; prior values only).
           This removes both the time-of-day pattern and the slow volatility regime, leaving the "surprise".

Sessions kept: Monday-Friday trading dates with >= 85% of that symbol-year's median bar count (drops holidays,
early closes, outages, the partial first week of each file). Rolls happen at the session boundary, so within-bar
ranges are unaffected by the unadjusted continuous series.

Outputs: research/output/range_descriptive/*.csv  (run from the repo root, ~2 min)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd
from scipy import stats

from research.scripts.build_15y import load_15y

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research" / "output" / "range_descriptive"
OUT.mkdir(parents=True, exist_ok=True)
VOL = ROOT / "Vix and Volatility study" / "data" / "vol_indexes"
TICK = {"nq": 0.25, "es": 0.25, "gc": 0.1}
RTH = {"nq": (570, 960), "es": (570, 960), "gc": (500, 810)}        # minutes of day, [start, end)
INTRADAY = {"4h": 240, "1h": 60, "30m": 30, "15m": 15}
SESSIONS = ("daily", "asia", "london", "overnight", "rth")
TF_ORDER = ["daily", "asia", "london", "overnight", "rth", "4h", "1h", "30m", "15m"]
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]


# --------------------------------------------------------------------------------------------- build
def load_bars():
    df = load_15y()
    df["symbol"] = df.symbol.astype(str)
    wall = df.ts.dt.tz_localize(None)
    df["mod"] = (wall.dt.hour * 60 + wall.dt.minute).astype(np.int16)
    df = df[(df["mod"] < 1020) | (df["mod"] >= 1080)].copy()             # drop 17:00-17:59
    df["since"] = ((df["mod"] - 1080) % 1440).astype(np.int16)           # minutes since 18:00
    # valid sessions
    cnt = df.groupby(["symbol", "sess"]).size().rename("nbars").reset_index()
    cnt["year"] = cnt.sess.dt.year
    cnt["med"] = cnt.groupby(["symbol", "year"]).nbars.transform("median")
    first = cnt.groupby("symbol").sess.transform("min")
    cnt["ok"] = (cnt.nbars >= 0.85 * cnt.med) & (cnt.sess.dt.dayofweek < 5) & (cnt.sess > first + pd.Timedelta(days=7))
    df = df.merge(cnt.loc[cnt.ok, ["symbol", "sess"]], on=["symbol", "sess"])
    print(f"bars kept {len(df):,}; sessions kept", cnt[cnt.ok].groupby("symbol").size().to_dict(), flush=True)
    return df


def agg(d, keys, tf, cov_min=None):
    g = d.groupby(keys, sort=True)
    r = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
              n=("close", "size"), t_hi=("ts", "first"), start=("since", "min")).reset_index()
    # time of the high / low (first occurrence) for the share-of-daily-range work
    r["hi_since"] = d.loc[g["high"].idxmax().to_numpy(), "since"].to_numpy()
    r["lo_since"] = d.loc[g["low"].idxmin().to_numpy(), "since"].to_numpy()
    r = r.drop(columns="t_hi")
    r["tf"] = tf
    return r


def build_ranges(df):
    parts = []
    parts.append(agg(df, ["symbol", "sess"], "daily").assign(slot=0))
    parts.append(agg(df[df.since < 480], ["symbol", "sess"], "asia").assign(slot=0))
    parts.append(agg(df[(df.since >= 480) & (df.since < 840)], ["symbol", "sess"], "london").assign(slot=0))
    for sym, (a, b) in RTH.items():
        d = df[df.symbol == sym]
        rth = d[(d["mod"] >= a) & (d["mod"] < b)]
        on = d[d.since < (a - 1080) % 1440]
        parts.append(agg(rth, ["symbol", "sess"], "rth").assign(slot=0))
        parts.append(agg(on, ["symbol", "sess"], "overnight").assign(slot=0))
    for tf, dur in INTRADAY.items():
        d = df.assign(slot=(df.since // dur).astype(np.int16))
        parts.append(agg(d, ["symbol", "sess", "slot"], tf))
    r = pd.concat(parts, ignore_index=True)
    # partial session windows (e.g. RTH on a 13:15 early close) - require 85% of that year's usual bar count
    r["nmed"] = r.groupby(["symbol", "tf", "slot", r.sess.dt.year]).n.transform("median")
    r = r[(r.n >= 0.85 * r.nmed) | r.tf.isin(list(INTRADAY))].copy()   # intraday: thin bars are real, keep them
    tick = r.symbol.map(TICK)
    r["pts"] = np.maximum(r.high - r.low, tick)
    r["pct"] = r.pts / r.open * 100
    r["lpct"] = np.log(r.pct)
    r = r.sort_values(["symbol", "tf", "slot", "sess"]).reset_index(drop=True)
    g = r.groupby(["symbol", "tf", "slot"]).pct
    r["trail_med"] = g.transform(lambda s: s.shift(1).rolling(20, min_periods=20).median())
    r["rel"] = r.pct / r.trail_med
    r["label"] = slot_label(r)
    r["year"] = r.sess.dt.year
    r["wd"] = r.sess.dt.dayofweek
    return r


def slot_label(r):
    lab = pd.Series("", index=r.index)
    for tf, dur in INTRADAY.items():
        m = r.tf == tf
        mins = (1080 + r.loc[m, "slot"].astype(int) * dur) % 1440
        lab[m] = (mins // 60).astype(str).str.zfill(2) + ":" + (mins % 60).astype(str).str.zfill(2)
    return lab


# --------------------------------------------------------------------------------------------- stats
def describe(x):
    x = x.dropna().to_numpy()
    q = np.percentile(x, [1, 5, 10, 25, 50, 75, 90, 95, 99])
    lx = np.log(x)
    return pd.Series({
        "n": len(x), "mean": x.mean(), "sd": x.std(ddof=1), "cv": x.std(ddof=1) / x.mean(),
        **{f"p{p}": v for p, v in zip([1, 5, 10, 25, 50, 75, 90, 95, 99], q)},
        "mean_over_median": x.mean() / q[4], "p90/p10": q[6] / q[2], "p95/p50": q[7] / q[4], "p99/p50": q[8] / q[4],
        "skew": stats.skew(x), "exkurt": stats.kurtosis(x),
        "log_skew": stats.skew(lx), "log_exkurt": stats.kurtosis(lx),
    })


def distribution(r):
    rows = []
    for (sym, tf), d in r.groupby(["symbol", "tf"]):
        a = describe(d.pct).add_prefix("pct_")
        b = describe(d.rel).add_prefix("rel_")[["rel_n", "rel_p5", "rel_p10", "rel_p25", "rel_p50", "rel_p75",
                                                 "rel_p90", "rel_p95", "rel_p99", "rel_skew", "rel_exkurt",
                                                 "rel_log_skew", "rel_log_exkurt"]]
        # how often a range is >= 2x / 3x its recent normal, and <= 0.5x
        e = pd.Series({"rel_ge2x%": 100 * (d.rel >= 2).mean(), "rel_ge3x%": 100 * (d.rel >= 3).mean(),
                       "rel_le0.5x%": 100 * (d.rel <= 0.5).mean()})
        last = d[d.sess > d.sess.max() - pd.Timedelta(days=365)].pts
        c = pd.Series({"last12m_n": len(last), **{f"last12m_pts_p{p}": np.percentile(last, p)
                                                   for p in (10, 25, 50, 75, 90, 95)}})
        rows.append(pd.concat([pd.Series({"symbol": sym, "tf": tf}), a, b, e, c]))
    out = pd.DataFrame(rows)
    out["tf"] = pd.Categorical(out.tf, TF_ORDER, ordered=True)
    return out.sort_values(["symbol", "tf"])


def tod_profile(r):
    """Median range per clock slot, its share of the day's range, and points over the last 12 months."""
    daily = r[r.tf == "daily"].set_index(["symbol", "sess"]).pts
    rows = []
    for tf in INTRADAY:
        d = r[r.tf == tf].copy()
        d["share"] = d.pts / daily.reindex(pd.MultiIndex.from_arrays([d.symbol, d.sess])).to_numpy()
        recent = d.sess > d.groupby("symbol").sess.transform("max") - pd.Timedelta(days=365)
        g = d.groupby(["symbol", "slot", "label"])
        t = g.agg(n=("pct", "size"), med_pct=("pct", "median"), p25_pct=("pct", lambda s: s.quantile(.25)),
                  p75_pct=("pct", lambda s: s.quantile(.75)), p90_pct=("pct", lambda s: s.quantile(.9)),
                  med_share_of_day=("share", "median"))
        t["med_pts_12m"] = d[recent].groupby(["symbol", "slot", "label"]).pts.median()
        t["p90_pts_12m"] = d[recent].groupby(["symbol", "slot", "label"]).pts.quantile(.9)
        t = t.reset_index()
        t["rank_in_day"] = t.groupby("symbol").med_pct.rank(ascending=False).astype(int)
        t.insert(1, "tf", tf)
        rows.append(t)
    return pd.concat(rows, ignore_index=True)


def weekday(r):
    d = r[r.tf.isin(SESSIONS)]
    t = d.groupby(["symbol", "tf", "wd"]).agg(n=("pct", "size"), med_pct=("pct", "median"),
                                               med_rel=("rel", "median"), mean_rel=("rel", "mean"),
                                               p_rel_gt1=("rel", lambda s: 100 * (s > 1).mean())).reset_index()
    t["weekday"] = t.wd.map(dict(enumerate(WD)))
    # month of year for daily
    m = r[r.tf == "daily"].assign(month=lambda x: x.sess.dt.month)
    mt = m.groupby(["symbol", "month"]).agg(n=("pct", "size"), med_pct=("pct", "median"),
                                            med_rel=("rel", "median")).reset_index()
    return t.drop(columns="wd"), mt


def yearly(r):
    d = r[r.tf.isin(["daily", "rth", "asia", "london", "1h", "15m"])]
    t = d.groupby(["symbol", "tf", "year"]).agg(n=("pct", "size"), med_pts=("pts", "median"),
                                                 med_pct=("pct", "median"),
                                                 p90_pct=("pct", lambda s: s.quantile(.9)),
                                                 med_price=("open", "median")).reset_index()
    return t


def regime(r):
    """Range by the PRIOR day's VIX / VXN close and by the prior 20-day realised range."""
    vix = pd.read_csv(VOL / "VIX.csv", parse_dates=["date"]).set_index("date").close
    vxn = pd.read_csv(VOL / "VXN.csv", parse_dates=["date"]).set_index("date").close
    d = r[r.tf.isin(SESSIONS)].copy()
    # the session dated D starts 18:00 on D-1, so the "prior day" index close is the last close strictly before D
    def prior(series, dates):
        s = series.sort_index()
        idx = s.index.searchsorted(dates.to_numpy(), side="left") - 1
        v = s.to_numpy()[np.clip(idx, 0, None)]
        return np.where(idx >= 0, v, np.nan)
    d["vix"] = prior(vix, d.sess)
    d["vxn"] = prior(vxn, d.sess)
    bins = [0, 13, 16, 20, 25, 30, 200]
    labels = ["<13", "13-16", "16-20", "20-25", "25-30", "30+"]
    d["vix_bin"] = pd.cut(d.vix, bins, labels=labels, right=False)
    # implied 1-day move from VIX (VXN for NQ): sigma_daily = index / sqrt(252), in %
    d["imp"] = np.where(d.symbol == "nq", d.vxn, d.vix) / np.sqrt(252)
    d["range_over_implied"] = d.pct / d.imp
    t1 = d.groupby(["symbol", "tf", "vix_bin"], observed=True).agg(
        n=("pct", "size"), med_pct=("pct", "median"), p90_pct=("pct", lambda s: s.quantile(.9)),
        med_range_over_implied=("range_over_implied", "median")).reset_index()
    # own realised regime: quintile of the trailing 20-day median DAILY range (prior days only), per symbol
    dl = r[r.tf == "daily"][["symbol", "sess", "trail_med"]].rename(columns={"trail_med": "rv20"})
    d = d.merge(dl, on=["symbol", "sess"], how="left")
    d["rv_q"] = d.groupby("symbol").rv20.transform(lambda s: pd.qcut(s, 5, labels=[1, 2, 3, 4, 5]))
    t2 = d.groupby(["symbol", "tf", "rv_q"], observed=True).agg(
        n=("pct", "size"), rv20_med=("rv20", "median"), med_pct=("pct", "median"),
        med_pct_over_rv20=("pct", "median")).reset_index()
    t2["med_pct_over_rv20"] = t2.med_pct / t2.rv20_med
    # how well does the implied move predict the range: correlation of logs
    t3 = d.dropna(subset=["imp", "rv20"]).groupby(["symbol", "tf"]).apply(lambda x: pd.Series({
        "n": len(x), "corr_log_range_vs_log_implied": np.corrcoef(np.log(x.pct), np.log(x.imp))[0, 1],
        "corr_log_range_vs_log_rv20": np.corrcoef(np.log(x.pct), np.log(x.rv20))[0, 1],
        "med_range_over_implied": x.range_over_implied.median(),
        "pct_days_range_gt_implied": 100 * (x.range_over_implied > 1).mean()}), include_groups=False).reset_index()
    return t1, t2, t3


def acf(x, lags):
    x = x - np.nanmean(x)
    v = np.nanmean(x * x)
    return [np.nanmean(x[k:] * x[:-k]) / v for k in lags]


def persistence(r):
    rows, trans = [], []
    lags = [1, 2, 3, 5, 10, 20, 60, 120, 250]
    for (sym, tf), d in r[r.tf.isin(SESSIONS)].groupby(["symbol", "tf"]):
        d = d.set_index("sess").sort_index()
        # reindex onto every kept trading date so lags are in sessions (missing dates stay NaN)
        lx, lr = d.lpct.to_numpy(), np.log(d.rel).to_numpy()
        rows.append({"symbol": sym, "tf": tf, "series": "log range", **{f"lag{k}": v for k, v in zip(lags, acf(lx, lags))}})
        rows.append({"symbol": sym, "tf": tf, "series": "log rel range", **{f"lag{k}": v for k, v in zip(lags, acf(lr, lags))}})
    # intraday: adjacent bar (same session) and same slot next day, on the deseasonalised log range
    for tf in INTRADAY:
        for sym, d in r[r.tf == tf].groupby("symbol"):
            d = d.copy()
            d["z"] = d.lpct - d.groupby(["slot", "year"]).lpct.transform("mean")   # remove time of day and year level
            d = d.sort_values(["sess", "slot"])
            same = d.sess.eq(d.sess.shift(1)) & d.slot.eq(d.slot.shift(1) + 1)
            c_adj = np.corrcoef(d.z[same], d.z.shift(1)[same])[0, 1]
            p = d.pivot(index="sess", columns="slot", values="z")
            c_day = np.nanmean([p[c].corr(p[c].shift(1)) for c in p.columns])
            c_5 = np.nanmean([p[c].corr(p[c].shift(5)) for c in p.columns])
            rows.append({"symbol": sym, "tf": tf, "series": "deseasonalised log range",
                         "next_bar": c_adj, "same_slot_next_day": c_day, "same_slot_5_days": c_5})
    # transition matrix of daily rel-range quintiles (today -> tomorrow)
    for sym, d in r[r.tf == "daily"].dropna(subset=["rel"]).groupby("symbol"):
        d = d.sort_values("sess")
        q = pd.qcut(d.rel, 5, labels=[1, 2, 3, 4, 5]).astype(int)
        m = pd.crosstab(q.iloc[:-1].to_numpy(), q.iloc[1:].to_numpy(), normalize="index") * 100
        m.index.name, m.columns.name = "today_q", "tomorrow_q"
        trans.append(m.reset_index().assign(symbol=sym))
        # and after a >= 2x day: next-day rel distribution
    big = []
    for sym, d in r[r.tf == "daily"].dropna(subset=["rel"]).groupby("symbol"):
        d = d.sort_values("sess")
        nxt = d.pct.shift(-1) / d.trail_med       # tomorrow vs the SAME baseline as today
        for lo, hi, name in [(0, .6, "<0.6x"), (.6, .9, "0.6-0.9x"), (.9, 1.2, "0.9-1.2x"), (1.2, 1.6, "1.2-1.6x"),
                             (1.6, 2.2, "1.6-2.2x"), (2.2, 99, ">=2.2x")]:
            m = (d.rel >= lo) & (d.rel < hi)
            big.append({"symbol": sym, "today_rel": name, "n": int(m.sum()),
                        "tomorrow_med_vs_same_baseline": nxt[m].median(),
                        "tomorrow_p_gt_1x%": 100 * (nxt[m] > 1).mean(),
                        "tomorrow_p_gt_1.5x%": 100 * (nxt[m] > 1.5).mean()})
    return pd.DataFrame(rows), pd.concat(trans, ignore_index=True), pd.DataFrame(big)


def session_links(r):
    s = r[r.tf.isin(["daily", "asia", "london", "overnight", "rth"])]
    w = s.pivot_table(index=["symbol", "sess"], columns="tf", values=["pct", "rel", "pts", "hi_since", "lo_since"])
    out_corr, out_cond, out_share = [], [], []
    for sym in ("nq", "es", "gc"):
        d = w.loc[sym]
        for kind in ("pct", "rel"):
            c = np.log(d[kind][["asia", "london", "overnight", "rth"]]).corr()
            c.index.name = "tf"
            out_corr.append(c.reset_index().assign(symbol=sym, series=f"log {kind}"))
        # RTH (rel) by quintile of the overnight / asia / london rel range - known before the RTH open
        for pre in ("asia", "london", "overnight"):
            x = d["rel"][[pre, "rth"]].dropna()
            q = pd.qcut(x[pre], 5, labels=[1, 2, 3, 4, 5])
            t = x.groupby(q, observed=True).rth.agg(n="size", rth_med_rel="median",
                                                     rth_p_gt_1x=lambda v: 100 * (v > 1).mean(),
                                                     rth_p_gt_1_5x=lambda v: 100 * (v > 1.5).mean())
            t[f"pre_rel_med"] = x.groupby(q, observed=True)[pre].median()
            out_cond.append(t.reset_index(names="pre_q").assign(symbol=sym, pre=pre))
        # share of the daily range, and which session prints the daily high / low
        p = d["pts"]
        hs, ls = d["hi_since"]["daily"], d["lo_since"]["daily"]
        a, b = RTH[sym]
        rth0, rth1 = (a - 1080) % 1440, (b - 1080) % 1440

        def where(t):
            return np.select([t < 480, t < 840, t < rth0, t < rth1], ["asia", "london", "pre-rth", "rth"], "post-rth")
        hw, lw = pd.Series(where(hs), index=d.index), pd.Series(where(ls), index=d.index)
        both = pd.Series(np.where(hw == lw, hw, "split"), index=d.index)
        out_share.append(pd.DataFrame({
            "symbol": sym, "session": ["asia", "london", "pre-rth", "rth", "post-rth"],
            "med_share_of_daily_range": [(p["asia"] / p["daily"]).median(), (p["london"] / p["daily"]).median(),
                                         np.nan, (p["rth"] / p["daily"]).median(), np.nan],
            "daily_high_set_here%": [100 * (hw == k).mean() for k in ["asia", "london", "pre-rth", "rth", "post-rth"]],
            "daily_low_set_here%": [100 * (lw == k).mean() for k in ["asia", "london", "pre-rth", "rth", "post-rth"]],
            "both_extremes_here%": [100 * (both == k).mean() for k in ["asia", "london", "pre-rth", "rth", "post-rth"]],
        }))
        # ratios
    ratios = []
    for sym in ("nq", "es", "gc"):
        d = w.loc[sym]["pts"].dropna()
        ratios.append({"symbol": sym, "london/asia_med": (d.london / d.asia).median(),
                       "rth/overnight_med": (d.rth / d.overnight).median(),
                       "rth/daily_med": (d.rth / d.daily).median(),
                       "overnight/daily_med": (d.overnight / d.daily).median(),
                       "rth_gt_overnight%": 100 * (d.rth > d.overnight).mean()})
    return (pd.concat(out_corr, ignore_index=True), pd.concat(out_cond, ignore_index=True),
            pd.concat(out_share, ignore_index=True), pd.DataFrame(ratios))


# --------------------------------------------------------------------------------------------- main
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 500)
    df = load_bars()
    r = build_ranges(df)
    del df
    r.drop(columns=["hi_since", "lo_since"]).to_parquet(OUT / "ranges.parquet", index=False)
    print("ranges", r.groupby(["symbol", "tf"]).size().unstack(0), flush=True)

    def save(t, name):
        t.round(4).to_csv(OUT / f"{name}.csv", index=False)
        print(f"\n===== {name}\n", t.round(3).to_string(index=False)[:6000], flush=True)

    save(distribution(r), "distribution")
    save(tod_profile(r), "time_of_day")
    wd, mo = weekday(r); save(wd, "weekday"); save(mo, "month")
    save(yearly(r), "yearly")
    t1, t2, t3 = regime(r); save(t1, "regime_vix"); save(t2, "regime_realised"); save(t3, "regime_fit")
    a, b, c = persistence(r); save(a, "persistence_acf"); save(b, "persistence_transitions"); save(c, "persistence_after_big_day")
    a, b, c, d = session_links(r)
    save(a, "sessions_corr"); save(b, "sessions_rth_given_overnight"); save(c, "sessions_share_and_extremes"); save(d, "sessions_ratios")
