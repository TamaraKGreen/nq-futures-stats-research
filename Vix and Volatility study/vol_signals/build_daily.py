"""Build roll-adjusted daily NQ and ES bars (plus intraday NQ session fields) for the volatility-signal study.

    python3 "Vix and Volatility study/vol_signals/build_daily.py"

Writes Vix and Volatility study/vol_signals/daily_futures.parquet and Vix and Volatility study/vol_signals/rolls.csv.

Why this exists
---------------
The 15-year 1-minute data is raw front-month, so every quarterly roll leaves a price jump. Multi-day returns that
span a roll would include it (since 2022 an NQ/ES roll gap is ~0.7-1%, as big as a typical day's move).
This script finds every roll, measures its gap, and builds a **ratio back-adjusted** series: prices before a roll
are multiplied by new/old (raising them to the new contract's level), so percentage returns are exact and the latest contract keeps its real prices.

How rolls are found (each checked against independent prices, see rolls.csv `check_*` columns):
- NQ, 15-year source (to 2025-03-14): the vendor switches contract at the 00:00 UTC bar (19:00/20:00 New York)
  of the roll session. In each Mar/Jun/Sep/Dec, the largest bar-to-bar jump at that bar is the roll; a one-minute
  jump in the evening is otherwise ~0, so the jump *is* the gap. Matches roll_table.csv to a few points 2022-2024.
- NQ, NinjaTrader source (2025-03-14 on): roll dates and gaps from research/data/roll_table.csv (gaps there come
  from both contracts' prices, which matters: in Sep 2026 a 299-point roll was hidden by a -310 weekend move).
- ES: the vendor switches at the session open (18:00), so the visible gap = roll gap + the real overnight move.
  The roll session is the most abnormal session-open gap of the expiry month; the real move is estimated from NQ's
  session-open gap that same evening (beta-scaled, NQ has no roll in that gap) and subtracted.
- ES Aug-Nov 2026 and NQ 2026-11-25/27 come from NinjaTrader daily bars (nt_daily_topup.csv); the Sep 2026 ES roll
  gap is the difference of the ESU6/ESZ6 closes on 2026-09-11.

Only NYSE trading days are kept (CME also trades some holidays, e.g. Thanksgiving morning).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402

OUT = STUDY / "vol_signals"
ROLL_TABLE = ROOT / "research" / "data" / "roll_table.csv"
TOPUP = OUT / "nt_daily_topup.csv"

# Independent checks: new-contract close minus old-contract close on the session before the roll (NinjaTrader).
ES_ROLL_CHECKS = {"2025-12": 6848 - 6793, "2026-03": 6791.25 - 6740, "2026-06": 7624.25 - 7559}


def minutes_of_day(ts):
    return ts.dt.hour * 60 + ts.dt.minute


def session_table(d):
    g = d.groupby("sess")
    s = pd.DataFrame({"o": g.open.first(), "c": g.close.last()})
    s["gap"] = s.o - s.c.shift()
    s["rg"] = s.gap / s.c.shift()
    s["z"] = s.rg.abs() / s.rg.abs().rolling(41, center=True, min_periods=10).median()
    return s


def expiry_windows(sess_index):
    years = sorted(set(sess_index.year))
    for y in years:
        for m in (3, 6, 9, 12):
            yield f"{y}-{m:02d}", pd.Timestamp(y, m, 7), pd.Timestamp(y, m, 20)  # rolls fall on days 9-19


def nq_rolls(nq):
    rt = pd.read_csv(ROLL_TABLE, parse_dates=["roll_sess"])
    nt_start = nq.loc[nq.src == "nt", "sess"].min()
    utc = nq.ts.dt.tz_convert("UTC")
    nq = nq.assign(jump=nq.open - nq.close.shift(), utc0=(utc.dt.hour == 0) & (utc.dt.minute == 0))
    rows = []
    for q, lo, hi in expiry_windows(pd.DatetimeIndex(nq.sess.unique())):
        if hi < nq.sess.min() or hi >= nt_start:  # the NinjaTrader-era roll table covers that quarter
            continue
        w = nq[(nq.sess >= lo) & (nq.sess <= hi) & nq.utc0 & (nq.src == "15y")]
        if w.empty:
            continue
        b = w.loc[w.jump.abs().idxmax()]
        t = rt[(rt.roll_sess >= lo) & (rt.roll_sess <= hi)]
        rows.append(dict(symbol="nq", quarter=q, roll_sess=b.sess, roll_ts=b.ts, gap=b.jump, method="00utc_jump",
                         old_price=b.open - b.jump,
                         check_gap=t.gap.iloc[0] if len(t) else np.nan,
                         check_sess=t.roll_sess.iloc[0] if len(t) else pd.NaT))
    for _, r in rt[rt.roll_sess >= nt_start].iterrows():
        first = nq[nq.sess == r.roll_sess].iloc[0]
        prev_close = nq[nq.sess < r.roll_sess].close.iloc[-1]
        rows.append(dict(symbol="nq", quarter=f"{r.roll_sess.year}-{r.roll_sess.month:02d}", roll_sess=r.roll_sess,
                         roll_ts=first.ts, gap=r.gap, method="roll_table", old_price=prev_close,
                         check_gap=r.gap, check_sess=r.roll_sess))
    return pd.DataFrame(rows)


def es_rolls(es, nq_sess, nq_roll):
    s = session_table(es)
    n = nq_sess[["rg"]].rename(columns={"rg": "nq_rg"}).copy()
    # NQ session-open gaps that contain an NQ roll (NinjaTrader era rolls at the open) are not real moves
    for _, r in nq_roll[nq_roll.method == "roll_table"].iterrows():
        if r.roll_sess in n.index:
            n.loc[r.roll_sess, "nq_rg"] -= r.gap / r.old_price
    s = s.join(n)
    # beta of ES on NQ session-open gaps, fitted away from roll months' first three weeks
    in_window = pd.Series(False, index=s.index)
    for _, lo, hi in expiry_windows(pd.DatetimeIndex(s.index)):
        in_window |= (s.index >= lo) & (s.index <= hi)
    ok = s[~in_window].dropna(subset=["rg", "nq_rg"])
    beta = (ok.rg * ok.nq_rg).sum() / (ok.nq_rg ** 2).sum()
    # pick the roll by the residual gap (visible gap minus the NQ-implied real move), not the raw gap
    s["resid"] = s.rg - beta * s.nq_rg.fillna(0)
    s["rz"] = s.resid.abs() / s.resid.abs().rolling(41, center=True, min_periods=10).median()
    rows = []
    for q, lo, hi in expiry_windows(pd.DatetimeIndex(s.index)):
        w = s.loc[lo:hi]
        if len(w) < 5:
            continue
        rows.append((q, w.rz.idxmax()))
    out = []
    for q, d in rows:
        r = s.loc[d]
        prev_close = r.o - r.gap
        real = beta * r.nq_rg * prev_close if pd.notna(r.nq_rg) else 0.0
        first_ts = es.loc[es.sess == d, "ts"].iloc[0]
        out.append(dict(symbol="es", quarter=q, roll_sess=d, roll_ts=first_ts, gap=r.gap - real,
                        method=f"open_gap_minus_nq_beta{beta:.2f}", old_price=prev_close,
                        raw_open_gap=r.gap, rz=r.rz, check_gap=ES_ROLL_CHECKS.get(q, np.nan), check_sess=pd.NaT))
    return pd.DataFrame(out), beta


def ratio_factor(ts, rolls):
    """Multiplier for each bar: product of new/old over every roll after that bar (lifts old-contract prices to
    the new contract's level, so the series is continuous and the latest contract keeps its real prices)."""
    f = np.ones(len(ts))
    for _, r in rolls.iterrows():
        ratio = (r.old_price + r.gap) / r.old_price
        f[(ts < r.roll_ts).to_numpy()] *= ratio
    return f


def daily_bars(d):
    t = minutes_of_day(d.ts)
    rth = (t >= 570) & (t < 960)
    on = ~rth & ((t >= 1080) | (t < 570))  # 18:00 -> 09:29
    fh = (t >= 570) & (t < 630)            # first hour 09:30-10:29
    g = d.groupby("sess")
    out = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(),
                        "volume": g.volume.sum(), "bars": g.close.size()})
    r = d[rth].groupby("sess")
    out["rth_open"], out["rth_high"], out["rth_low"], out["rth_close"] = (r.open.first(), r.high.max(),
                                                                          r.low.min(), r.close.last())
    o = d[on].groupby("sess")
    out["on_high"], out["on_low"] = o.high.max(), o.low.min()
    f = d[fh].groupby("sess")
    out["fh_high"], out["fh_low"], out["fh_close"] = f.high.max(), f.low.min(), f.close.last()
    out["rth_bars"] = r.close.size()
    # 18:00 -> 15:59: the window the "Expected Volatility" Pine script shades (session 1800-1600)
    e = d[(t >= 1080) | (t < 960)].groupby("sess")
    out["ev_high"], out["ev_low"], out["ev_close"] = e.high.max(), e.low.min(), e.close.last()
    return out


def main():
    raw = load_15y(["nq", "es"]).sort_values(["symbol", "ts"]).reset_index(drop=True)
    nq = raw[raw.symbol == "nq"].reset_index(drop=True)
    es = raw[raw.symbol == "es"].reset_index(drop=True)

    nqr = nq_rolls(nq)
    esr, beta = es_rolls(es, session_table(nq), nqr)

    top = pd.read_csv(TOPUP, parse_dates=["sess"])
    u6 = top[(top.contract == "ESU6") & (top.sess == "2026-09-11")].close.iloc[0]
    z6 = top[(top.contract == "ESZ6") & (top.sess == "2026-09-11")].close.iloc[0]
    sep26 = pd.Timestamp("2026-09-13 18:00", tz="America/New_York")
    esr = pd.concat([esr, pd.DataFrame([dict(symbol="es", quarter="2026-09", roll_sess=pd.Timestamp("2026-09-14"),
                                             roll_ts=sep26, gap=z6 - u6, method="nt_contract_closes",
                                             old_price=u6, check_gap=z6 - u6)])], ignore_index=True)
    rolls = pd.concat([nqr, esr], ignore_index=True)

    nyse = mcal.get_calendar("NYSE").valid_days("2010-01-01", "2026-12-31").tz_localize(None)
    frames = []
    for sym, d, rr in (("nq", nq, nqr), ("es", es, esr)):
        d = d.copy()
        f = ratio_factor(d.ts, rr)
        for c in ("open", "high", "low", "close"):
            d[c] = d[c] * f
        day = daily_bars(d)
        # NinjaTrader top-up (daily only): sessions after the 1-minute data ends
        t = top[(top.symbol == sym) & (top.sess > day.index.max())].copy()
        t = t[~((t.contract == "ESU6") & (t.sess >= "2026-09-14")) & ~((t.contract == "ESZ6") & (t.sess < "2026-09-14"))]
        tf = ratio_factor(t.sess.dt.tz_localize("America/New_York") + pd.Timedelta(hours=12), rr)
        for c in ("open", "high", "low", "close"):
            t[c] = t[c] * tf
        t = t.set_index("sess")[["open", "high", "low", "close"]].assign(src="nt_daily")
        day = pd.concat([day.assign(src="1min"), t])
        day = day[day.index.isin(nyse)]
        day.insert(0, "symbol", sym)
        frames.append(day)
    daily = pd.concat(frames).rename_axis("date").reset_index()
    daily.to_parquet(OUT / "daily_futures.parquet", index=False)
    rolls.to_csv(OUT / "rolls.csv", index=False)

    print(f"ES overnight-gap beta on NQ: {beta:.2f}")
    print(rolls[["symbol", "quarter", "roll_sess", "gap", "check_gap", "method"]].tail(14).to_string(index=False))
    chk = rolls.dropna(subset=["check_gap"])
    chk = chk[chk.method != "roll_table"]
    chk = chk[chk.method != "nt_contract_closes"]
    print("\nindependent checks (estimated gap vs actual):")
    print(chk[["symbol", "quarter", "roll_sess", "check_sess", "gap", "check_gap"]].to_string(index=False))
    print("\n", daily.groupby("symbol").date.agg(["min", "max", "count"]))


if __name__ == "__main__":
    main()
