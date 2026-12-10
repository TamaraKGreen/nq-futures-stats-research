"""Prior day's high / low: how often they are taken out, swept (taken and then reclaimed), when, and how many times.

    python3 research/pivots/pdhl_sweeps.py

Descriptive only. NQ / ES / GC, days as in conditional.py (usable futures days with a full RTH; roll and holiday days
and the day after them dropped). Two versions:

    day   the futures day 18:00-17:00 ET against the prior futures day's high / low (PDH / PDL)
    rth   today's RTH 09:30-16:00 against the prior day's RTH high / low

Per side (PDH; PDL is the mirror image), within the window:
    opened beyond   the window opened above PDH (left out of that side's other numbers: there is nothing to sweep)
    taken           a bar traded above PDH (high > PDH)
    episode         one trip above PDH: starts at the first bar trading above it, ends at the first 1-minute close
                    back below it (the same bar if it closes back below). A new episode needs price first to trade
                    back down at least BUFFER x the prior day's range below PDH, so chop around the level counts
                    once. An episode still open at the end of the window is "held".
                    Reset buffers: 0.25 (main: a separate visit), 0.10, 0.05 and 0 (every re-cross).
    swept           taken, and the first episode ended with a close back below PDH
    closed beyond   the window closed above PDH
    excursion       the furthest price got beyond PDH during an episode, in prior-day ranges
    duration        minutes from the episode's first bar to the close back below

Main buffer 0.25 x prior-day range: price must come back a quarter of the prior day's range inside before a new
trip counts. Smaller buffers mostly count chop around the level (NQ: about 5 trips per day at 0.05).

Writes results/pdhl_summary.csv, pdhl_timing.csv, pdhl_episodes.csv, pdhl_summary.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import ON_END, RTH_END, day_table  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, Market  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
BUFFERS = (0.25, 0.10, 0.05, 0.0)
MAIN = 0.25
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]
DAY_SESS = [("18-03 Asia", 0, 540), ("03-08 London", 540, 840), ("08-09:30", 840, 930), ("09:30-12", 930, 1080),
            ("12-16", 1080, 1320), ("16-17", 1320, 1440)]
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def nxt(mask):
    """next_index[i] = first j >= i with mask[j], else len(mask)."""
    n = len(mask)
    idx = np.where(mask, np.arange(n), n)
    return np.r_[np.minimum.accumulate(idx[::-1])[::-1], n]


def episodes(h, l, c, P, R, up, buf):
    """Trips beyond level P (above if up, below if not). Returns a list of (start, end or -1 if held, excursion)."""
    if up:
        beyond, back, reset = h > P, c < P, l <= P - buf * R
    else:
        beyond, back, reset = l < P, c > P, h >= P + buf * R
    nb, nk, nr = nxt(beyond), nxt(back), nxt(reset)
    n = len(h)
    out = []
    i = nb[0]
    while i < n:
        j = nk[i]
        seg = slice(i, (j if j < n else n - 1) + 1)
        exc = ((h[seg].max() - P) if up else (P - l[seg].min())) / R
        if j >= n:
            out.append((i, -1, exc))
            break
        out.append((i, j, exc))
        i = nb[max(nr[j], j + 1)]                        # the next trip starts after the close back
    return out


def rth_bounds(m, s, e):
    el = m.bar_el
    k = s + np.searchsorted(el[s:e], ON_END)
    r = s + np.searchsorted(el[s:e], RTH_END)
    return k, r


def build(sym):
    m = Market(sym)
    t = day_table(m)
    # prior day's RTH high / low, from the full day table (the prior day must be the previous row there)
    d = m.day
    rh = np.full(len(d), np.nan)
    rl = np.full(len(d), np.nan)
    for i, (s, e) in enumerate(zip(d.start.to_numpy(), d.end.to_numpy())):
        k, r = rth_bounds(m, s, e)
        if r - k >= 300 and k < e and m.bar_el[k] == ON_END:
            rh[i], rl[i] = m.h[k:r].max(), m.l[k:r].min()
    prev = pd.DataFrame({"prH": np.r_[np.nan, rh[:-1]], "prL": np.r_[np.nan, rl[:-1]]}, index=d.index)
    t = t.join(prev)
    rows, eps = [], []
    for date, row in t.iterrows():
        for win in ("day", "rth"):
            if win == "day":
                s, e = int(row.start), int(row.end)
                PH, PL = row.pH, row.pL
            else:
                s, e = int(row.rk), int(row.rr)
                PH, PL = row.prH, row.prL
            if not np.isfinite(PH) or PH <= PL:
                continue
            R = PH - PL
            h, l, c = m.h[s:e], m.l[s:e], m.c[s:e]
            o, cl = m.o[s], c[-1]
            el = m.bar_el[s:e]
            base = dict(symbol=sym, window=win, date=date, wd=WD[date.dayofweek],
                        open_pos=("above high" if o > PH else "below low" if o < PL else
                                  "upper half" if o >= (PH + PL) / 2 else "lower half"))
            sides = {}
            for side, P, up in (("PDH", PH, True), ("PDL", PL, False)):
                opened_beyond = o > P if up else o < P
                r = dict(base, side=side, opened_beyond=opened_beyond)
                if not opened_beyond:
                    for buf in BUFFERS:
                        ep = episodes(h, l, c, P, R, up, buf)
                        tag = f"_{int(buf * 100):02d}"
                        r["n_ep" + tag] = len(ep)
                        if buf == MAIN:
                            r["taken"] = len(ep) > 0
                            r["closed_beyond"] = (cl > P) if up else (cl < P)
                            r["swept"] = len(ep) > 0 and ep[0][1] >= 0
                            r["held_last"] = len(ep) > 0 and ep[-1][1] < 0
                            r["first_el"] = el[ep[0][0]] if ep else np.nan
                            r["first_bar"] = ep[0][0] if ep else np.nan
                            r["second_el"] = el[ep[1][0]] if len(ep) > 1 else np.nan
                            r["max_exc"] = max(x[2] for x in ep) if ep else np.nan
                            for q, (a, b, x) in enumerate(ep):
                                eps.append(dict(base, side=side, k=q + 1, of=len(ep), start_el=el[a],
                                                start_bar=a, held=b < 0, duration=(b - a + 1) if b >= 0 else np.nan,
                                                excursion=x))
                sides[side] = r
                rows.append(r)
            # both sides on the same day, and which came first
            a, b = sides["PDH"], sides["PDL"]
            both = (not a["opened_beyond"]) and (not b["opened_beyond"]) and a.get("taken") and b.get("taken")
            for r in (a, b):
                r["both_taken"] = bool(both)
                r["taken_first_of_two"] = bool(both) and r["first_bar"] == min(a["first_bar"], b["first_bar"])
    return pd.DataFrame(rows), pd.DataFrame(eps)


def summarise(g):
    g = g[~g.opened_beyond.astype(bool)].copy()
    for c in ("taken", "closed_beyond", "swept", "held_last", "both_taken", "taken_first_of_two"):
        g[c] = g[c].astype(float)
    tk = g[g.taken == 1]
    n = len(g)
    r = dict(days=n, taken=g.taken.mean(), swept=g.swept.mean(), closed_beyond=g.closed_beyond.mean(),
             swept_if_taken=tk.swept.mean(), closed_beyond_if_taken=tk.closed_beyond.mean(),
             taken_closed_back=((g.taken == 1) & (g.closed_beyond == 0)).mean(),
             both_taken=g.both_taken.mean(), first_of_two=tk[tk.both_taken == 1].taken_first_of_two.mean(),
             exc_med=tk.max_exc.median(), exc_p75=tk.max_exc.quantile(0.75))
    for tag in ("_25", "_10", "_05", "_00"):
        k = tk["n_ep" + tag]
        r[f"ep1{tag}"] = (k == 1).mean()
        r[f"ep2{tag}"] = (k == 2).mean()
        r[f"ep3p{tag}"] = (k >= 3).mean()
        r[f"ep_mean{tag}"] = k.mean()
    return pd.Series(r)


def clock(el, win):
    m = (1080 + int(round(el))) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def time_hist(el, win):
    el = np.asarray(el, float)
    el = el[np.isfinite(el)]
    r = dict(n=len(el))
    if not len(el):
        return r
    if win == "day":
        for name, a, b in DAY_SESS:
            r[name] = ((el >= a) & (el < b)).mean()
        for k, v in (("by_03:00", 540), ("by_09:30", 930), ("by_12:00", 1080)):
            r[k] = (el < v).mean()
    else:
        x = el - ON_END
        for q in range(13):
            m = 570 + 30 * q
            r[f"{m // 60:02d}:{m % 60:02d}"] = ((x >= 30 * q) & (x < 30 * q + 30)).mean()
        for k, v in (("by_10:00", 30), ("by_10:30", 60), ("by_12:00", 150), ("by_14:00", 270)):
            r[k] = (x < v).mean()
    r["median"] = clock(np.median(el), win)
    return r


def main():
    parts = [build(s) for s in SYMBOLS]
    D = pd.concat([p[0] for p in parts], ignore_index=True)
    E = pd.concat([p[1] for p in parts], ignore_index=True)
    S, T, P = [], [], []
    for per in ("all", "2023+"):
        d = D if per == "all" else D[D.date >= RECENT]
        e = E if per == "all" else E[E.date >= RECENT]
        for (sym, win, side), g in d.groupby(["symbol", "window", "side"]):
            ob = g.opened_beyond.mean()
            for key, vals in (("all", None), ("weekday", "wd"), ("open_pos", "open_pos")):
                groups = [("all", g)] if vals is None else list(g.groupby(vals))
                for val, gg in groups:
                    r = summarise(gg)
                    S.append(dict(symbol=sym, window=win, side=side, years=per, condition=key, value=val,
                                  opened_beyond=gg.opened_beyond.mean() if key != "all" else ob, **r.to_dict()))
            gt = g[g.taken.astype(float) == 1]
            T.append(dict(symbol=sym, window=win, side=side, years=per, which="first take",
                          **time_hist(gt.first_el, win)))
            T.append(dict(symbol=sym, window=win, side=side, years=per, which="second episode",
                          **time_hist(gt.second_el, win)))
            for val, gg in gt.groupby("open_pos"):
                T.append(dict(symbol=sym, window=win, side=side, years=per, which=f"first take | open {val}",
                              **time_hist(gg.first_el, win)))
        for (sym, win, side), g in e.groupby(["symbol", "window", "side"]):
            for k, gg in g.groupby(np.minimum(g.k, 3)):
                done = gg[~gg.held]
                P.append(dict(symbol=sym, window=win, side=side, years=per, episode=str(k) if k < 3 else "3+",
                              n=len(gg), held=gg.held.mean(),
                              duration_med=done.duration.median(), duration_p75=done.duration.quantile(0.75),
                              exc_med=gg.excursion.median(), exc_p75=gg.excursion.quantile(0.75),
                              swept_within_5m=(done.duration <= 5).sum() / len(gg),
                              swept_within_30m=(done.duration <= 30).sum() / len(gg)))
    S, T, P = pd.DataFrame(S), pd.DataFrame(T), pd.DataFrame(P)
    S.to_csv(RESULTS / "pdhl_summary.csv", index=False, float_format="%.4f")
    T.to_csv(RESULTS / "pdhl_timing.csv", index=False, float_format="%.4f")
    P.to_csv(RESULTS / "pdhl_episodes.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    for win in ("day", "rth"):
        q = S[(S.window == win) & (S.years == "all") & (S.condition == "all")].set_index(["symbol", "side"])
        pc = ["opened_beyond", "taken", "closed_beyond", "taken_closed_back", "closed_beyond_if_taken",
              "both_taken", "first_of_two", "ep1_25", "ep2_25", "ep3p_25", "ep1_05", "ep2_05", "ep3p_05"]
        s = q[["days"] + pc + ["ep_mean_25", "ep_mean_05", "exc_med"]].copy()
        s[pc] = (100 * s[pc]).round(1)
        say(f"\n=== {win}: PDH / PDL, all years")
        say(s.round(3).to_string())
        tq = T[(T.window == win) & (T.years == "all") & T.which.isin(["first take", "second episode"])]
        tq = tq.dropna(axis=1, how="all").set_index(["symbol", "side", "which"]).drop(columns=["window", "years"])
        num = [c for c in tq.columns if c not in ("n", "median")]
        tq[num] = (100 * tq[num]).round(1)
        say(tq.to_string())
        say(P[(P.window == win) & (P.years == "all")].round(3).to_string())
    (RESULTS / "pdhl_summary.txt").write_text("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
