"""
Size forecast: how wide will the next session be, given what the earlier sessions did? NQ, range in % of price.

    python3 research/stats/session_profiles.py      # first, if the parquet cache is missing
    python3 research/stats/session_size_forecast.py

Range    (high - low) / session open x 100, per session (Asia 19-02, London 02-08, NY AM 08-12, NY PM 12-17 ET).
Usual    the same session's median range over its previous 20 sessions (known before it starts).
Ratio    range / usual: 1.0 = a normal-sized session, 2.0 = twice its usual size.
Inputs   all known when the target session starts:
           usual (20-session median of the target), ATR14 of the futures day in % (days finished before),
           the ratio of each of the last four sessions (e.g. for NY AM: London, Asia, prior NY PM, prior NY AM),
           for Asia only (the one session after a break): the gap from the prior close (|gap| in % of price), Monday.
Model    one per target session, ordinary least squares on log(range), fitted on dev (2010-06 -> 2022).
         Forecast = exp(fit); the band is the dev residuals' 10th / 25th / 75th / 90th percentile around it.
Checked  on holdout (2023 -> 2025-07-09), never used for fitting. OOT (2025-07-10 ->) not looked at.
Scores   R2 of log range; median absolute error in % of the forecast; band coverage (should be 50% and 80%);
         against two baselines that need no model: "usual" alone (last 20 sessions' median) and usual x ATR fit.
Also     a lookup table: the earlier sessions' ratios in thirds (below / around / above usual) -> the target's
         median ratio and the share of sessions bigger than usual; and per-year holdout scores.
Output   research/output/session_size_forecast.txt and session_size_forecast.json (coefficients, bands, lookup and
         the latest usual values, for the page's calculator).
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

OUT = ROOT / "research" / "output"
NAMES = ["Asia", "London", "NY AM", "NY PM"]
LAGS = 4
pd.set_option("display.width", 220)


def build():
    d = pd.read_parquet(OUT / f"session_profiles_{SYM}.parquet").sort_values(["sess", "slot"]).reset_index(drop=True)
    d = d[d.rng_pct > 0].copy()
    d["usual"] = d.groupby("name").rng_pct.transform(lambda s: s.shift(1).rolling(20, min_periods=15).median())
    d["ratio"] = d.rng_pct / d.usual
    d["atr_pct"] = d.atr / d.o * 100
    d["gap_pct"] = (d.o - d.pc).abs() / d.o * 100
    d["monday"] = ((d.dow == "Mon") & (d.name == "Asia")) | d.weekend.fillna(False).astype(bool)
    # previous sessions in the chain (NY PM -> Asia -> London -> NY AM -> NY PM); position-based shift
    for k in range(1, LAGS + 1):
        d[f"r{k}"] = d.ratio.shift(k)
        d[f"n{k}"] = d.name.shift(k)
        # a lag is valid only if it is the expected session in the chain and within 5 calendar days
        d[f"ok{k}"] = (d.sess - d.sess.shift(k)).dt.days.le(5)
    return d


def lag_names(target):
    i = NAMES.index(target)
    out = []
    for k in range(1, LAGS + 1):
        j = (i - k) % 4
        out.append(("prior " if i - k < 0 else "") + NAMES[j])
    return out


def design(g, target):
    X = pd.DataFrame({"const": 1.0, "log usual": np.log(g.usual), "log ATR %": np.log(g.atr_pct)}, index=g.index)
    for k in range(1, LAGS + 1):
        X[f"log ratio lag{k}"] = np.log(g[f"r{k}"])
    if target == "Asia":                       # the only session after a break: gap and the weekend matter there
        X["gap %"] = g.gap_pct
        X["monday"] = g.monday.astype(float)
    return X


def fit(X, y):
    b, *_ = np.linalg.lstsq(X.to_numpy(), y.to_numpy(), rcond=None)
    return pd.Series(b, index=X.columns)


def scores(y, yhat, q):
    e = y - yhat
    r2 = 1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum()
    mae = np.median(np.abs(np.exp(e) - 1)) * 100
    c50 = ((e >= q[25]) & (e <= q[75])).mean() * 100
    c80 = ((e >= q[10]) & (e <= q[90])).mean() * 100
    return {"R2": round(r2, 3), "median abs error %": round(mae, 1), "in 50% band": round(c50, 1), "in 80% band": round(c80, 1)}


SYM = "nq"


def main():
    global SYM
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--symbol", default="nq"); SYM = ap.parse_known_args()[0].symbol
    d = build()
    txt, page = [__doc__], {"targets": [], "latest": {}}
    for target in NAMES:
        g = d[d.name == target].copy()
        need = ["usual", "atr_pct", "gap_pct"] + [f"r{k}" for k in range(1, LAGS + 1)]
        keep = g[need].notna().all(1) & g[[f"ok{k}" for k in range(1, LAGS + 1)]].fillna(False).all(1) & (g[need[3:]] > 0).all(1)
        g = g.loc[keep]
        g = g[g.period.isin(["dev", "holdout"])]
        dev, hold = g[g.period == "dev"], g[g.period == "holdout"]
        X, y = design(g, target), np.log(g.rng_pct)
        Xd, yd, Xh, yh = X.loc[dev.index], y.loc[dev.index], X.loc[hold.index], y.loc[hold.index]
        names = lag_names(target)
        rows = {}
        # baseline 1: usual alone, no fit except a constant (median of log(range/usual) in dev)
        c0 = np.median(yd - Xd["log usual"])
        for lab, cols in [("usual alone", None), ("usual + ATR", ["const", "log usual", "log ATR %"]),
                          ("full model", list(X.columns))]:
            if cols is None:
                pd_, ph_ = Xd["log usual"] + c0, Xh["log usual"] + c0
            else:
                b = fit(Xd[cols], yd); pd_, ph_ = Xd[cols] @ b, Xh[cols] @ b
                if lab == "full model":
                    bfull = b
            q = {p: np.percentile(yd - pd_, p) for p in (10, 25, 75, 90)}
            rows[lab] = {"dev": scores(yd, pd_, q), "holdout": scores(yh, ph_, q), "q": q, "ph": ph_, "pd": pd_}
        qf = rows["full model"]["q"]
        # dev bootstrap of coefficient spread (blocks of 20 sessions)
        rng = np.random.default_rng(3); blk = np.arange(len(Xd)) // 20; nb = blk.max() + 1
        bs = []
        for _ in range(300):
            pick = np.isin(blk, rng.integers(0, nb, nb))
            idx = np.concatenate([np.where(blk == j)[0] for j in rng.integers(0, nb, nb)])
            bs.append(fit(Xd.iloc[idx], yd.iloc[idx]).to_numpy())
        lo, hi = np.percentile(np.array(bs), [2.5, 97.5], 0)

        txt.append("\n" + "=" * 110 + f"\n{target}  (dev n={len(dev)}, holdout n={len(hold)})  "
                   f"usual range now: {g.usual.iloc[-1]:.2f}%  [lags: " + ", ".join(names) + "]")
        txt.append("\nHow well each forecast does (holdout = 2023 -> 2025-07, not used for fitting):")
        sc = pd.DataFrame({f"{lab} {p}": rows[lab][p] for lab in rows for p in ("dev", "holdout")}).T
        txt.append(sc.to_string())
        lbl = {"log ratio lag%d" % (k + 1): f"{names[k]} ratio (log)" for k in range(LAGS)}
        coef = pd.DataFrame({"coef": bfull, "lo": lo, "hi": hi}).rename(index=lbl).round(3)
        txt.append("\nFull model coefficients (log range), 95% block-bootstrap range:\n" + coef.to_string())
        txt.append("Read: a coefficient of 0.2 on a session's log ratio means that if it was twice its usual size, the "
                   "target's forecast goes up by 2^0.2 - 1 = 15%.")

        # what the forecast means in practice: holdout sessions by forecast multiplier thirds
        mult = np.exp(rows["full model"]["ph"] - Xh["log usual"])
        real = hold.ratio
        cut = pd.qcut(mult, 3, labels=["forecast small", "forecast normal", "forecast big"])
        t = pd.DataFrame({"forecast x usual": mult, "actual x usual": real, "bigger": real > 1}).groupby(cut, observed=True).agg(
            n=("bigger", "size"), forecast=("forecast x usual", "median"), actual_median=("actual x usual", "median"),
            share_bigger_than_usual=("bigger", "mean"))
        t["share_bigger_than_usual"] *= 100
        txt.append("\nHoldout, sessions split by forecast (x their usual range):\n" + t.round(2).to_string())

        # lookup: last two sessions' ratios in thirds (dev cut points) -> target ratio
        b1, b2 = names[0], names[1]
        cuts = {k: np.percentile(dev[f"r{k}"], [33.3, 66.7]) for k in (1, 2)}
        lab3 = lambda x, c: np.where(x < c[0], "below usual", np.where(x > c[1], "above usual", "around usual"))
        lk = []
        for part, gg in (("dev", dev), ("holdout", hold)):
            z = pd.DataFrame({b2: lab3(gg.r2, cuts[2]), b1: lab3(gg.r1, cuts[1]), "ratio": gg.ratio})
            a = z.groupby([b2, b1]).ratio.agg(n="size", median="median", bigger=lambda s: 100 * (s > 1).mean())
            a.columns = [f"{c} {part}" for c in a.columns]; lk.append(a)
        lk = pd.concat(lk, axis=1).reindex(pd.MultiIndex.from_product([["below usual", "around usual", "above usual"]] * 2,
                                                                      names=[b2, b1]))
        txt.append(f"\nLookup: {b2} and {b1} vs their usual (thirds of dev; cut points {b2} "
                   f"{cuts[2][0]:.2f}/{cuts[2][1]:.2f}, {b1} {cuts[1][0]:.2f}/{cuts[1][1]:.2f}) -> {target} range as a multiple of its usual:\n"
                   + lk.round(2).to_string())

        # per year holdout
        yr = pd.DataFrame({"y": yh, "full": rows["full model"]["ph"], "usual": rows["usual alone"]["ph"],
                           "year": hold.year})
        py = yr.groupby("year").apply(lambda s: pd.Series({
            "n": len(s), "MAE full %": np.median(np.abs(np.exp(s.y - s.full) - 1)) * 100,
            "MAE usual %": np.median(np.abs(np.exp(s.y - s.usual) - 1)) * 100,
            "in 80% band": ((s.y - s.full >= qf[10]) & (s.y - s.full <= qf[90])).mean() * 100}), include_groups=False)
        txt.append("\nHoldout by year:\n" + py.round(1).to_string())

        page["targets"].append({
            "name": target, "lags": names, "coef": {k: round(float(v), 4) for k, v in bfull.items()},
            "lo": dict(zip(bfull.index, np.round(lo, 4).tolist())), "hi": dict(zip(bfull.index, np.round(hi, 4).tolist())),
            "q": {str(k): round(float(v), 4) for k, v in qf.items()},
            "resid": np.round(np.percentile(yd - rows["full model"]["pd"], np.arange(1, 100)), 4).tolist(),
            "scores": {lab: {"dev": rows[lab]["dev"], "holdout": rows[lab]["holdout"]} for lab in rows},
            "by_forecast": t.reset_index().rename(columns={"index": "group"}).round(3).astype({"n": int}).to_dict("records"),
            "lookup": {"cuts": {b1: cuts[1].round(3).tolist(), b2: cuts[2].round(3).tolist()}, "a": b2, "b": b1,
                       "rows": lk.reset_index().round(3).replace({np.nan: None}).to_dict("records")},
        })
    last = d.groupby("name").tail(1).set_index("name")
    page["latest"] = {n: {"sess": str(last.loc[n, "sess"].date()), "usual": round(float(d[d.name == n].rng_pct.tail(20).median()), 3),
                          "atr_pct": round(float(last.loc[n, "atr_pct"]), 3)} for n in NAMES}
    (OUT / ("session_size_forecast" + ("" if SYM == "nq" else "_" + SYM) + ".txt")).write_text("\n".join(txt) + "\n")
    (OUT / ("session_size_forecast" + ("" if SYM == "nq" else "_" + SYM) + ".json")).write_text(json.dumps(page))
    print("\n".join(txt[1:]))


if __name__ == "__main__":
    main()
