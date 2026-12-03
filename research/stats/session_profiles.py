"""
Session profile study (plan: research/stats/session_profiles_PLAN.md).

    python3 research/stats/session_profiles.py            # phase 1: session table, profiles, frequencies, checks
    python3 research/stats/session_profiles.py --symbol es

Sessions (New York): Open 18:00-20:00 | Asia 20:00-02:00 | London 02:00-08:00 | NY AM 08:00-12:00 | NY PM 12:00-17:00
Chained in time: ... NY PM -> Open -> Asia -> London -> NY AM -> NY PM -> Open ...
Periods: dev to 2022-12-31 | holdout 2023-01-01 -> 2025-07-09 | OOT 2025-07-10 on (not looked at in phase 1).

Shapes, first matching rule wins:
  1 trend up / down   er >= 0.60                       (er = |close - open| / range)
  2 inside            high <= prev session high and low >= prev session low
  3 expansion         took both the prev session's high and low (outside session)
  4 rejection up/down clv >= 0.75 and olv >= 0.50  /  clv <= 0.25 and olv <= 0.50  (clv/olv: close/open location 0-1)
  5 rotation          everything else
Size: small / normal / big = bottom / middle / top third of the same session's last 250 range-in-ATR values.
ATR = 14-day mean true range of the futures day (18:00-17:00), days finished before the session starts.
"""
import argparse
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.scripts.build_15y import load_15y

OUT = ROOT / "research" / "output"
CACHE = OUT / "session_profiles_{sym}.parquet"          # not committed (research/output/*.parquet is ignored)
VOL = ROOT / "Vix and Volatility study" / "data" / "vol_indexes"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 60)

SESSIONS = [("Open", 1080, 1200), ("Asia", 1200, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020)]
NAMES = [s[0] for s in SESSIONS]
DEV_END, HOLD_END = pd.Timestamp("2022-12-31"), pd.Timestamp("2025-07-09")
SHAPES = ["trend up", "trend down", "inside", "expansion", "rejection up", "rejection down", "rotation"]
TREND_ER, WICK = 0.60, 0.75


def period(d):
    return np.where(d <= DEV_END, "dev", np.where(d <= HOLD_END, "holdout", "oot"))


# ---------------------------------------------------------------------------------------------- session table
def atr14(df):
    d = df.groupby("sess").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d.index = pd.to_datetime(d.index)
    pc = d.c.shift(1)
    tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(14, min_periods=14).mean().shift(1)


def build(sym="nq"):
    df = load_15y(sym)
    naive = df.ts.dt.tz_localize(None)
    mod = (naive.dt.hour * 60 + naive.dt.minute).to_numpy()
    slot = np.full(len(df), -1); length = {}
    for i, (_, a, b) in enumerate(SESSIONS):
        m = ((mod >= a) | (mod < b)) if a > b else ((mod >= a) & (mod < b))
        slot[m] = i; length[i] = (1440 - a + b) if a > b else (b - a)
    start = np.array([SESSIONS[i][1] for i in range(5)])
    d = df.assign(slot=slot, mod=mod)[slot >= 0].reset_index(drop=True)
    d["elapsed"] = (d["mod"] - start[d.slot]) % 1440                      # minutes since the session start
    g = d.groupby(["sess", "slot"], sort=True)
    s = g.agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
              vol=("volume", "sum"), bars=("open", "size"), first_bar=("elapsed", "first")).reset_index()
    ih = d.loc[g.high.idxmax().to_numpy(), "elapsed"].to_numpy()          # first bar at the high
    il = d.loc[g.low.idxmin().to_numpy(), "elapsed"].to_numpy()
    L = s.slot.map(length).to_numpy()
    s["t_high"], s["t_low"] = ih / L, il / L
    s["first"] = np.where(ih < il, "high", np.where(il < ih, "low", "same bar"))
    s["coverage"] = s.bars / L
    s["sess"] = pd.to_datetime(s.sess)
    s["name"] = s.slot.map(dict(enumerate(NAMES)))
    n_all = len(s)
    s = s[(s.coverage >= 0.4) & (s.h > s.l)].copy()
    dropped = n_all - len(s)

    days = pd.Index(sorted(s.sess.unique()))
    s["k"] = days.get_indexer(s.sess) * 5 + s.slot
    s = s.sort_values("k").reset_index(drop=True)
    prev_ok = np.r_[False, np.diff(s.k.to_numpy()) == 1]
    s["prev_ok"] = prev_ok
    s["weekend"] = (s.slot == 0) & (s.sess.dt.dayofweek == 0)
    for c in ["h", "l", "c", "o"]:
        s[f"p{c}"] = s[c].shift(1).where(prev_ok)
    s["rng"] = s.h - s.l
    s["mid"] = (s.h + s.l) / 2
    s["er"] = (s.c - s.o).abs() / s.rng
    s["dir"] = np.sign(s.c - s.o).astype(int)
    s["clv"] = (s.c - s.l) / s.rng
    s["olv"] = (s.o - s.l) / s.rng
    s["atr"] = s.sess.map(atr14(df))
    s["rng_pct"] = 100 * s.rng / s.o
    s["rng_atr"] = s.rng / s.atr
    s["gap_atr"] = (s.o - s.pc) / s.atr
    s["open_vs_prev"] = np.select(
        [s.ph.isna(), s.o > s.ph, s.o >= (s.ph + s.pl) / 2, s.o >= s.pl],
        [None, "above prev high", "prev upper half", "prev lower half"], "below prev low")
    took_h, took_l = s.h > s.ph, s.l < s.pl
    s["vs_prev"] = np.select([s.ph.isna(), took_h & took_l, took_h, took_l],
                             [None, "took both", "took high only", "took low only"], "inside")
    s["vol_rel"] = s.vol / s.groupby("slot").vol.transform(lambda x: x.shift(1).rolling(20, min_periods=15).median())
    grp = s.groupby("slot").rng_atr
    q1 = grp.transform(lambda x: x.shift(1).rolling(250, min_periods=100).quantile(1 / 3))
    q2 = grp.transform(lambda x: x.shift(1).rolling(250, min_periods=100).quantile(2 / 3))
    s["size"] = np.select([q1.isna() | s.rng_atr.isna(), s.rng_atr < q1, s.rng_atr > q2], [None, "small", "big"], "normal")
    s["shape"] = shape(s)
    s["period"] = period(s.sess)
    s["year"] = s.sess.dt.year
    s["dow"] = s.sess.dt.day_name().str[:3]
    s = add_regime(s)
    s = add_events(s)
    s.attrs["dropped"] = dropped
    return s


def shape(s, trend_er=TREND_ER, wick=WICK, relational_first=False):
    up, dn = (s.er >= trend_er) & (s.dir > 0), (s.er >= trend_er) & (s.dir < 0)
    inside = s.ph.notna() & (s.h <= s.ph) & (s.l >= s.pl)
    expn = s.ph.notna() & (s.h > s.ph) & (s.l < s.pl)
    rej_up = (s.clv >= wick) & (s.olv >= 0.5)
    rej_dn = (s.clv <= 1 - wick) & (s.olv <= 0.5)
    rules = [(up, "trend up"), (dn, "trend down"), (inside, "inside"), (expn, "expansion")]
    if relational_first:
        rules = rules[2:] + rules[:2]
    rules += [(rej_up, "rejection up"), (rej_dn, "rejection down")]
    return np.select([r[0] for r in rules], [r[1] for r in rules], "rotation")


def add_regime(s):
    v = pd.read_csv(VOL / "VIX.csv", parse_dates=["date"]).set_index("date").close
    v3 = pd.read_csv(VOL / "VIX3M.csv", parse_dates=["date"]).set_index("date").close
    ratio = (v / v3).dropna()
    # value at the last close strictly before the trading day (Open/Asia sessions start the evening before it)
    prior = ratio.reindex(ratio.index.union(s.sess.unique())).ffill().shift(1)
    r = s.sess.map(prior)
    s["vix_ratio"] = r
    s["regime"] = np.select([r.isna(), r < 0.9, r < 1.0], [None, "calm (<0.9)", "normal (0.9-1)"], "stressed (>=1)")
    return s


def add_events(s):
    p = ROOT / "research" / "data" / "econ_calendar.csv"
    s["event"] = None
    if not p.exists():
        return s
    cal = pd.read_csv(p, parse_dates=["date"])
    t = cal.time_et.str.slice(0, 2).astype(int) * 60 + cal.time_et.str.slice(3, 5).astype(int)
    # release time -> session of that trading day (all scheduled US releases fall in daytime sessions)
    def which(m):
        for name, a, b in SESSIONS[2:]:
            if a <= m < b:
                return name
        return None
    cal["name"] = [which(m) for m in t]
    key = cal.groupby(["date", "name"]).event.agg(lambda x: "+".join(sorted(set(x))))
    s["event"] = [key.get((d, n)) for d, n in zip(s.sess, s.name)]
    days = cal.groupby("date").event.agg(lambda x: "+".join(sorted(set(x))))
    s["event_day"] = s.sess.map(days)
    return s


# ---------------------------------------------------------------------------------------------- phase 1 report
def phase1(s, sym):
    out = []
    p = lambda *a: out.append(" ".join(str(x) for x in a))
    hr = lambda t: p("\n" + "=" * 118 + "\n" + t + "\n")
    p(__doc__)
    p(f"{sym.upper()}: {len(s):,} sessions kept, {s.attrs.get('dropped', 0):,} dropped (< 40% of minutes with a bar, "
      f"or zero range), {s.sess.min().date()} -> {s.sess.max().date()}")
    p("OOT sessions are built but every table below uses dev + holdout only, as the plan requires.")
    x = s[s.period != "oot"]

    hr("0. SANITY CHECKS")
    p("sessions per year (dev + holdout):")
    p(x.pivot_table(index="year", columns="name", values="o", aggfunc="size")[NAMES].to_string())
    p("\nmedian minutes with a bar, as a share of the session:")
    p(x.groupby("name").coverage.median()[NAMES].round(3).to_string())
    p("\nfirst bar, minutes after the session start (DST check: should be 0 summer and winter):")
    q = x.assign(dst=np.where(x.sess.dt.month.isin([1, 2, 12]), "winter", np.where(x.sess.dt.month.isin([6, 7, 8]), "summer", "other")))
    p(q[q.dst != "other"].pivot_table(index="name", columns="dst", values="first_bar", aggfunc="median").loc[NAMES].to_string())
    p(f"\nback-to-back links: {x.prev_ok.mean():.1%} of sessions follow the previous one directly; "
      f"{int(x.weekend.sum())} Monday Open sessions follow Friday NY PM over a weekend")
    p("\nevent tags (FOMC only for now; CPI/NFP pending a source):")
    p(x.event.value_counts(dropna=True).to_string() if x.event.notna().any() else "  none")

    hr("1. TYPICAL SESSION - medians, dev + holdout")
    p(x.groupby("name").agg(range_pts=("rng", "median"), range_pct=("rng_pct", "median"), range_atr=("rng_atr", "median"),
                            er=("er", "median"), share_up=("dir", lambda d: (d > 0).mean()),
                            high_first=("first", lambda f: (f == "high").mean()),
                            took_prev_high=("vs_prev", lambda v: v.isin(["took both", "took high only"]).mean()),
                            took_prev_low=("vs_prev", lambda v: v.isin(["took both", "took low only"]).mean()),
                            inside_prev=("vs_prev", lambda v: (v == "inside").mean())).loc[NAMES].round(3).to_string())

    hr("2. SHAPE SHARES (%) by session - dev | holdout")
    for per in ["dev", "holdout"]:
        y = x[x.period == per]
        t = pd.crosstab(y.name, y["shape"], normalize="index").reindex(index=NAMES, columns=SHAPES) * 100
        t["n"] = y.groupby("name").size()
        p(f"\n{per}:"); p(t.round(1).to_string())

    hr("3. SIZE x SHAPE (%) within each session - dev")
    y = x[(x.period == "dev") & (x["size"].notna())]
    for nm in NAMES:
        z = y[y.name == nm]
        t = pd.crosstab(z["size"], z["shape"], normalize="index").reindex(index=["small", "normal", "big"], columns=SHAPES) * 100
        t["n"] = z.groupby("size").size()
        p(f"\n{nm}:"); p(t.round(1).to_string())

    hr("4. SHAPE SHARES (%) BY YEAR - every session pooled, dev + holdout")
    t = pd.crosstab(x.year, x["shape"], normalize="index").reindex(columns=SHAPES) * 100
    p(t.round(1).to_string())

    hr("5. SHAPE SHARES (%) BY VIX/VIX3M REGIME at the prior close - dev + holdout")
    for nm in NAMES:
        z = x[(x.name == nm) & x.regime.notna()]
        t = pd.crosstab(z.regime, z["shape"], normalize="index").reindex(columns=SHAPES) * 100
        t["n"] = z.groupby("regime").size()
        p(f"\n{nm}:"); p(t.round(1).to_string())

    hr("6. ROBUSTNESS OF THE DEFINITIONS - shape shares (%) under the alternatives, all sessions pooled, dev")
    y = x[x.period == "dev"]
    rows = {}
    for lab, kw in [("main (er .60, wick .75)", {}), ("er .50", {"trend_er": .5}), ("er .70", {"trend_er": .7}),
                    ("wick .67", {"wick": .67}), ("wick .80", {"wick": .8}), ("inside/expansion first", {"relational_first": True})]:
        rows[lab] = pd.Series(shape(y, **kw)).value_counts(normalize=True).reindex(SHAPES) * 100
    p(pd.DataFrame(rows).T.round(1).to_string())

    hr("7. EVENT DAYS - NY PM shape and size on FOMC days vs other days, dev + holdout")
    z = x[x.name == "NY PM"].assign(fomc=lambda d: np.where(d.event.fillna("").str.contains("FOMC"), "FOMC", "other"))
    t = pd.crosstab(z.fomc, z["shape"], normalize="index").reindex(columns=SHAPES) * 100
    t["median range ATR"] = z.groupby("fomc").rng_atr.median(); t["n"] = z.groupby("fomc").size()
    p(t.round(2).to_string())

    txt = "\n".join(out)
    (OUT / f"session_profiles_phase1_{sym}.txt").write_text(txt + "\n")
    print(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="nq")
    a = ap.parse_args()
    s = build(a.symbol)
    s.to_parquet(str(CACHE).format(sym=a.symbol))
    phase1(s, a.symbol)


if __name__ == "__main__":
    main()
