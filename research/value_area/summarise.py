"""Summary tables for the value-area re-entry study (reads research/output/value_area/events_<sym>.parquet).

    python3 research/value_area/summarise.py

Writes research/value_area/results/:
    summary.csv     every symbol x range x profile x trigger variant x side (opened above / below)
    context.csv     the same, split by one context at a time (open distance, value-area width vs normal,
                    trigger timing, distance left to the far edge at the trigger, value-area width quintiles by
                    width / ATR and by width % of price)
    quintile_bounds.csv   what each quintile covers (min / median / max of the measure)
    by_year.csv     the main cells by year
    report.txt      readable version of the main tables
Rates are % of ranges. 'edge' = real minus random walk (same distance, same time left, direction removed), with a
paired t-statistic over ranges.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "research" / "output" / "value_area"
RES = Path(__file__).resolve().parent / "results"
RES.mkdir(exist_ok=True)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)
pd.set_option("display.max_columns", 40)

RT_ORDER = ["1h", "4h", "asia", "london", "rth", "rth_dayva", "day", "week"]
RT_NAME = {"1h": "1h", "4h": "4h", "asia": "Asia", "london": "London", "rth": "RTH (prior RTH VA)",
           "rth_dayva": "RTH (prior full-day VA)", "day": "Full day 18:00-17:00", "week": "Week"}


def load():
    E = pd.concat([pd.read_parquet(EV / f"events_{s}.parquet") for s in ("nq", "es", "gc")], ignore_index=True)
    E["sess"] = pd.to_datetime(E.sess)
    E["w"] = E.vah - E.val
    # value-area width vs normal: prior-20 median of the same range type / slot (in % of price), per profile
    base = E[E.variant == "open"][["sym", "rtype", "slot", "profile", "sess", "w", "open_px"]].copy()
    base["wp"] = base.w / base.open_px * 100
    base = base.sort_values("sess")
    base["norm"] = base.groupby(["sym", "rtype", "slot", "profile"]).wp.transform(
        lambda s: s.shift(1).rolling(20, min_periods=10).median())
    base["w_rel"] = base.wp / base.norm
    # ATR of this range type: mean high-low of the previous 14 ranges of the same type and slot
    gk = base.groupby(["sym", "rtype", "slot", "profile"])
    base = base.merge(E[(E.variant == "open")][["sym", "rtype", "slot", "profile", "sess", "rng"]],
                      on=["sym", "rtype", "slot", "profile", "sess"], how="left").sort_values("sess")
    gk = base.groupby(["sym", "rtype", "slot", "profile"])
    base["atr"] = gk.rng.transform(lambda s: s.shift(1).rolling(14, min_periods=10).mean())
    base["va_atr"] = base.w / base.atr
    # quintiles within symbol x range type x slot (full sample), 1 = narrowest value area
    for c in ("va_atr", "wp"):
        base[c + "_q"] = base.groupby(["sym", "rtype", "slot", "profile"])[c].transform(
            lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1 if s.notna().sum() >= 50 else np.nan)
    E = E.merge(base[["sym", "rtype", "slot", "profile", "sess", "w_rel", "va_atr", "va_atr_q", "wp", "wp_q"]],
                on=["sym", "rtype", "slot", "profile", "sess"], how="left")
    side = E.side
    E["open_out"] = np.where(side == 1, E.open_px - E.vah, np.where(side == -1, E.val - E.open_px, np.nan)) / E.w
    return E


def cell(g):
    """g: the outside opens of one cell (side != 0)."""
    n_out = len(g)
    t = g[g.trig == 1]
    n = len(t)
    r = dict(n_out=n_out, trig_pct=100 * n / n_out if n_out else np.nan, n=n)
    if n < 20:
        return r
    ed = (t.far - t.rw_far).dropna()
    r.update(far=100 * t.far.mean(), rw_far=100 * t.rw_far.mean(), edge=100 * ed.mean(),
             t_edge=ed.mean() / (ed.std(ddof=1) / np.sqrt(len(ed))) if ed.std(ddof=1) > 0 else np.nan,
             poc=100 * t.poc_hit.mean(), rw_poc=100 * t.rw_poc.mean(),
             reexit=100 * t.reexit.mean() if (t.t_trig > 0).any() else np.nan,
             t_far_med=t.t_far.median(), mae_med=t.mae.median(), mae_p75=t.mae.quantile(0.75),
             mfe_far_med=t.mfe_far.median(), d_far_med=t.d_far.median(), t_trig_med=t.t_trig.median())
    return r


def table(E, keys):
    out = []
    X = E[E.side != 0]
    for k, g in X.groupby(keys, sort=False, observed=True):
        out.append(dict(zip(keys, k if isinstance(k, tuple) else (k,)), **cell(g)))
    return pd.DataFrame(out)


def main():
    E = load()
    keys = ["sym", "rtype", "profile", "variant", "side"]
    share = E[E.variant == "open"].groupby(["sym", "rtype", "profile"]).side.agg(
        above=lambda s: 100 * (s == 1).mean(), below=lambda s: 100 * (s == -1).mean(), n_ranges="size").reset_index()
    S = table(E, keys)
    S["side"] = S.side.map({1: "above", -1: "below"})
    S.to_csv(RES / "summary.csv", index=False, float_format="%.3f")
    share.to_csv(RES / "open_share.csv", index=False, float_format="%.2f")

    # ---- contexts (va profile, all variants) -------------------------------------------------------------------
    X = E[(E.side != 0)].copy()
    X["ctx_open_out"] = pd.cut(X.open_out, [0, 0.25, 0.5, 1, np.inf], right=False,
                               labels=["<0.25 VA", "0.25-0.5", "0.5-1", ">=1 VA"]).astype(str)
    X["ctx_w_rel"] = pd.cut(X.w_rel, [0, 0.75, 1.25, np.inf], right=False,
                            labels=["narrow <0.75x", "normal", "wide >=1.25x"]).astype(str)
    X["ctx_t_trig"] = pd.cut(X.t_trig / X.dur, [-0.01, 0.1, 0.25, 0.5, 1.01],
                             labels=["first 10%", "10-25%", "25-50%", "after 50%"]).astype(str)
    X["ctx_d_far"] = pd.cut(X.d_far, [0, 0.5, 0.8, 0.95, np.inf], right=False,
                            labels=["<0.5 VA", "0.5-0.8", "0.8-0.95", ">=0.95 (at the edge)"]).astype(str)
    QL = {1: "Q1 narrowest", 2: "Q2", 3: "Q3", 4: "Q4", 5: "Q5 widest"}
    X["ctx_va_atr_q"] = X.va_atr_q.map(QL).astype(str)
    X["ctx_wp_q"] = X.wp_q.map(QL).astype(str)
    ctx_rows = []
    for c in ("ctx_open_out", "ctx_w_rel", "ctx_t_trig", "ctx_d_far", "ctx_va_atr_q", "ctx_wp_q"):
        T = table(X, keys + [c]).rename(columns={c: "bucket"})
        T["context"] = c[4:]
        ctx_rows.append(T)
    C = pd.concat(ctx_rows, ignore_index=True)
    C["side"] = C.side.map({1: "above", -1: "below"})
    C.to_csv(RES / "context.csv", index=False, float_format="%.3f")

    # ---- quintile bounds (what each fifth means, per range type) ------------------------------------------
    B = X[X.variant == "open"]
    qb = []
    for meas, qc in (("va_atr", "va_atr_q"), ("wp", "wp_q")):
        g = B.dropna(subset=[qc]).groupby(["sym", "rtype", "profile", qc])[meas].agg(["min", "median", "max"]).reset_index()
        g = g.rename(columns={qc: "q"})
        g["measure"] = "VA width / ATR" if meas == "va_atr" else "VA width % of price"
        qb.append(g)
    pd.concat(qb).to_csv(RES / "quintile_bounds.csv", index=False, float_format="%.4f")

    # ---- by year: the headline variants ---------------------------------------------------------------------
    main_var = {"1h": "5m x1", "4h": "15m x1", "asia": "5m x1", "london": "5m x1", "rth": "5m x1", "rth_dayva": "5m x1",
                "day": "5m x1", "week": "60m x1"}
    Y = X[X.variant == X.rtype.map(main_var)].copy()
    Y["year"] = Y.sess.dt.year
    YT = table(Y, ["sym", "rtype", "profile", "side", "year"])
    YT["side"] = YT.side.map({1: "above", -1: "below"})
    YT.to_csv(RES / "by_year.csv", index=False, float_format="%.3f")

    # ---- report -------------------------------------------------------------------------------------------------
    cols = ["variant", "side", "n_out", "trig_pct", "n", "far", "rw_far", "edge", "t_edge", "poc", "rw_poc", "reexit",
            "t_far_med", "mae_med", "mfe_far_med", "d_far_med"]
    lines = ["VALUE-AREA RE-ENTRY: open outside the prior range's value area, close back inside, trade to the far side.",
             "far / poc = % of triggered ranges reaching the far edge / POC before the range ends; rw_* = random walk",
             "from the trigger (same distance and time left, direction removed); edge = far - rw_far (t over ranges).",
             "trig_pct = % of outside opens that got the close inside; reexit = % with a trigger-bar close back outside",
             "on the open side before the far edge; t_far in minutes; mae / mfe_far / d_far in value-area widths.",
             "variant 'open' = no trigger, measured from the open.", ""]
    for sym in ("nq", "es", "gc"):
        for rt in RT_ORDER:
            for prof in ("va", "range"):
                s = S[(S.sym == sym) & (S.rtype == rt) & (S.profile == prof)]
                if s.empty:
                    continue
                sh = share[(share.sym == sym) & (share.rtype == rt) & (share.profile == prof)].iloc[0]
                lines.append(f"{sym.upper()}  {RT_NAME[rt]}  profile={prof}   ranges {int(sh.n_ranges):,}; opened above "
                             f"{sh.above:.0f}%, below {sh.below:.0f}%")
                lines.append(s[cols].round(1).to_string(index=False))
                lines.append("")
    (RES / "report.txt").write_text("\n".join(lines))
    print(f"rows: summary {len(S)}, context {len(C)}, by_year {len(YT)}")


if __name__ == "__main__":
    main()
