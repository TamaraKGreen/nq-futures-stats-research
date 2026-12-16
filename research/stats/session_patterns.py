"""
The most common intraday SHAPES of each session (Asia 19-02, London 02-08, NY AM 08-12, NY PM 12-17). NQ.

    python3 research/stats/session_patterns.py [--k 6] [--symbol nq|es|gc]   (es / gc write files ending _es / _gc)

Path   each session's closes, scaled to its own range: 0 = session low, 1 = session high (so size is removed and only
       the shape is left), sampled at 24 equal time steps (the opening price is step 0).
Groups k-means (k = 6, 20 restarts) on dev sessions (to 2022). Holdout sessions (2023 -> 2025-07-09) and 20,000
       random-walk paths (no direction, the session's real intraday volatility pattern, as in session_timing.py) are
       each put in the nearest group, so every group has: share in dev, share in holdout, share in a random walk.
       share / RW share > 1 = the shape is more common than chance.
Output research/output/session_patterns.json (feeds the pattern page), session_patterns.txt, and
       session_pattern_labels.csv (the shape of every session, used by session_sequences.py; OOT sessions, after
       2025-07-09, are labelled with the same dev groups but used only by session_oot_check.py).
Size   range in % of the session open, (high - low) / open x 100: mean, median and spread per session and per shape;
       plus the ATR size third (small / normal / big, from session_profiles.py: range / ATR14 against the same
       session's last 250 values) for each shape.
"""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.scripts.build_15y import load_15y
from research.stats.session_timing import session_arrays, var_profile, simulate

OUT = ROOT / "research" / "output"
SESS = [("Asia", 1140, 120), ("London", 120, 480), ("NY AM", 480, 720), ("NY PM", 720, 1020)]
STEPS = 24
RNG = np.random.default_rng(5)


def paths(arr):
    o, h, l, c = arr["o"], arr["h"], arr["l"], arr["c"]
    n, L = c.shape
    cf = pd.DataFrame(c).ffill(axis=1).to_numpy()
    first = np.where(np.isnan(o), np.inf, np.arange(L)).argmin(1)
    op = o[np.arange(n), first]
    hh, ll = np.nanmax(h, 1), np.nanmin(l, 1)
    edges = np.linspace(0, L, STEPS + 1).astype(int)[1:] - 1
    pts = np.column_stack([op, cf[:, edges]])
    pts = np.where(np.isnan(pts), op[:, None], pts)
    rng = hh - ll
    y = (pts - ll[:, None]) / np.where(rng > 0, rng, np.nan)[:, None]
    ok = rng > 0
    th = np.where(np.isnan(h), -np.inf, h).argmax(1) / L
    tl = np.where(np.isnan(l), np.inf, l).argmin(1) / L
    return y, ok, th, tl, pts[:, -1] > op, rng / op * 100


def kmeans(X, k, restarts=20, iters=100):
    best = None
    for _ in range(restarts):
        c = X[RNG.choice(len(X), 1)]
        for _ in range(k - 1):                                   # k-means++
            d = ((X[:, None, :] - c[None]) ** 2).sum(2).min(1)
            c = np.vstack([c, X[RNG.choice(len(X), 1, p=d / d.sum())]])
        for _ in range(iters):
            lab = ((X[:, None, :] - c[None]) ** 2).sum(2).argmin(1)
            new = np.vstack([X[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
            if np.allclose(new, c):
                break
            c = new
        inertia = ((X - c[lab]) ** 2).sum()
        if best is None or inertia < best[0]:
            best = (inertia, c, lab)
    return best[1], best[2]


SHAPES = {   # template paths (0 = session low, 1 = high), used only to give each group a consistent name
    "Early low, rally, hold": lambda t: np.clip(t * 2.2, 0, 1) * 0.75 + 0.1,
    "Early high, sell-off, base": lambda t: 0.85 - np.clip(t * 2.2, 0, 1) * 0.6,
    "Flat start, then late rally": lambda t: 0.25 + np.clip((t - 0.4) / 0.6, 0, 1) * 0.65,
    "Flat start, then late sell-off": lambda t: 0.78 - np.clip((t - 0.4) / 0.6, 0, 1) * 0.6,
    "Rally, then fade": lambda t: 0.3 + 0.4 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)),
    "Sell-off, then recover": lambda t: 0.7 - 0.35 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)),
}


def name_groups(groups):
    from itertools import permutations
    t = np.linspace(0, 1, STEPS + 1)
    T = {k: f(t) for k, f in SHAPES.items()}
    names = list(T)
    cost = np.array([[((np.array(g["median"]) - T[n]) ** 2).sum() for n in names] for g in groups])
    best = min(permutations(range(len(names)), len(groups)), key=lambda pm: sum(cost[i, j] for i, j in enumerate(pm)))
    for i, j in enumerate(best):
        groups[i]["shape"] = names[j]


def nearest(X, c):
    return ((X[:, None, :] - c[None]) ** 2).sum(2).argmin(1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--k", type=int, default=6); ap.add_argument("--symbol", default="nq"); a = ap.parse_args()
    sfx = "" if a.symbol == "nq" else "_" + a.symbol
    nq = load_15y(a.symbol)
    result, txt = {"steps": STEPS, "sessions": []}, [__doc__]
    labels = []
    prof = pd.read_parquet(OUT / f"session_profiles_{a.symbol}.parquet")[["sess", "name", "size"]]
    size_of = {(a, b): c for a, b, c in zip(prof.sess, prof.name, prof["size"])}
    for name, s0, s1 in SESS:
        arr, meta = session_arrays(nq, name, s0, s1, include_oot=True)
        y, ok, th, tl, bull, rpct = paths(arr)
        per = meta.period.to_numpy()
        sim, _ = simulate(var_profile(arr, meta))
        ys, oks, ths, tls, bulls, _ = paths(sim)
        dev = ok & (per == "dev"); hold = ok & (per == "holdout"); oot = ok & (per == "oot")
        size = np.array([size_of.get((d, name)) for d in meta.sess], dtype=object)
        yrs = pd.DatetimeIndex(meta.sess).year.to_numpy()
        cen, lab = kmeans(y[dev], a.k)
        lab_h, lab_r = nearest(y[hold], cen), nearest(ys[oks], cen)
        lab_o = nearest(y[oot], cen)                      # out-of-time: labelled with the same groups, used only by session_oot_check.py
        L = (s1 - s0) % 1440
        groups = []
        for j in range(a.k):
            m = lab == j; Y = y[dev][m]
            groups.append({
                "id": j,
                "dev_share": float(m.mean()), "hold_share": float((lab_h == j).mean()), "rw_share": float((lab_r == j).mean()),
                "n_dev": int(m.sum()), "n_hold": int((lab_h == j).sum()),
                "median": np.round(np.median(Y, 0), 3).tolist(),
                "q25": np.round(np.percentile(Y, 25, 0), 3).tolist(),
                "q75": np.round(np.percentile(Y, 75, 0), 3).tolist(),
                "bullish": float(bull[dev][m].mean()),
                "t_high": float(np.median(th[dev][m]) * L), "t_low": float(np.median(tl[dev][m]) * L),
                "range_pct": float(np.median(rpct[dev][m])),
                "range_mean": float(np.mean(rpct[dev][m])),
                "range_q25": float(np.percentile(rpct[dev][m], 25)), "range_q75": float(np.percentile(rpct[dev][m], 75)),
                "size_share": {z: float(np.mean(size[dev][m] == z)) for z in ["small", "normal", "big"]},
            })
        groups.sort(key=lambda g: -g["dev_share"])
        if a.k == len(SHAPES):
            name_groups(groups)
        id2shape = {g["id"]: g.get("shape", str(g["id"])) for g in groups}
        for msk, lb in [(dev, lab), (hold, lab_h), (oot, lab_o)]:
            labels.append(pd.DataFrame({"sess": meta.sess.to_numpy()[msk], "session": name,
                                        "period": per[msk], "shape": [id2shape[j] for j in lb],
                                        "bull": bull[msk], "range_pct": np.round(rpct[msk], 4), "size": size[msk]}))
        rs = lambda msk: {"mean": float(np.mean(rpct[msk])), "median": float(np.median(rpct[msk])),
                          "q25": float(np.percentile(rpct[msk], 25)), "q75": float(np.percentile(rpct[msk], 75)),
                          "q90": float(np.percentile(rpct[msk], 90)), "n": int(msk.sum())}
        size_pct = {"dev": rs(dev), "holdout": rs(hold),
                    "by_year": {int(y): {"median": float(np.median(rpct[(dev | hold) & (yrs == y)])), "mean": float(np.mean(rpct[(dev | hold) & (yrs == y)]))}
                                for y in sorted(set(yrs[dev | hold]))},
                    "by_third": {z: rs(dev & (size == z)) for z in ["small", "normal", "big"]}}
        result["sessions"].append({"name": name, "start": s0, "minutes": L, "n_dev": int(dev.sum()),
                                   "n_hold": int(hold.sum()), "groups": groups, "size_pct": size_pct})
        txt.append(f"\n{name} range % of price - dev: mean {size_pct['dev']['mean']:.2f} median {size_pct['dev']['median']:.2f} "
                   f"(25-75%: {size_pct['dev']['q25']:.2f}-{size_pct['dev']['q75']:.2f}); holdout: mean {size_pct['holdout']['mean']:.2f} "
                   f"median {size_pct['holdout']['median']:.2f}; ATR thirds (dev median): " +
                   ", ".join(f"{z} {v['median']:.2f}" for z, v in size_pct['by_third'].items()))
        txt.append("  median by year: " + " ".join(f"{y}:{v['median']:.2f}" for y, v in size_pct["by_year"].items()))
        txt.append(f"\n{name}  (dev n={dev.sum()}, holdout n={hold.sum()})")
        for g in groups:
            med = g["median"]
            txt.append(f"  {g.get('shape', g['id'])!s:28} : dev {100*g['dev_share']:.1f}%  hold {100*g['hold_share']:.1f}%  "
                       f"RW {100*g['rw_share']:.1f}%  x{g['dev_share']/g['rw_share']:.2f}  bull {100*g['bullish']:.0f}%  "
                       f"range % med {g['range_pct']:.2f} mean {g['range_mean']:.2f}  big/small {100*g['size_share']['big']:.0f}/{100*g['size_share']['small']:.0f}%  "
                       f"high@{g['t_high']:.0f}m low@{g['t_low']:.0f}m  path " + " ".join(f"{v:.2f}" for v in med[::3]) + f" {med[-1]:.2f}")
        print("\n".join(txt[-a.k - 3:]))
    (OUT / f"session_patterns{sfx}.json").write_text(json.dumps(result))
    pd.concat(labels).sort_values(["sess", "session"]).to_csv(OUT / f"session_pattern_labels{sfx}.csv", index=False)
    (OUT / f"session_patterns{sfx}.txt").write_text("\n".join(txt) + "\n")


if __name__ == "__main__":
    main()
