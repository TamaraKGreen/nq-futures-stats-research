"""Is VIX "stretched"? Spring / decomposition measures vs the usual z-score.

    python "Vix and Volatility study/vol_signals/spring.py"

Every feature on day t uses index closes up to t only (rolling windows, no full-sample fits). Outcomes are measured
from the futures close on day t, as in study.py. dev = through 2022, oot = 2023 on; thresholds are percentiles fitted
on dev and applied unchanged to oot.

Measures (x = log VIX):
  z30        baseline: (VIX - 30d mean) / 30d std, the usual "stretch"
  zlog_mad   robust: (x - 252d median) / 252d MAD
  ou_disp    Ornstein-Uhlenbeck (damped spring): rolling 252d regression dx_t = a + b x_{t-1}; kappa = -b,
             equilibrium theta = -a/b, displacement = (x - theta) / stationary sd (sigma / sqrt(2 kappa))
  half_life  ln 2 / kappa, days
  energy     potential + kinetic: 0.5 * ou_disp^2 + 0.5 * (3d velocity / sd of daily dx)^2
  recoil     event: stretched (ou_disp >= dev 90th pct) and the 3-day velocity turns negative (5d cooldown)
  spring     log(VIX / VIX3M): stretch against a slow equilibrium (VIX3M)
  eq_shift   log VIX3M - its 252d median: has the equilibrium itself moved?
  coil       VIX in its bottom 20% of the past year AND 20d vol of dx in its bottom 20%; coil_days = run length
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def spearmanr(a, b):
    """Rank correlation (pandas only)."""
    class R:
        pass
    r = R()
    r.statistic = pd.Series(np.asarray(a)).rank().corr(pd.Series(np.asarray(b)).rank())
    return r

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY))
from vol_signals.signals import load_closes  # noqa: E402
from vol_signals.study import forward_table, boot_ci, period_of, DEV_END  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
H = (5, 10, 20)


def rolling_ou(x, w=252):
    """Rolling OLS of dx_t on x_{t-1} over the last w days (inclusive of t)."""
    dx = x.diff()
    xl = x.shift(1)
    mx, my = xl.rolling(w).mean(), dx.rolling(w).mean()
    cov = (xl * dx).rolling(w).mean() - mx * my
    var = (xl * xl).rolling(w).mean() - mx * mx
    b = cov / var
    a = my - b * mx
    resid_var = (dx * dx).rolling(w).mean() - my * my - b * b * var
    kappa = -b
    theta = -a / b
    sigma = np.sqrt(resid_var.clip(lower=1e-12))
    return kappa, theta, sigma


def features():
    c = load_closes()
    f = pd.DataFrame(index=c.index)
    x = np.log(c.VIX)
    f["VIX"] = c.VIX
    f["z30"] = (c.VIX - c.VIX.rolling(30).mean()) / c.VIX.rolling(30).std()
    med = x.rolling(252).median()
    mad = (x - med).abs().rolling(252).median()
    f["zlog_mad"] = (x - med) / (1.4826 * mad)
    kappa, theta, sigma = rolling_ou(x)
    ok = kappa > 0.002
    sd_eq = sigma / np.sqrt(2 * kappa)
    f["kappa"] = kappa.where(ok)
    f["half_life"] = (np.log(2) / kappa).where(ok)
    f["ou_disp"] = ((x - theta) / sd_eq).where(ok)
    dx = x.diff()
    vel = (x - x.shift(3)) / 3
    f["vel3"] = vel
    f["kinetic"] = 0.5 * (vel / dx.rolling(252).std()) ** 2
    f["energy"] = 0.5 * f.ou_disp ** 2 + f.kinetic
    f["spring"] = np.log(c.VIX / c.VIX3M)
    x3 = np.log(c.VIX3M)
    f["eq_shift"] = x3 - x3.rolling(252).median()
    vix_pct = c.VIX.rolling(253).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
    vov = dx.rolling(20).std()
    vov_pct = vov.rolling(253).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
    f["coil"] = ((vix_pct <= 0.2) & (vov_pct <= 0.2)).where(vix_pct.notna() & vov_pct.notna())
    run = f.coil.fillna(False).astype(int)
    f["coil_days"] = run.groupby((run == 0).cumsum()).cumsum()
    # VIX outcomes (from today's index close)
    for k in H:
        f[f"vix_chg{k}"] = x.shift(-k) - x
    return f


def outcome_table():
    fut = pd.read_parquet(STUDY / "vol_signals" / "daily_futures.parquet")
    fw = forward_table(fut)
    out = []
    for sym, g in fw.groupby("symbol"):
        g = g.copy()
        d = fut[fut.symbol == sym].set_index("date").sort_index()
        rng = (d.high - d.low) / d.close
        g["rng_fwd5"] = pd.concat([rng.shift(-j) for j in range(1, 6)], axis=1).mean(axis=1).reindex(g.index)
        g["rng_fwd20"] = pd.concat([rng.shift(-j) for j in range(1, 21)], axis=1).mean(axis=1).reindex(g.index)
        g["rng_past20"] = rng.rolling(20).mean().reindex(g.index)
        g["rng_expand20"] = np.log(g.rng_fwd20 / g.rng_past20)
        out.append(g)
    return pd.concat(out)


def corr_table(f, fw):
    """Spearman correlation of each measure with future VIX change, futures return and range expansion."""
    rows = []
    meas = ["z30", "zlog_mad", "ou_disp", "energy", "spring", "eq_shift"]
    for m in meas:
        for per in ("dev", "oot"):
            ff = f[period_of(f.index) == per]
            for k in H:
                a = ff[[m, f"vix_chg{k}"]].dropna()
                rho = spearmanr(a[m], a[f"vix_chg{k}"]).statistic if len(a) > 30 else np.nan
                rows.append(dict(measure=m, period=per, target=f"VIX change {k}d", symbol="", rho=rho, n=len(a)))
            for sym, g in fw.groupby("symbol"):
                g = g[period_of(g.index) == per].join(f[[m]], how="inner")
                for tgt in ("ret5", "ret20", "rng_fwd5", "rng_expand20"):
                    a = g[[m, tgt]].dropna()
                    rho = spearmanr(a[m], a[tgt]).statistic if len(a) > 30 else np.nan
                    rows.append(dict(measure=m, period=per, target=tgt, symbol=sym, rho=rho, n=len(a)))
    return pd.DataFrame(rows)


def extremes(f, fw, q=0.95):
    """Days in the top 5% of each measure (cut-off fitted on dev): future VIX change and futures excess returns."""
    rows = []
    meas = ["z30", "zlog_mad", "ou_disp", "energy", "spring"]
    for m in meas:
        cut = f.loc[f.index <= DEV_END, m].dropna().quantile(q)
        on = f[m] >= cut
        pmask = pd.Series(period_of(f.index), index=f.index)
        for per in ("dev", "oot", "all"):
            inper = (pmask == per) if per != "all" else pd.Series(True, index=f.index)
            sel = on & inper
            base = f[m].notna() & inper
            for k in H:
                x = f.loc[sel, f"vix_chg{k}"].dropna()
                rows.append(dict(measure=m, cut=cut, period=per, what=f"VIX change {k}d", symbol="", n=len(x),
                                 mean=x.mean(), pct_down=(x < 0).mean(), base=f.loc[base, f"vix_chg{k}"].mean()))
            for sym, g in fw.groupby("symbol"):
                gi = g[g.index.isin(f.index[base])]
                ge = g[g.index.isin(f.index[sel])]
                for k in H:
                    x = ge[f"ret{k}"].dropna()
                    b = gi[f"ret{k}"].dropna().mean()
                    lo, hi = boot_ci((x - b).to_numpy())
                    rows.append(dict(measure=m, cut=cut, period=per, what=f"ret{k}", symbol=sym, n=len(x), mean=x.mean(),
                                     excess=x.mean() - b, ci5=lo, ci95=hi, pct_up=(x > 0).mean()))
    return pd.DataFrame(rows)


def event_dates(cond, cooldown=5):
    x = cond.fillna(False).astype(bool)
    prior = (~x).astype(int).rolling(cooldown).min().shift(1) == 1
    return x.index[x & prior]


def events(f, fw):
    """Event signals: recoil (vs a z-score spike baseline), spring vs moved-equilibrium spikes, coil."""
    cut_ou = f.loc[f.index <= DEV_END, "ou_disp"].dropna().quantile(0.90)
    cut_z = f.loc[f.index <= DEV_END, "z30"].dropna().quantile(0.90)
    stretched = f.ou_disp >= cut_ou
    turning = (f.vel3 < 0) & (f.vel3.shift(1) >= 0)
    sp_hi = f.loc[f.index <= DEV_END, "spring"].quantile(0.90)
    eq_hi = f.loc[f.index <= DEV_END, "eq_shift"].quantile(0.75)
    spike = f.spring >= sp_hi
    defs = {
        "z30 >= dev 90th pct (baseline spike)": event_dates(f.z30 >= cut_z),
        "z30 spike then 3d velocity turns down": event_dates((f.z30 >= cut_z) & turning),
        "OU stretched (dev 90th pct)": event_dates(stretched),
        "RECOIL: OU stretched + 3d velocity turns down": event_dates(stretched & turning),
        "Spring spike, equilibrium NOT moved": event_dates(spike & (f.eq_shift < eq_hi)),
        "Spring spike, equilibrium moved": event_dates(spike & (f.eq_shift >= eq_hi)),
        "Coil: 10+ days compressed": event_dates(f.coil_days == 10, cooldown=1),
    }
    rows = []
    for name, ev in defs.items():
        for per in ("dev", "oot", "all"):
            evp = ev if per == "all" else ev[period_of(ev) == per]
            for k in H:
                x = f.loc[f.index.isin(evp), f"vix_chg{k}"].dropna()
                rows.append(dict(event=name, period=per, what=f"VIX change {k}d", symbol="", n=len(x), mean=x.mean(),
                                 pct_down=(x < 0).mean()))
            for sym, g in fw.groupby("symbol"):
                gp = g if per == "all" else g[period_of(g.index) == per]
                gp = gp[gp.index >= pd.Timestamp("2010-06-07")]
                e = gp[gp.index.isin(evp)]
                for k in H:
                    x = e[f"ret{k}"].dropna()
                    b = gp[f"ret{k}"].dropna().mean()
                    lo, hi = boot_ci((x - b).to_numpy())
                    rows.append(dict(event=name, period=per, what=f"ret{k}", symbol=sym, n=len(x), mean=x.mean(),
                                     excess=x.mean() - b, ci5=lo, ci95=hi, pct_up=(x > 0).mean()))
                for tgt in ("rng_expand20",):
                    x = e[tgt].dropna()
                    rows.append(dict(event=name, period=per, what=tgt, symbol=sym, n=len(x), mean=x.mean(),
                                     base=gp[tgt].mean()))
    return pd.DataFrame(rows)


def half_life_check(f):
    """Does the fitted half-life predict how fast a stretch actually decays? (stretched days only)"""
    # predicted vs realised fraction of the log-gap to equilibrium closed after k days
    out = []
    x = np.log(f.VIX)
    kappa, theta, sigma = rolling_ou(x)
    gap = x - theta
    for k in H:
        realised = 1 - (x.shift(-k) - theta) / gap
        predicted = 1 - np.exp(-kappa * k)
        m = (f.ou_disp >= 1.5) & kappa.gt(0.002)
        for per in ("dev", "oot"):
            mm = m & (period_of(f.index) == per)
            a = pd.DataFrame({"pred": predicted[mm], "real": realised[mm]}).replace([np.inf, -np.inf], np.nan).dropna()
            rho = spearmanr(a.pred, a.real).statistic if len(a) > 30 else np.nan
            out.append(dict(horizon=k, period=per, n=len(a), predicted_median=a.pred.median(), realised_median=a.real.median(),
                            rho=rho, median_half_life=(np.log(2) / kappa[mm]).median()))
    return pd.DataFrame(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = features()
    fw = outcome_table()
    fw = fw[fw.index.isin(f.index)]
    for name, df in (("spring_corr", corr_table(f, fw)), ("spring_extremes", extremes(f, fw)),
                     ("spring_events", events(f, fw)), ("spring_halflife", half_life_check(f))):
        df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.5f")
        print(f"wrote results/{name}.csv ({len(df)} rows)")
    f.to_csv(OUT / "spring_features.csv", float_format="%.5f")


if __name__ == "__main__":
    main()
