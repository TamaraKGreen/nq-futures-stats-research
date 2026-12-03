"""
Session timing: which extreme forms first, in which quarter, and nqstats' Noon Curve and IB Breaks applied to each
session (Asia 19:00-02:00, London 02:00-08:00, NY AM 08:00-12:00, NY PM 12:00-17:00). NQ.

    python3 research/stats/session_timing.py

Reference rows: "NY 08-16" (nqstats Noon Curve window) and "RTH 09:30-16" with the 09:30-10:30 IB (nqstats IB Breaks),
to check the replication against nqstats' published numbers (2016-2025).

Per session (minute = minutes since the session start, bars stamped at their open):
  order / quarters  minute of the first bar at the session high and at the session low; quarter = which quarter of the
                    session's minutes. Sessions where both extremes are in the same bar are dropped from order stats.
  Noon Curve        split the session at its halfway minute: high and low in opposite halves / both first / both
                    second. Q2 signal at the halfway point: Q2 broke the Q1 high only / low only / both / neither.
                    nqstats' outcome (AM low + PM high, among opposite-half sessions) is only known at the close; the
                    known-at-halfway outcome is P(second half makes a new session high / new low).
  IB                first 60 minutes of the session (first 30 minutes as a check); kept only if the first bar after
                    the IB opens inside it (nqstats filter). Break = trades beyond the IB high / low by >= 1 tick, by
                    the session's halfway point and by its end. Conditions: IB close vs IB mid; which IB extreme was
                    printed last; both.
Benchmark "RW": a random walk with NO direction or memory but with the session's real intraday volatility pattern
  (each minute's share of the session's variance, from dev data), 4 sub-steps per minute so bars have highs and lows,
  20,000 paths per session, run through exactly the same rules. A real stat matters only by how far it beats RW:
  many of these patterns (extremes at the start and end, close-above-mid -> high breaks) appear in a random walk too.
Periods: dev to 2022-12-31 and holdout 2023-01-01 -> 2025-07-09. The repo's OOT window is not used.
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import warnings
warnings.filterwarnings('ignore', category=RuntimeWarning)
import pandas as pd
from research.scripts.build_15y import load_15y

OUT = ROOT / "research" / "output"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 40)
DEV_END, HOLD_END = pd.Timestamp("2022-12-31"), pd.Timestamp("2025-07-09")
SESSIONS = [("Asia", 1140, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020),
            ("NY 08-16", 480, 960), ("RTH 09:30-16", 570, 960)]
MAIN = ["Asia", "London", "NY AM", "NY PM"]
TICK = 0.25
N_SIM, SUB = 20000, 4
RNG = np.random.default_rng(17)


# ------------------------------------------------------------------------------------------------- data
def session_arrays(df, name, a, b, include_oot=False):
    """Minute arrays (n_sessions x length) of open/high/low/close, NaN where no bar. OOT sessions only if asked."""
    naive = df.ts.dt.tz_localize(None)
    mod = (naive.dt.hour * 60 + naive.dt.minute).to_numpy()
    m = ((mod >= a) | (mod < b)) if a > b else ((mod >= a) & (mod < b))
    L = (1440 - a + b) if a > b else (b - a)
    d = df[m]
    el = (mod[m] - a) % 1440
    sess = pd.to_datetime(d.sess.to_numpy())
    ids, uniq = pd.factorize(sess, sort=True)
    arr = {k: np.full((len(uniq), L), np.nan) for k in "ohlc"}
    for k, col in zip("ohlc", ["open", "high", "low", "close"]):
        arr[k][ids, el] = d[col].to_numpy()
    cov = (~np.isnan(arr["c"])).mean(1)
    keep = (cov >= 0.4) & ((uniq <= HOLD_END) | include_oot)
    per = np.where(uniq <= DEV_END, "dev", np.where(uniq <= HOLD_END, "holdout", "oot"))
    return {k: v[keep] for k, v in arr.items()}, pd.DataFrame({"sess": uniq[keep], "period": per[keep]})


def var_profile(arr, meta):
    """Each minute's share of the session's variance (dev), from minute close-to-close changes."""
    c = arr["c"][meta.period.to_numpy() == "dev"]
    c = pd.DataFrame(c).ffill(axis=1).to_numpy()
    r = np.diff(c, axis=1, prepend=np.nan)
    r[:, 0] = c[:, 0] - arr["o"][meta.period.to_numpy() == "dev"][:, 0]
    r2 = r ** 2
    w = r2 / np.nansum(r2, axis=1, keepdims=True)
    p = np.nanmean(w, axis=0)
    return p / p.sum()


def simulate(profile):
    L = len(profile)
    sd = np.repeat(np.sqrt(profile / SUB), SUB).astype(np.float32)
    steps = RNG.standard_normal((N_SIM, L * SUB), dtype=np.float32) * sd
    path = np.cumsum(steps, axis=1)
    path = np.concatenate([np.zeros((N_SIM, 1), np.float32), path], axis=1)
    o = path[:, :-1:SUB][:, :L]
    seg = path[:, 1:].reshape(N_SIM, L, SUB)
    h = np.maximum(seg.max(2), o); l = np.minimum(seg.min(2), o); c = seg[:, :, -1]
    meta = pd.DataFrame({"sess": np.arange(N_SIM), "period": "RW"})
    return {"o": o.astype(float), "h": h.astype(float), "l": l.astype(float), "c": c.astype(float)}, meta


# ------------------------------------------------------------------------------------------------- features
def amax(a):
    return np.where(np.isnan(a), -np.inf, a).argmax(1)


def amin(a):
    return np.where(np.isnan(a), np.inf, a).argmin(1)


def first_valid(a):
    ok = ~np.isnan(a)
    return np.where(ok.any(1), ok.argmax(1), -1)


def last_valid_before(a, end):
    ok = ~np.isnan(a[:, :end])
    idx = end - 1 - ok[:, ::-1].argmax(1)
    return np.where(ok.any(1), idx, -1)


def features(arr, meta, ib_minutes=60, tick=TICK):
    o, h, l, c = arr["o"], arr["h"], arr["l"], arr["c"]
    n, L = h.shape
    half, q = L // 2, L / 4
    f = meta.copy()
    i0 = first_valid(c); iend = last_valid_before(c, L)
    rows = np.arange(n)
    f["open"] = o[rows, i0]; f["close"] = c[rows, iend]
    hh = np.nanmax(h, 1); ll = np.nanmin(l, 1)
    th = amax(h); tl = amin(l)
    f["t_high"], f["t_low"] = th, tl
    f["q_high"] = np.minimum((th // q).astype(int) + 1, 4); f["q_low"] = np.minimum((tl // q).astype(int) + 1, 4)
    f["first"] = np.where(th < tl, "high first", np.where(tl < th, "low first", "same bar"))
    f["bull"] = f.close > f.open
    rng = hh - ll
    f["close_loc"] = (f.close - ll) / np.where(rng > 0, rng, np.nan)
    # Noon curve
    h1, l1 = th < half, tl < half
    f["halves"] = np.where(h1 & l1, "both 1st half", np.where(~h1 & ~l1, "both 2nd half", "opposite halves"))
    f["nc_outcome"] = np.where(f.halves != "opposite halves", None,
                               np.where(l1 & ~h1, "1st low / 2nd high", "1st high / 2nd low"))
    qi = int(round(q))
    q1h, q1l = np.nanmax(h[:, :qi], 1), np.nanmin(l[:, :qi], 1)
    q2h, q2l = np.nanmax(h[:, qi:half], 1), np.nanmin(l[:, qi:half], 1)
    bh, bl = q2h > q1h, q2l < q1l
    f["q2"] = np.select([bh & bl, bh, bl], ["broke both", "broke Q1 high only", "broke Q1 low only"], "broke neither")
    fh_h, fh_l = np.nanmax(h[:, :half], 1), np.nanmin(l[:, :half], 1)
    f["h2_new_high"] = np.nanmax(h[:, half:], 1) > fh_h
    f["h2_new_low"] = np.nanmin(l[:, half:], 1) < fh_l
    # IB
    k = ib_minutes
    ibh, ibl = np.nanmax(h[:, :k], 1), np.nanmin(l[:, :k], 1)
    ic = last_valid_before(c, k); ib_close = c[rows, ic]
    nxt = first_valid(o[:, k:]) + k
    nxt_open = np.where(nxt >= k, o[rows, np.clip(nxt, 0, L - 1)], np.nan)
    f["ib_ok"] = (ic >= 0) & (nxt >= k) & (nxt_open <= ibh) & (nxt_open >= ibl) & (ibh > ibl)
    f["ib_close_vs_mid"] = np.where(ib_close > (ibh + ibl) / 2, "above mid", np.where(ib_close < (ibh + ibl) / 2, "below mid", "at mid"))
    a_h, a_l = amax(h[:, :k]), amin(l[:, :k])
    f["ib_last"] = np.where(a_h > a_l, "high set last", np.where(a_l > a_h, "low set last", "same bar"))
    up = h[:, k:] >= ibh[:, None] + tick; dn = l[:, k:] <= ibl[:, None] - tick
    up = np.nan_to_num(up.astype(float)).astype(bool); dn = np.nan_to_num(dn.astype(float)).astype(bool)
    hm = half - k
    f["ib_high_by_half"] = up[:, :max(hm, 0)].any(1); f["ib_low_by_half"] = dn[:, :max(hm, 0)].any(1)
    f["ib_high_by_end"] = up.any(1); f["ib_low_by_end"] = dn.any(1)
    fu = np.where(up.any(1), up.argmax(1), 10**6); fd = np.where(dn.any(1), dn.argmax(1), 10**6)
    f["ib_first_break"] = np.select([(fu == 10**6) & (fd == 10**6), fu == fd, fu < fd], ["none", "both same bar", "high"], "low")
    return f


# ------------------------------------------------------------------------------------------------- tables
def pct(x):
    return 100 * np.mean(x) if len(x) else np.nan


def by_period(f, rw, fn, label=None):
    """fn(frame) -> dict of numbers; returns rows for dev / holdout / RW."""
    out = {}
    for per, g in [("dev", f[f.period == "dev"]), ("holdout", f[f.period == "holdout"]), ("RW", rw)]:
        out[per] = fn(g)
    return pd.DataFrame(out).T


def main():
    nq = load_15y("nq")
    res = []
    p = lambda *a: res.append(" ".join(str(x) for x in a))
    hr = lambda t: p("\n" + "=" * 120 + "\n" + t + "\n")
    p(__doc__)
    F, R = {}, {}
    for name, a, b in SESSIONS:
        arr, meta = session_arrays(nq, name, a, b)
        prof = var_profile(arr, meta)
        F[name] = features(arr, meta)
        sim, smeta = simulate(prof)
        R[name] = features(sim, smeta, tick=0.0)
        if name == "RTH 09:30-16":
            pass
        F[name + "|ib30"] = features(arr, meta, ib_minutes=30)
        R[name + "|ib30"] = features(sim, smeta, ib_minutes=30, tick=0.0)
        print(f"{name}: {len(F[name])} sessions", file=sys.stderr)

    # 0. replication check
    hr("0. REPLICATION CHECK vs nqstats (2016-2025, their numbers in brackets)")
    f = F["NY 08-16"]; g = f[(f.sess >= "2016-01-01")]
    p(f"Noon Curve 08-16, our 2016 -> 2025-07: opposite halves {pct(g.halves == 'opposite halves'):.1f}% [72.8], "
      f"both AM {pct(g.halves == 'both 1st half'):.1f}% [21.8], both PM {pct(g.halves == 'both 2nd half'):.1f}% [5.4]")
    o = g[g.halves == "opposite halves"]
    for sig, ref in [("broke Q1 high only", 82.1), ("broke Q1 low only", 72.4)]:
        x = o[o.q2 == sig]
        want = "1st low / 2nd high" if "high" in sig else "1st high / 2nd low"
        p(f"  Q2 {sig}: {pct(x.nc_outcome == want):.1f}% [{ref}]  n={len(x)}")
    f = F["RTH 09:30-16"]; g = f[(f.sess >= "2016-01-01") & f.ib_ok]
    p(f"IB 09:30-10:30, our: high by noon {pct(g.ib_high_by_half):.1f}% [47.0]... note: our 'half' for RTH is 12:45, "
      f"nqstats uses noon - by close: high {pct(g.ib_high_by_end):.1f}% [62.9], low {pct(g.ib_low_by_end):.1f}% [54.9], "
      f"either {pct(g.ib_high_by_end | g.ib_low_by_end):.1f}% [96.1]")
    a_ = g[g.ib_close_vs_mid == "above mid"]; b_ = g[g.ib_close_vs_mid == "below mid"]
    p(f"  close above mid -> high by close {pct(a_.ib_high_by_end):.1f}% [82.3];  below mid -> low by close "
      f"{pct(b_.ib_low_by_end):.1f}% [76.5]")

    # 1. order & quarter
    hr("1. WHICH EXTREME FORMS FIRST, AND THE SESSION'S DIRECTION")
    rows = []
    for nm in MAIN:
        f, rw = F[nm], R[nm]
        for per, g in [("dev", f[f.period == "dev"]), ("holdout", f[f.period == "holdout"]), ("RW", rw)]:
            g = g[g["first"] != "same bar"]
            lf, hf = g[g["first"] == "low first"], g[g["first"] == "high first"]
            rows.append({"session": nm, "data": per, "n": len(g), "low first %": pct(g["first"] == "low first"),
                         "bullish | low first %": pct(lf.bull), "bullish | high first %": pct(hf.bull),
                         "close top third | low first %": pct(lf.close_loc > 2 / 3),
                         "close bottom third | high first %": pct(hf.close_loc < 1 / 3),
                         "bullish overall %": pct(g.bull)})
    p(pd.DataFrame(rows).round(1).to_string(index=False))
    p("\nRead: RW has no direction, so its 'bullish | low first' is pure geometry (if the low came first, the close is "
      "usually above the open). Only the gap between data and RW is information.")

    hr("2. IN WHICH QUARTER ARE THE HIGH AND THE LOW MADE?  (% of sessions)")
    for nm in MAIN:
        f, rw = F[nm], R[nm]
        t = {}
        for per, g in [("dev", f[f.period == "dev"]), ("holdout", f[f.period == "holdout"]), ("RW", rw)]:
            for side in ["high", "low"]:
                t[(per, side)] = g[f"q_{side}"].value_counts(normalize=True).reindex([1, 2, 3, 4]).fillna(0) * 100
        t = pd.DataFrame(t); t.index = [f"Q{i}" for i in t.index]
        p(f"\n{nm}  (quarters of {dict((s[0], (s[2]-s[1]) % 1440 // 4) for s in SESSIONS)[nm]} minutes)")
        p(t.round(1).to_string())
    p("\nJoint quarter of high (rows) x low (columns), dev, % of sessions - and the same for RW:")
    for nm in MAIN:
        g = F[nm][F[nm].period == "dev"]
        t = pd.crosstab(g.q_high, g.q_low, normalize=True) * 100
        r = pd.crosstab(R[nm].q_high, R[nm].q_low, normalize=True) * 100
        p(f"\n{nm}  dev | RW"); p(pd.concat([t, r], axis=1, keys=["dev", "RW"]).round(1).to_string())

    # 3. noon curve per session
    hr("3. NOON CURVE BY SESSION - halves, and the Q2 signal")
    rows = []
    for nm in MAIN + ["NY 08-16"]:
        for per, g in [("dev", F[nm][F[nm].period == "dev"]), ("holdout", F[nm][F[nm].period == "holdout"]), ("RW", R[nm])]:
            rows.append({"session": nm, "data": per, "n": len(g), "opposite halves %": pct(g.halves == "opposite halves"),
                         "both 1st half %": pct(g.halves == "both 1st half"), "both 2nd half %": pct(g.halves == "both 2nd half")})
    p(pd.DataFrame(rows).round(1).to_string(index=False))
    p("\nQ2 signal (at the halfway point). nqstats outcome = among opposite-half sessions, % where the 1st half made the "
      "LOW and the 2nd half the HIGH (known only at the close). Known at halfway = % where the 2nd half makes a new "
      "session high / new low.")
    rows = []
    for nm in MAIN + ["NY 08-16"]:
        for per, g in [("dev", F[nm][F[nm].period == "dev"]), ("holdout", F[nm][F[nm].period == "holdout"]), ("RW", R[nm])]:
            for sig in ["broke Q1 high only", "broke Q1 low only", "broke both", "broke neither"]:
                x = g[g.q2 == sig]; o = x[x.halves == "opposite halves"]
                rows.append({"session": nm, "Q2": sig, "data": per, "n": len(x), "share %": pct(g.q2 == sig),
                             "nqstats: 1st low/2nd high %": pct(o.nc_outcome == "1st low / 2nd high"),
                             "2nd half new HIGH %": pct(x.h2_new_high), "2nd half new LOW %": pct(x.h2_new_low)})
    t = pd.DataFrame(rows)
    p(t.round(1).to_string(index=False))

    # 4. IB per session
    for key, lab in [("", "first 60 minutes"), ("|ib30", "first 30 minutes")]:
        hr(f"4{'b' if key else ''}. IB BREAKS BY SESSION - IB = the session's {lab}; sessions whose next bar opens inside the IB")
        rows = []
        for nm in MAIN + ["RTH 09:30-16"]:
            for per, g in [("dev", F[nm + key][F[nm + key].period == "dev"]), ("holdout", F[nm + key][F[nm + key].period == "holdout"]),
                           ("RW", R[nm + key])]:
                g = g[g.ib_ok]
                rows.append({"session": nm, "data": per, "n": len(g),
                             "high by half %": pct(g.ib_high_by_half), "low by half %": pct(g.ib_low_by_half),
                             "high by end %": pct(g.ib_high_by_end), "low by end %": pct(g.ib_low_by_end),
                             "either by end %": pct(g.ib_high_by_end | g.ib_low_by_end),
                             "both by end %": pct(g.ib_high_by_end & g.ib_low_by_end),
                             "first break HIGH %": pct(g.ib_first_break[g.ib_first_break.isin(['high', 'low'])] == "high")})
        p(pd.DataFrame(rows).round(1).to_string(index=False))
        p("\nConditions -> which side breaks FIRST (% high first, among sessions that break one side first) and "
          "break of that side by the end:")
        rows = []
        for nm in MAIN + ["RTH 09:30-16"]:
            for per, g in [("dev", F[nm + key][F[nm + key].period == "dev"]), ("holdout", F[nm + key][F[nm + key].period == "holdout"]),
                           ("RW", R[nm + key])]:
                g = g[g.ib_ok & g.ib_first_break.isin(["high", "low"])]
                for cond, m in [("close above mid", g.ib_close_vs_mid == "above mid"),
                                ("close below mid", g.ib_close_vs_mid == "below mid"),
                                ("low first (high set last)", g.ib_last == "high set last"),
                                ("high first (low set last)", g.ib_last == "low set last"),
                                ("above mid + high set last", (g.ib_close_vs_mid == "above mid") & (g.ib_last == "high set last")),
                                ("below mid + low set last", (g.ib_close_vs_mid == "below mid") & (g.ib_last == "low set last"))]:
                    x = g[m]
                    rows.append({"session": nm, "condition": cond, "data": per, "n": len(x),
                                 "first break HIGH %": pct(x.ib_first_break == "high"),
                                 "high by end %": pct(x.ib_high_by_end), "low by end %": pct(x.ib_low_by_end)})
        t = pd.DataFrame(rows)
        w = t.pivot_table(index=["session", "condition"], columns="data",
                          values=["n", "first break HIGH %", "high by end %", "low by end %"], sort=False)
        w = w.reindex(columns=["dev", "holdout", "RW"], level=1)
        w[("edge vs RW", "first break HIGH dev")] = w[("first break HIGH %", "dev")] - w[("first break HIGH %", "RW")]
        w[("edge vs RW", "first break HIGH hold")] = w[("first break HIGH %", "holdout")] - w[("first break HIGH %", "RW")]
        p(w.round(1).to_string())

    txt = "\n".join(res)
    (OUT / "session_timing_nq.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
