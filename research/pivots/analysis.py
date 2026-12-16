"""Floor and Camarilla pivots, daily and weekly, NQ / ES / GC: summary tables from results/events.parquet.

    python3 research/pivots/events.py      # once (about a minute)
    python3 research/pivots/analysis.py

Writes research/pivots/results/:
    touch_hold.csv      touch and hold rate per level vs a level at the same distance from the open
    reaction.csv        what price does after the first touch, real pivots vs placebo grids vs chance
    reaction_pooled.csv the same pooled over levels
    timing_day.csv      when daily levels are first reached: hour of day, and odds of a touch later in the day
    timing_week.csv     when weekly levels are first reached: weekday, and odds of a touch later in the week
    camarilla.csv       the classic Camarilla plays (H3/L3 fade, H4/L4 breakout) by where the period opened
    confluence.csv      daily levels near a weekly level vs not
    summary.txt         the headline tables printed below

dev = periods to 2022-12-31, oot = 2023-01-01 to 2026-12-09. z-scores are binomial, per test; with this many
tests, |z| < 3 is noise, and only results that hold in dev AND oot count.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, SYMBOLS, Market  # noqa: E402

GRID = np.round(np.arange(0.01, 4.0001, 0.01), 2)
SPLITS = ("dev", "oot", "all")
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def baselines():
    """Placebo touch / hold rate by signed distance from the open (prior ranges), per symbol x kind x split."""
    base = {}
    for sym in SYMBOLS:
        m = Market(sym)
        for kind in ("day", "week"):
            t = m.periods(kind)
            O, H, L, C, R = (t[k].to_numpy() for k in ("O", "H", "L", "C", "pR"))
            g = np.concatenate([-GRID[::-1], GRID])
            x = O[:, None] + g[None, :] * R[:, None]
            up = g > 0
            touched = np.where(up, H[:, None] >= x, L[:, None] <= x)
            held = touched & np.where(up, C[:, None] < x, C[:, None] > x)
            for sp in SPLITS:
                mk = np.ones(len(t), bool) if sp == "all" else (t.split == sp).to_numpy()
                tt = touched[mk].mean(0)
                hh = held[mk].sum(0) / np.maximum(touched[mk].sum(0), 1)
                base[(sym, kind, sp)] = (g, tt, hh)
    return base


def expected(base, key, dist, which):
    g, tt, hh = base[key]
    y = tt if which == "touch" else hh
    d = np.clip(dist, g[0], g[-1])
    return np.interp(d, g, y)


def touch_hold(ev, base):
    real = ev[ev.grid == "real"]
    rows = []
    for sp in SPLITS:
        x = real if sp == "all" else real[real.split == sp]
        for (sym, kind, typ, lvl), g in x.groupby(["symbol", "kind", "type", "level"], observed=True):
            key = (sym, kind, sp)
            et = expected(base, key, g.dist.to_numpy(), "touch")
            tch = g.touched.to_numpy()
            n, nt = len(g), tch.sum()
            eh = expected(base, key, g.dist.to_numpy()[tch], "hold") if nt else np.array([np.nan])
            hold = g.hold.to_numpy()[tch].mean() if nt else np.nan
            rows.append(dict(symbol=sym, kind=kind, type=typ, level=lvl, split=sp, periods=n,
                             above_open=(g.side == "above").mean(), med_abs_dist=g.dist.abs().median(),
                             touch=tch.mean(), exp_touch=et.mean(), touch_excess=tch.mean() - et.mean(),
                             z_touch=(tch.mean() - et.mean()) / np.sqrt((et * (1 - et)).sum()) * n,
                             touches=nt, hold=hold, exp_hold=np.mean(eh), hold_excess=hold - np.mean(eh),
                             z_hold=(hold - np.mean(eh)) / np.sqrt(np.mean(eh) * (1 - np.mean(eh)) / max(nt, 1))))
    return pd.DataFrame(rows)


def rev_stats(g, col):
    r = g[col].to_numpy()
    res = r != 0
    return res.sum(), (r[res] == -1).mean() if res.any() else np.nan


DBINS = np.r_[np.arange(0, 1.01, 0.1), 1.25, 1.5, 2, 3, 1e9]
MIN_BUCKET = 50


def dbucket(g):
    return (g.side.astype(str) + "_" + pd.cut(g.dist.abs(), DBINS, labels=False).astype(str)).to_numpy()


def reaction(ev):
    """Per level: reversal share after the first touch, real vs placebo-grid touches at the SAME distance from the
    open (side x 0.1-prior-range buckets; far levels are only reached on trending periods, which favours
    continuation whatever the level), and vs a driftless random walk for the next-level race."""
    t = ev[ev.touched & (ev.type != "fib")].copy()
    t["b"] = dbucket(t)
    t["k10"] = np.where(t.race_k10 == 0, np.nan, (t.race_k10 == -1).astype(float))
    t["k25"] = np.where(t.race_k25 == 0, np.nan, (t.race_k25 == -1).astype(float))
    ok = (t.race_next != 0) & t.chance_rev.notna()
    t["nx"] = np.where(ok, (t.race_next == -1).astype(float) - t.chance_rev, np.nan)
    rows = []
    for sp in SPLITS:
        x = t if sp == "all" else t[t.split == sp]
        for (sym, kind, typ), g in x.groupby(["symbol", "kind", "type"], observed=True):
            pl = g[g.grid != "real"]
            pm = pl.groupby("b")[["k10", "k25", "nx"]].mean()
            pc = pl.groupby("b")[["k10", "k25", "nx"]].count()
            pm = pm.where(pc >= MIN_BUCKET)
            for lvl, e in g[g.grid == "real"].groupby("level", observed=True):
                row = dict(symbol=sym, kind=kind, type=typ, level=lvl, split=sp, touches=len(e),
                           med_abs_dist=e.dist.abs().median())
                exp = pm.reindex(e.b)
                cnt = pc.reindex(e.b)
                for c in ("k10", "k25"):
                    v = e[c].to_numpy()
                    ex = exp[c].to_numpy()
                    m = np.isfinite(v) & np.isfinite(ex)
                    n = m.sum()
                    if n:
                        r, pr = v[m].mean(), ex[m].mean()
                        # binomial error of the real share + sampling error of the bucket-matched placebo rate
                        bb = pd.Series(ex[m]).groupby(e.b.to_numpy()[m]).agg(["size", "first"])
                        nb = cnt[c].to_numpy()[m]
                        nb = pd.Series(nb).groupby(e.b.to_numpy()[m]).first()
                        var_p = ((bb["size"] / n) ** 2 * bb["first"] * (1 - bb["first"]) / nb).sum()
                        z = (r - pr) / np.sqrt(pr * (1 - pr) / n + var_p)
                    else:
                        r = pr = z = np.nan
                    row[f"race_{c}_n"], row[f"race_{c}_rev"], row[f"race_{c}_placebo"] = n, r, pr
                    row[f"race_{c}_z"] = z
                nx = e[np.isfinite(e.nx.to_numpy())]
                row["next_n"] = len(nx)
                row["next_rev"] = (nx.race_next == -1).mean() if len(nx) else np.nan
                row["next_chance"] = nx.chance_rev.mean() if len(nx) else np.nan
                row["next_excess"] = row["next_rev"] - row["next_chance"]
                pe = exp.nx.to_numpy()[np.isfinite(e.nx.to_numpy())]
                row["next_placebo_excess"] = np.nanmean(pe) if len(pe) else np.nan
                se = np.sqrt((nx.chance_rev * (1 - nx.chance_rev)).sum()) / len(nx) if len(nx) else np.nan
                row["next_z"] = (row["next_excess"] - row["next_placebo_excess"]) / se if len(nx) else np.nan
                row["next_unresolved"] = ((e.race_next == 0) & e.chance_rev.notna()).mean()
                rows.append(row)
    return pd.DataFrame(rows)


def reaction_pooled(ev):
    t = ev[ev.touched & (ev.type != "fib")]
    rows = []
    for sp in SPLITS:
        x = t if sp == "all" else t[t.split == sp]
        for (sym, kind, typ, grid), g in x.groupby(["symbol", "kind", "type", "grid"], observed=True):
            row = dict(symbol=sym, kind=kind, type=typ, grid=grid, split=sp, touches=len(g))
            for c in ("race_k10", "race_k25"):
                row[f"{c}_n"], row[f"{c}_rev"] = rev_stats(g, c)
            nx = g[(g.race_next != 0) & g.chance_rev.notna()]
            row["next_rev"], row["next_chance"] = (nx.race_next == -1).mean(), nx.chance_rev.mean()
            row["next_excess"] = row["next_rev"] - row["next_chance"]
            rows.append(row)
    return pd.DataFrame(rows)


DAY_SESS = {"18-03 Asia": (0, 540), "03-08 London": (540, 840), "08-09:30": (840, 930),
            "09:30-12": (930, 1080), "12-16": (1080, 1320), "16-17": (1320, 1380)}
DAY_CP = {"20:00": 120, "03:00": 540, "08:00": 840, "09:30": 930, "12:00": 1080, "14:00": 1200, "16:00": 1320}
WEEK_CP = {"Mon close": 1380, "Tue close": 2820, "Wed close": 4260, "Thu close": 5700}


def timing(ev, kind):
    t = ev[(ev.kind == kind) & ((ev.grid == "real") | (ev.type == "fib"))]
    rows = []
    for (sym, typ, lvl), g in t.groupby(["symbol", "type", "level"], observed=True):
        tch = g[g.touched]
        row = dict(symbol=sym, type=typ, level=lvl, periods=len(g), touch=g.touched.mean())
        if kind == "day":
            h = tch.touch_hour.value_counts(normalize=True)
            for hr in list(range(18, 24)) + list(range(0, 17)):
                row[f"h{hr:02d}"] = h.get(hr, 0.0)
            for name, (a, b) in DAY_SESS.items():
                row[name] = ((tch.t_el >= a) & (tch.t_el < b)).mean()
            cps = DAY_CP
        else:
            w = tch.touch_wd.value_counts(normalize=True)
            for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
                row[d] = w.get(i, 0.0)
            cps = WEEK_CP
        el = g.t_el.to_numpy()
        for name, cp in cps.items():
            by = np.nan_to_num(el, nan=1e9) < cp
            row[f"by {name}"] = by.mean()
            rest = ~by
            row[f"after {name} | untouched"] = (np.isfinite(el) & rest).sum() / max(rest.sum(), 1)
        rows.append(row)
    return pd.DataFrame(rows)


def camarilla(ev):
    """Classic plays, real Camarilla levels. Open zone from the period open vs that period's H3 / L3 / H4 / L4."""
    c = ev[(ev.type == "camarilla") & (ev.grid == "real")]
    d = c.pivot_table(index=["symbol", "kind", "date"], columns="level", values="dist", observed=True)
    zone = np.select([(d.H3 > 0) & (d.L3 < 0), (d.H4 > 0) & (d.H3 <= 0), (d.L4 < 0) & (d.L3 >= 0)],
                     ["inside L3-H3", "between H3-H4", "between L4-L3"], "outside H4/L4")
    zone = pd.Series(zone, index=d.index, name="open_zone")
    c = c.join(zone, on=["symbol", "kind", "date"])
    rows = []
    plays = {"H3 fade": ("H3", -1), "L3 fade": ("L3", -1), "H4 breakout": ("H4", 1), "L4 breakout": ("L4", 1)}
    for sp in SPLITS:
        x = c if sp == "all" else c[c.split == sp]
        for (sym, kind), g in x.groupby(["symbol", "kind"], observed=True):
            for play, (lvl, want) in plays.items():
                for oz in ("inside L3-H3", "any"):
                    e = g[(g.level == lvl) & g.touched]
                    if oz != "any":
                        e = e[e.open_zone == oz]
                    nx = e[(e.race_next != 0)]
                    win = (nx.race_next == want).mean() if len(nx) else np.nan
                    chance = (nx.chance_rev if want == -1 else 1 - nx.chance_rev).mean()
                    k = e[e.race_k25 != 0]
                    rows.append(dict(symbol=sym, kind=kind, split=sp, play=play, open_zone=oz,
                                     periods=g.date.nunique(), touches=len(e), resolved=len(nx),
                                     win=win, chance=chance, excess=win - chance,
                                     z=(win - chance) / np.sqrt(chance * (1 - chance) / max(len(nx), 1)),
                                     k25_win=(k.race_k25 == want).mean() if len(k) else np.nan,
                                     close_beyond=1 - e.hold.mean() if len(e) else np.nan))
    zs = zone.groupby(level=["symbol", "kind"]).value_counts(normalize=True).rename("share").reset_index()
    return pd.DataFrame(rows), zs


def confluence(ev):
    t = ev[(ev.kind == "day") & ev.touched & (ev.type != "fib") & ev.near_week.notna()]
    t = t.assign(conf=np.where(t.near_week <= 0.10, "near weekly level", "not near"),
                 real=np.where(t.grid == "real", "real", "placebo"))
    rows = []
    for (sym, typ, real, conf), g in t.groupby(["symbol", "type", "real", "conf"], observed=True):
        n, r = rev_stats(g, "race_k10")
        n2, r2 = rev_stats(g, "race_k25")
        rows.append(dict(symbol=sym, type=typ, grid=real, confluence=conf, touches=len(g),
                         k10_n=n, k10_rev=r, k25_n=n2, k25_rev=r2, hold=g.hold.mean()))
    return pd.DataFrame(rows)


def main():
    ev = pd.read_parquet(RESULTS / "events.parquet")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    pd.set_option("display.max_columns", 40)
    base = baselines()

    th = touch_hold(ev, base)
    th.to_csv(RESULTS / "touch_hold.csv", index=False, float_format="%.4f")
    rc = reaction(ev)
    rc.to_csv(RESULTS / "reaction.csv", index=False, float_format="%.4f")
    rp = reaction_pooled(ev)
    rp.to_csv(RESULTS / "reaction_pooled.csv", index=False, float_format="%.4f")
    td, tw = timing(ev, "day"), timing(ev, "week")
    td.to_csv(RESULTS / "timing_day.csv", index=False, float_format="%.4f")
    tw.to_csv(RESULTS / "timing_week.csv", index=False, float_format="%.4f")
    cam, zones = camarilla(ev)
    cam.to_csv(RESULTS / "camarilla.csv", index=False, float_format="%.4f")
    cf = confluence(ev)
    cf.to_csv(RESULTS / "confluence.csv", index=False, float_format="%.4f")

    say("=== 1. Reaction after the first touch, pooled over levels (all periods)")
    say("    k10 / k25: share that moved 0.10 / 0.25 prior ranges back toward the open before the same distance through")
    say("    next: share that reached the next level back before the next level out; excess = minus a random walk")
    a = rp[rp.split == "all"].pivot_table(index=["kind", "symbol", "type"], columns="grid",
                                          values=["race_k10_rev", "next_excess"], observed=True)
    say(a.round(3).to_string())

    say("\n=== 2. Per level: reversal (k10) vs placebo touches at the same distance; next-level excess over chance")
    say("    vs the placebo's excess at the same distance (next_z); dev and oot")
    r = rc[rc.split != "all"].pivot_table(index=["kind", "symbol", "type", "level"], columns="split",
                                          values=["touches", "race_k10_rev", "race_k10_placebo", "race_k10_z",
                                                  "next_excess", "next_placebo_excess", "next_z"], observed=True)
    say(r.round(3).to_string())
    flag = rc[rc.split != "all"].pivot_table(index=["kind", "symbol", "type", "level"], columns="split",
                                             values=["race_k10_z", "race_k25_z", "next_z"], observed=True)
    both = pd.concat({c: (flag[(c, "dev")].abs() >= 2) & (flag[(c, "oot")].abs() >= 2) &
                      (np.sign(flag[(c, "dev")]) == np.sign(flag[(c, "oot")]))
                      for c in ("race_k10_z", "race_k25_z", "next_z")}, axis=1)
    say("\n    levels with |z| >= 2 in BOTH dev and oot, same sign:")
    hit = both[both.any(axis=1)]
    say(flag.loc[hit.index].round(2).to_string() if len(hit) else "    none")

    say("\n=== 3. Touch and hold vs a level at the same distance from the open (all periods)")
    t = th[th.split == "all"].set_index(["kind", "symbol", "type", "level"])[
        ["periods", "med_abs_dist", "touch", "exp_touch", "touch_excess", "z_touch", "hold", "exp_hold",
         "hold_excess", "z_hold"]]
    say(t.round(3).to_string())
    say("\n    |z| >= 3 in both dev and oot (touch or hold excess):")
    f = th[th.split != "all"].pivot_table(index=["kind", "symbol", "type", "level"], columns="split",
                                          values=["touch_excess", "z_touch", "hold_excess", "z_hold"], observed=True)
    keep = ((f[("z_touch", "dev")].abs() >= 3) & (f[("z_touch", "oot")].abs() >= 3)) | \
           ((f[("z_hold", "dev")].abs() >= 3) & (f[("z_hold", "oot")].abs() >= 3))
    say(f[keep].round(3).to_string() if keep.any() else "    none")

    say("\n=== 4. Daily levels: when they are first reached (share of first touches by session, ET) and odds later")
    x = td.copy()
    sess = list(DAY_SESS)
    cols = ["periods", "touch"] + list(sess) + ["after 09:30 | untouched", "after 12:00 | untouched"]
    say(x.set_index(["symbol", "type", "level"])[cols].round(3).to_string())

    say("\n=== 5. Weekly levels: weekday of the first touch, and odds later in the week if not yet touched")
    cols = ["periods", "touch", "Mon", "Tue", "Wed", "Thu", "Fri", "by Mon close", "after Mon close | untouched",
            "after Wed close | untouched"]
    say(tw.set_index(["symbol", "type", "level"])[cols].round(3).to_string())

    say("\n=== 6. Camarilla plays (all periods, real levels; win = target before stop; chance = random walk)")
    say("    H3/L3 fade: back to H2/L2 before H4/L4. H4/L4 breakout: on to H5/L5 before back to H3/L3.")
    c6 = cam[(cam.split != "all")].pivot_table(index=["kind", "symbol", "play", "open_zone"], columns="split",
                                               values=["resolved", "win", "chance", "excess", "z"], observed=True)
    say(c6.round(3).to_string())
    say("\n    where the period opens vs Camarilla levels:")
    say(zones.pivot_table(index=["kind", "symbol"], columns="open_zone", values="share").round(3).to_string())

    say("\n=== 7. Daily levels within 0.10 prior-day ranges of a weekly floor / Camarilla level")
    say(cf.pivot_table(index=["symbol", "type", "confluence"], columns="grid",
                       values=["k10_rev", "k25_rev", "k10_n"]).round(3).to_string())
    (RESULTS / "summary.txt").write_text("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
