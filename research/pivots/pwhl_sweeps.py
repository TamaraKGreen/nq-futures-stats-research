"""Prior week's high / low: how often they are taken, whether the week closes beyond, when, and how many times.

    python3 research/pivots/pwhl_sweeps.py

Descriptive only. The weekly version of pdhl_sweeps.py: the futures week (Sunday 18:00 - Friday 17:00 ET) against the
prior futures week's high / low (PWH / PWL). Roll weeks and the week after them are dropped, and so is the unfinished
last week. Same definitions: taken = a bar trades beyond the level; a visit starts at the first bar beyond it and ends
at the first 1-minute close back inside; a new visit needs price to come back 0.25 x the prior week's range first
(0.10 also in the CSV). Weeks that open beyond the level are left out of that side's numbers.

Overnight = 18:00-09:30, RTH = 09:30-16:00, 16-17 = 16:00-17:00, on every day of the week.

Writes results/pwhl_summary.csv, pwhl_when.csv, pwhl_visits.csv, pwhl_summary.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, SYMBOLS, Market  # noqa: E402
from research.pivots.pdhl_sweeps import DAY_SESS, WD, episodes, sess_of  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")


def build(sym):
    m = Market(sym)
    rows, eps = [], []
    for date, w in m.periods("week").iterrows():
        s, e = int(w.start), int(w.end)
        h, l, c, el, wd = m.h[s:e], m.l[s:e], m.c[s:e], m.bar_el[s:e], m.bar_wd[s:e]
        o, R, pair = m.o[s], w.pR, []
        for side, P, up in (("PWH", w.pH, True), ("PWL", w.pL, False)):
            ob = o > P if up else o < P
            r = dict(symbol=sym, date=date, side=side, opened_beyond=ob,
                     open_half="upper half" if o >= (w.pH + w.pL) / 2 else "lower half")
            ep = [] if ob else episodes(h, l, c, P, R, up, 0.25)
            r.update(taken=len(ep) > 0, visits=len(ep),
                     visits10=0 if ob else len(episodes(h, l, c, P, R, up, 0.10)),
                     closed_beyond=(c[-1] > P) if up else (c[-1] < P))
            if ep:
                a = ep[0][0]
                b = (h > P) if up else (l < P)
                r.update(first=a, first_wd=int(wd[a]), first_el=int(el[a]), first_sess=sess_of(el[a]),
                         days_beyond=len(np.unique(wd[b])), max_exc=max(x[2] for x in ep))
                d1 = wd == wd[a]
                cl = c[d1][-1]                                   # close of the day it was first taken
                r["day1_beyond"] = cl > P if up else cl < P
                later = wd > wd[a]
                r["later_days"] = bool(later.any())
                # the next day trades at the level again
                nx = wd == wd[a] + 1
                r["next_day_hit"] = float(h[nx].max() >= P >= l[nx].min()) if nx.any() else np.nan
                for q, (a, b2, x) in enumerate(ep):
                    eps.append(dict(symbol=sym, date=date, side=side, k=q + 1, sess=sess_of(el[a]), held=b2 < 0,
                                    minutes=(b2 - a + 1) if b2 >= 0 else np.nan, exc=x))
            pair.append(r)
        both = pair[0]["taken"] and pair[1]["taken"]
        for r in pair:
            r["both"] = both
            r["first_of_two"] = both and r["first"] == min(p["first"] for p in pair)
        rows += pair
    return pd.DataFrame(rows), pd.DataFrame(eps)


def summary(g):
    g = g[~g.opened_beyond.astype(bool)]
    t = g[g.taken.astype(bool)]
    f = lambda x: x.astype(float).mean()  # noqa: E731
    cb = lambda x: f(x.closed_beyond)  # noqa: E731
    d = t.day1_beyond.astype(float)
    return dict(weeks=len(g), n_taken=len(t), taken=f(g.taken), closed_beyond=cb(g), closed_beyond_if_taken=cb(t),
                taken_closed_back=(g.taken.astype(bool) & ~g.closed_beyond.astype(bool)).mean(),
                both=f(g.both), first_of_two=f(t[t.both.astype(bool)].first_of_two),
                v1=(t.visits == 1).mean(), v2=(t.visits == 2).mean(), v3=(t.visits >= 3).mean(),
                visits_mean=t.visits.mean(), visits10_mean=t.visits10.mean(),
                days_beyond=t.days_beyond.mean(), next_day_hit=t.next_day_hit.mean(),
                day1_beyond=d.mean(), week_beyond_if_day1_beyond=cb(t[(d == 1) & t.later_days.astype(bool)]),
                week_beyond_if_day1_back=cb(t[(d == 0) & t.later_days.astype(bool)]),
                exc_med=t.max_exc.median(), exc_p75=t.max_exc.quantile(0.75))


def when(g):
    t = g[g.taken.astype(bool)]
    r = dict(n=len(t))
    for i, d in enumerate(WD):
        r[d] = (t.first_wd == i).mean()
        r["by_" + d] = (t.first_wd <= i).mean()
        q = t[t.first_wd == i]
        r["week_beyond_first_" + d] = q.closed_beyond.astype(float).mean() if len(q) >= 20 else np.nan
        # not taken by the end of this day -> taken later in the week
        n = g[~g.opened_beyond.astype(bool)]
        left = n[~(n.first_wd <= i)]
        r["later_if_not_by_" + d] = left.taken.astype(float).mean() if i < 4 else np.nan
    for s in ("overnight", "RTH", "16-17"):
        r[s] = (t.first_sess == s).mean()
    for name, a, b in DAY_SESS:
        r[name] = ((t.first_el >= a) & (t.first_el < b)).mean()
    return r


def main():
    P = [build(s) for s in SYMBOLS]
    D, E = (pd.concat([p[i] for p in P], ignore_index=True) for i in (0, 1))
    S, W, V = [], [], []
    for yr in ("all", "2023+"):
        d, e = (x if yr == "all" else x[x.date >= RECENT] for x in (D, E))
        for (sym, side), g in d.groupby(["symbol", "side"]):
            k = dict(symbol=sym, side=side, years=yr)
            S.append(dict(k, open="all", opened_beyond=g.opened_beyond.astype(float).mean(), **summary(g)))
            for v, gg in g.groupby("open_half"):
                S.append(dict(k, open=v, **summary(gg)))
            W.append(dict(k, **when(g)))
        for (sym, side, ses), g in e.groupby(["symbol", "side", "sess"]):
            V.append(dict(symbol=sym, side=side, years=yr, starts=ses, n=len(g), within5=(g.minutes <= 5).mean(),
                          within30=(g.minutes <= 30).mean(), held=g.held.mean(), min_med=g.minutes.median(),
                          min_p75=g.minutes.quantile(0.75), exc_med=g.exc.median(), exc_p75=g.exc.quantile(0.75)))
    out = []
    pd.set_option("display.width", 250)
    for name, x in (("summary", S), ("when", W), ("visits", V)):
        x = pd.DataFrame(x)
        x.to_csv(RESULTS / f"pwhl_{name}.csv", index=False, float_format="%.4f")
        out.append(f"=== {name}\n" + x[x.years == "all"].round(3).T.to_string())
    (RESULTS / "pwhl_summary.txt").write_text("\n\n".join(out) + "\n")
    print("\n\n".join(out))


if __name__ == "__main__":
    main()
