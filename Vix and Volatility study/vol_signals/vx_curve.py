"""VIX futures term structure: contango, roll yield, the long-VIX bleed, and curve signals for NQ / ES.

    python3 "Vix and Volatility study/data/vix_futures/build_vx.py" <raw_dir>   # once (see Vix and Volatility study/data/vix_futures/README.md)
    python3 "Vix and Volatility study/vol_signals/vx_curve.py"

Writes Vix and Volatility study/vol_signals/results/vx_*.csv.

Series (daily, NYSE trading days):
- VX1 / VX2: front and second VIX futures (settlement prices; a contract counts until the day before expiry).
- CM30: 30-day constant-maturity future, interpolated between VX1 and VX2 by calendar days to expiry.
- Synthetic long VIX futures index (like VXX's index): holds the CM30 mix, re-weighted daily; return on day t uses
  the weights set at t-1 and the same two contracts' settles on t (a contract expiring on t is valued at the VIX close).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDY))
from vol_signals import signals as S  # noqa: E402
from vol_signals.study import event_study, forward_table  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
VX = STUDY / "data" / "vix_futures" / "vx_settlements.csv.gz"


def curve():
    v = pd.read_csv(VX, parse_dates=["date", "expiry"])
    v["dte"] = (v.expiry - v.date).dt.days
    first = v.groupby("date").nth(0).set_index("date")
    second = v.groupby("date").nth(1).set_index("date")
    c = pd.DataFrame({"VX1": first.settle, "VX2": second.settle, "dte1": first.dte, "dte2": second.dte,
                      "c1": first.contract, "c2": second.contract})
    vix = S.load_closes()
    c = c.join(vix[["VIX", "VIX3M"]], how="inner")
    w1 = ((c.dte2 - 30) / (c.dte2 - c.dte1)).clip(0, 1)
    c["w1"] = np.where(c.dte1 >= 30, 1.0, w1)
    c["CM30"] = c.w1 * c.VX1 + (1 - c.w1) * c.VX2.fillna(c.VX1)
    # synthetic long-VIX-futures index
    px = v.pivot_table(index="date", columns="contract", values="settle")
    px = px.reindex(c.index)
    ret = []
    prev = None
    for d, row in c.iterrows():
        if prev is not None:
            pa, pb, wa = prev
            a_t = px.at[d, pa] if pa in px.columns and pd.notna(px.at[d, pa]) else row.VIX
            b_t = px.at[d, pb] if isinstance(pb, str) and pb in px.columns and pd.notna(px.at[d, pb]) else np.nan
            a_0 = px.at[prev_d, pa]
            b_0 = px.at[prev_d, pb] if isinstance(pb, str) and pb in px.columns else np.nan
            if pd.isna(b_0) or pd.isna(b_t):
                r = a_t / a_0 - 1
            else:
                r = (wa * a_t + (1 - wa) * b_t) / (wa * a_0 + (1 - wa) * b_0) - 1
            ret.append((d, r))
        prev, prev_d = (row.c1, row.c2, row.w1), d
    c["idx_ret"] = pd.Series(dict(ret))
    c["spot_front"] = c.VIX / c.VX1
    c["front_second"] = c.VX1 / c.VX2
    c["contango_pct"] = (c.VX2 / c.VX1 - 1) * 100
    c["roll_yield_30d"] = (c.VIX / c.CM30 - 1) * 100   # expected drift of the 30-day future to spot if VIX is unchanged
    c["term"] = c.VIX / c.VIX3M
    return c


def episodes(flag):
    g = (flag != flag.shift()).cumsum()
    e = flag.groupby(g).agg(["first", "size"])
    return e[e["first"]]["size"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c = curve()
    c.to_csv(OUT / "vx_curve_daily.csv", float_format="%.5f")
    print(f"VX curve: {c.index.min().date()} -> {c.index.max().date()}, {len(c)} days")

    # 1. how normal is contango?
    rows = []
    for name, cond in (("VX1 > VIX (spot below front)", c.VX1 > c.VIX), ("VX2 > VX1", c.VX2 > c.VX1),
                       ("full contango: VIX < VX1 < VX2", (c.VIX < c.VX1) & (c.VX1 < c.VX2)),
                       ("VIX/VX1 >= 1 (spot above front)", c.spot_front >= 1), ("VX1/VX2 >= 1", c.front_second >= 1),
                       ("VIX/VIX3M >= 1", c.term >= 1)):
        need = c.VX2 if "VX2" in name else c.VIX3M if "VIX3M" in name else c.VX1
        x = cond[need.notna()]   # only days where the inputs exist (VIX3M starts 2009, VX2 has a few gaps)
        ep = episodes(x.astype(bool))
        rows.append(dict(state=name, pct_days=x.mean() * 100, episodes=len(ep), median_len=ep.median(),
                         pct_1day=(ep == 1).mean() * 100, pct_5plus=(ep >= 5).mean() * 100,
                         pct_20plus=(ep >= 20).mean() * 100, max_len=ep.max()))
    states = pd.DataFrame(rows)
    states.to_csv(OUT / "vx_states.csv", index=False, float_format="%.2f")

    # 2. the bleed: synthetic long-VIX-futures index returns by the prior day's curve state
    c["state"] = np.select([c.spot_front.shift() >= 1, c.contango_pct.shift() > 5, c.contango_pct.shift() > 0],
                           ["backwardation (VIX >= VX1)", "steep contango (VX2/VX1 > +5%)", "mild contango"], "flat / inverted VX1-VX2")
    rows = []
    g_all = c.dropna(subset=["idx_ret"]).assign(dv=c.VIX.pct_change() * 100, r=c.idx_ret * 100).dropna(subset=["dv"])
    for st, g in g_all.groupby("state"):
        beta, icpt = np.polyfit(g.dv, g.r, 1)   # intercept = index return on a day VIX does not move = roll effect
        rows.append(dict(state=st, days=len(g), avg_daily_ret=g.r.mean(), avg_vix_change=g.dv.mean(),
                         per_month_pct=(np.exp(np.log1p(g.r / 100).mean() * 21) - 1) * 100,
                         roll_effect_per_day=icpt, roll_effect_per_month=((1 + icpt / 100) ** 21 - 1) * 100,
                         beta_to_vix=beta))
    b = pd.DataFrame(rows).set_index("state")
    b.to_csv(OUT / "vx_bleed.csv", float_format="%.3f")
    total = (1 + c.idx_ret.fillna(0)).prod()
    years = (c.index.max() - c.index.min()).days / 365.25
    yearly = (1 + c.idx_ret.fillna(0)).groupby(c.index.year).prod() - 1

    # roll-down check: how much of the gap between the 30-day future and spot closes over the next 21 days
    nxt = c.CM30.shift(-21)
    rd = pd.DataFrame({"gap": c.CM30 - c.VIX, "fut_change": nxt - c.CM30, "vix_change": c.VIX.shift(-21) - c.VIX}).dropna()
    rd["bucket"] = pd.cut(rd.gap, [-99, -2, -0.5, 0.5, 2, 4, 99])
    rows = []
    for bk, g in rd.groupby("bucket", observed=True):
        beta, icpt = np.polyfit(g.vix_change, g.fut_change, 1)   # future's 21-day change if VIX is unchanged
        rows.append(dict(gap_bucket=str(bk), n=len(g), avg_gap=g.gap.mean(), avg_future_change=g.fut_change.mean(),
                         avg_vix_change=g.vix_change.mean(), rolldown_if_vix_unchanged=icpt))
    roll = pd.DataFrame(rows)
    roll.to_csv(OUT / "vx_rolldown.csv", index=False, float_format="%.3f")

    # 3. signals for NQ / ES, using the same event machinery as the main study
    f = S.load_features().join(c[["spot_front", "front_second", "contango_pct"]], how="left")
    f["spot_above_front"] = S_flag(f.spot_front >= 1, f.spot_front)
    f["front_above_second"] = S_flag(f.front_second >= 1, f.front_second)
    extra = {
        "spot_above_front": dict(kind="on", desc="VIX/VX1 rises to >= 1"),
        "spot_below_front_again": dict(state="spot_above_front", kind="off", desc="VIX/VX1 back below 1"),
        "front_above_second": dict(kind="on", desc="VX1/VX2 rises to >= 1"),
        "front_below_second_again": dict(state="front_above_second", kind="off", desc="VX1/VX2 back below 1"),
    }
    saved = dict(S.SIGNALS)
    S.SIGNALS.clear()
    S.SIGNALS.update({"term_inverted": saved["term_inverted"], "term_normalises": saved["term_normalises"], **extra})
    fut = pd.read_parquet(STUDY / "vol_signals" / "daily_futures.parquet")
    fw = forward_table(fut)
    fw = fw[fw.index.isin(f.index)]
    ev = event_study(f, fw)
    S.SIGNALS.clear()
    S.SIGNALS.update(saved)
    ev.to_csv(OUT / "vx_events.csv", index=False, float_format="%.5f")

    pd.set_option("display.width", 220)
    print("\n1. curve states\n", states.round(1).to_string(index=False))
    print("\n2. synthetic long-VIX-futures index by prior-day state\n", b.round(3).to_string())
    yearly.mul(100).round(1).rename("index_return_pct").to_csv(OUT / "vx_index_yearly.csv")
    print(f"   whole period: {total:.4f}x  ({(total ** (1 / years) - 1) * 100:.1f}% a year)  "
          f"years down: {(yearly < 0).sum()} of {len(yearly)}")
    print("\n   roll-down: 30-day future minus VIX vs the next 21 days\n", roll.round(2).to_string(index=False))
    x = ev[(ev.period == "all") & ev.horizon.isin([5, 20])].copy()
    for col in ("mean", "excess", "excess_ci5", "excess_ci95"):
        x[col] = (x[col] * 100).round(2)
    x["pct_up"] = (x.pct_up * 100).round(0)
    print("\n3. signals (all years)\n", x[["signal", "symbol", "horizon", "n", "mean", "pct_up", "excess", "excess_ci5",
                                          "excess_ci95"]].sort_values(["signal", "symbol", "horizon"]).to_string(index=False))
    for per in ("dev", "oot"):
        y = ev[(ev.period == per) & (ev.horizon == 20)]
        print(per, {f"{r.signal}/{r.symbol}": (int(r.n), round(r.excess * 100, 2)) for r in y.itertuples()})


def S_flag(cond, x):
    return cond.where(x.notna())


if __name__ == "__main__":
    main()
