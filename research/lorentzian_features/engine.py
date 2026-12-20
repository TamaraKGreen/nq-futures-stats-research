"""Target, k-NN vote and trade scoring (PLAN.md sections 2-4)."""
import numpy as np
import pandas as pd
from numba import njit

K = 8
POOL = 2000
HORIZON = 24
VOTE_MIN = 4
COST_PTS = 1.0
METRICS = {"lorentzian": 0, "manhattan": 1, "euclidean": 2}


@njit(cache=True)
def _targets(hi, lo, cl, r, horizon):
    n = len(cl)
    long_r = np.full(n, np.nan)
    short_r = np.full(n, np.nan)
    label = np.full(n, np.nan)
    exit_bar = np.full(n, -1, np.int64)
    for t in range(n - horizon):
        if not (r[t] > 0):
            continue
        up, dn = cl[t] + r[t], cl[t] - r[t]
        res = 0.0      # +1 up first, -1 down first, 9 both in one bar
        e = t + horizon
        for j in range(t + 1, t + horizon + 1):
            hu, hd = hi[j] >= up, lo[j] <= dn
            if hu and hd:
                res = 9.0
                e = j
                break
            if hu:
                res = 1.0
                e = j
                break
            if hd:
                res = -1.0
                e = j
                break
        exit_bar[t] = e
        if res == 1.0:
            long_r[t], short_r[t], label[t] = 1.0, -1.0, 1.0
        elif res == -1.0:
            long_r[t], short_r[t], label[t] = -1.0, 1.0, -1.0
        elif res == 9.0:
            long_r[t], short_r[t], label[t] = -1.0, -1.0, 0.0
        else:
            m = (cl[t + horizon] - cl[t]) / r[t]
            long_r[t], short_r[t], label[t] = m, -m, 0.0
    return long_r, short_r, label, exit_bar


def targets(h, a14, horizon=HORIZON):
    lr, sr, lab, ex = _targets(h.high.to_numpy(float), h.low.to_numpy(float), h.close.to_numpy(float),
                               np.asarray(a14, float), horizon)
    return {"long_r": lr, "short_r": sr, "label": lab, "exit": ex}


@njit(cache=True)
def _votes(X, label, t0, t1, k, pool, horizon, metric, need):
    n, d = X.shape
    votes = np.full(n, np.nan)
    bd = np.empty(k)
    bl = np.empty(k)
    for t in range(t0, t1):
        if not need[t]:
            continue
        ok = True
        for f in range(d):
            if np.isnan(X[t, f]):
                ok = False
        if not ok:
            continue
        hi_j = t - horizon
        lo_j = max(0, hi_j - pool + 1)
        cnt = 0
        for j in range(lo_j, hi_j + 1):
            if np.isnan(label[j]):
                continue
            s = 0.0
            bad = False
            for f in range(d):
                x = X[j, f]
                if np.isnan(x):
                    bad = True
                    break
                a = abs(X[t, f] - x)
                if metric == 0:
                    s += np.log1p(a)
                elif metric == 1:
                    s += a
                else:
                    s += a * a
            if bad:
                continue
            if cnt < k:
                p = cnt
                cnt += 1
            elif s < bd[k - 1]:
                p = k - 1
            else:
                continue
            while p > 0 and bd[p - 1] > s:          # insertion keeps bd sorted ascending
                bd[p] = bd[p - 1]
                bl[p] = bl[p - 1]
                p -= 1
            bd[p] = s
            bl[p] = label[j]
        if cnt == k:
            v = 0.0
            for i in range(k):
                v += bl[i]
            votes[t] = v
    return votes


def votes(X, label, t0, t1, k=K, pool=POOL, horizon=HORIZON, metric="lorentzian", need=None):
    """Vote for bars t0..t1-1 where `need` is True (all of them if need is None)."""
    if need is None:
        need = np.ones(len(label), np.bool_)
    return _votes(np.ascontiguousarray(X, dtype=np.float64), label, t0, t1, k, pool, horizon, METRICS[metric],
                  np.asarray(need, np.bool_))


@njit(cache=True)
def _trades(vote, mask, long_r, short_r, exit_bar, vote_min):
    n = len(vote)
    idx = np.empty(n, np.int64)
    dirs = np.empty(n)
    m = 0
    t = 0
    while t < n:
        if mask[t] and not np.isnan(vote[t]) and abs(vote[t]) >= vote_min and exit_bar[t] > t \
                and not np.isnan(long_r[t]):
            idx[m] = t
            dirs[m] = 1.0 if vote[t] > 0 else -1.0
            m += 1
            t = exit_bar[t]                         # one position at a time
        else:
            t += 1
    return idx[:m], dirs[:m]


def score(vote, mask, tg, r_pts, cost_pts=COST_PTS, vote_min=VOTE_MIN, years=None):
    """Sequential trades on bars in `mask`. Returns a dict of results (R units, net of cost)."""
    idx, d = _trades(vote, mask, tg["long_r"], tg["short_r"], tg["exit"], vote_min)
    if len(idx) == 0:
        return {"n": 0, "mean_r": np.nan, "edge": np.nan}
    lr, sr = tg["long_r"][idx], tg["short_r"][idx]
    gross = np.where(d > 0, lr, sr)
    cost = cost_pts / r_pts[idx]
    net = gross - cost
    p_long = (d > 0).mean()
    base = p_long * lr.mean() + (1 - p_long) * sr.mean()
    out = {
        "n": len(idx),
        "mean_r": net.mean(),
        "gross_r": gross.mean(),
        "t_stat": net.mean() / (net.std(ddof=1) / np.sqrt(len(net))) if len(net) > 2 else np.nan,
        "edge": gross.mean() - base,
        "hit": (gross > 0).mean(),
        "p_long": p_long,
        "long_r": net[d > 0].mean() if (d > 0).any() else np.nan,
        "short_r": net[d < 0].mean() if (d < 0).any() else np.nan,
        "cost_r": cost.mean(),
        "total_r": net.sum(),
    }
    if years is not None:
        yy = years[idx]
        for y in np.unique(yy):
            out[f"y{y}"] = net[yy == y].mean()
    return out
