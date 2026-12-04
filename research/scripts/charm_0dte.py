"""How charm (time decay of delta) moves gamma and delta on 0DTE options - theory and today's SPX 0DTE chain.

    python3 research/scripts/charm_0dte.py [--underlying ^SPX] [--out research/output/charm]

Writes two Plotly pages (dark theme, level lines in the style of gflows - github.com/TamaraKGreen/gflows):

1. charm_theory.html - one 0DTE option book at fixed spot, from 09:30 to 16:00:
   delta of calls 1% / 0.5% OTM, ATM, 0.5% / 1% ITM against time left; gamma against time left; charm (delta change
   per hour); and the delta-vs-spot curve at 10:00 / 13:00 / 15:00 / 15:50 (it steepens into a step at the close).
   Takeaway: with spot unchanged, OTM deltas bleed to 0 and ITM deltas to 1, faster and faster into the close, and
   gamma piles up on the strikes nearest spot.

2. charm_0dte_spx.html - today's SPX 0DTE chain, dealer view, at several times of day:
   dealer gamma exposure vs spot (zero-gamma line), dealer delta vs spot, and the charm hedging flow (the delta
   dealers must buy / sell per hour just from time passing, spot unchanged). NQ session levels are drawn as vertical
   lines, converted to SPX by percentage distance from spot.

Conventions and caveats
- Positions: 0DTE open interest is not reliable (and Yahoo often blanks it), so - as gflows does for 0DTE / 1DTE - the
  contract volume stands in for positions. Volume is not net positioning: treat sizes as relative.
- Dealer side: the usual simple assumption, dealers long the calls and short the puts customers trade. If customers
  are net sellers of calls (common in 0DTE), the call side flips sign.
- Dealer hedge = minus dealer delta. "Charm flow" > 0 means dealers must BUY the index as time passes.
- IV per strike is solved from the mid price and held fixed through the day (no smile / vol change = no vanna here).
- Time to expiry counts calendar minutes to 16:00 ET.
- NQ equivalents: $ notional / (NQ price x 20) contracts.
"""
import argparse
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gex_levels import NY, Yahoo, implied_vol, session_levels  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
YEAR_MIN = 365 * 1440
R, Q = 0.04, 0.013


def d1(S, K, T, v):
    with np.errstate(all="ignore"):
        return (np.log(S / K) + (R - Q + 0.5 * v * v) * T) / (v * np.sqrt(T))


_erf = np.vectorize(math.erf, otypes=[float])


def ncdf(x):
    return 0.5 * (1 + _erf(np.nan_to_num(np.asarray(x, float) / math.sqrt(2), nan=0.0)))


def npdf(x):
    return np.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def delta(S, K, T, v, call):
    x = d1(S, K, T, v)
    return np.exp(-Q * T) * (ncdf(x) if call else ncdf(x) - 1)


def gamma(S, K, T, v):
    x = d1(S, K, T, v)
    with np.errstate(all="ignore"):
        return np.nan_to_num(np.exp(-Q * T) * npdf(x) / (S * v * np.sqrt(T)))


def charm_per_hour(S, K, T, v, call, dt_min=1.0):
    """Change in delta for the next hour of passing time (finite difference, minutes)."""
    T2 = np.maximum(T - dt_min / YEAR_MIN, 1e-9)
    return (delta(S, K, T2, v, call) - delta(S, K, T, v, call)) * (60 / dt_min)


TIMES = [("09:45", 375), ("11:00", 300), ("13:00", 180), ("14:30", 90), ("15:30", 30), ("15:50", 10)]   # minutes to 16:00
COLS = ["#4cc9f0", "#4895ef", "#b5179e", "#f72585", "#ff9e00", "#ffd60a"]


def theory(S, iv, out):
    mins = np.arange(390, 0, -1, dtype=float)
    T = mins / YEAR_MIN
    clock = [f"{(960 - int(m)) // 60:02d}:{(960 - int(m)) % 60:02d}" for m in mins]
    fig = make_subplots(rows=2, cols=2, subplot_titles=(
        "Call delta, spot unchanged", "Gamma (per 1 index point), spot unchanged",
        "Charm: delta change per hour from time alone", "Call delta vs spot at different times"))
    strikes = [(1.01, "1% OTM"), (1.005, "0.5% OTM"), (1.0, "ATM"), (0.995, "0.5% ITM"), (0.99, "1% ITM")]
    for (m, nm), c in zip(strikes, ["#4cc9f0", "#4895ef", "#ffd60a", "#f72585", "#b5179e"]):
        K = S * m
        fig.add_trace(go.Scatter(x=clock, y=delta(S, K, T, iv, True), name=nm, line=dict(color=c), legendgroup=nm), 1, 1)
        fig.add_trace(go.Scatter(x=clock, y=gamma(S, K, T, iv), name=nm, line=dict(color=c), legendgroup=nm, showlegend=False), 1, 2)
        fig.add_trace(go.Scatter(x=clock, y=charm_per_hour(S, K, T, iv, True), name=nm, line=dict(color=c), legendgroup=nm, showlegend=False), 2, 1)
    grid = np.linspace(S * 0.985, S * 1.015, 301)
    for (lab, m), c in zip([t for t in TIMES if t[0] in ("09:45", "13:00", "15:30", "15:50")], COLS[::2] + ["#ffd60a"]):
        fig.add_trace(go.Scatter(x=grid, y=delta(grid, S, m / YEAR_MIN, iv, True), name=f"ATM call at {lab}",
                                 line=dict(color=c, dash="dot")), 2, 2)
    fig.update_xaxes(nticks=8)
    fig.update_layout(template="plotly_dark", height=820, title=dict(
        text=f"0DTE charm - one option at a time (spot {S:.0f}, IV {iv:.0%} held fixed)<br><sup>OTM delta bleeds to 0 and ITM "
             "delta to 1 as the close nears, spot unchanged. Gamma concentrates at-the-money and explodes in the last hour.</sup>"))
    fig.write_html(out / "charm_theory.html", include_plotlyjs=True)


def market(y, sym, out):
    first = y.chain(sym)
    S = first["quote"]["regularMarketPrice"]
    today = datetime.now(NY).date()
    exps = first["expirationDates"]
    e0 = next((e for e in exps if datetime.fromtimestamp(e, timezone.utc).date() >= today), exps[0])
    res = first if e0 == exps[0] else y.chain(sym, e0)
    exp_day = datetime.fromtimestamp(e0, timezone.utc).date()
    rows = []
    T_now = max((datetime(exp_day.year, exp_day.month, exp_day.day, 16, tzinfo=NY) - datetime.now(NY)).total_seconds() / 60, 5.0)
    for side, call in (("calls", True), ("puts", False)):
        for c in res["options"][0][side]:
            bid, ask = c.get("bid") or 0, c.get("ask") or 0
            mid = (bid + ask) / 2 if bid > 0 and ask > 0 else 0
            rows.append({"K": c["strike"], "call": call, "q": (c.get("volume") or 0), "oi": c.get("openInterest") or 0, "mid": mid})
    ch = pd.DataFrame(rows)
    ch = ch[(ch.K > S * 0.9) & (ch.K < S * 1.1)].copy()
    # IV from mid at the actual time left now, then held fixed for the rest of the day
    ch["iv"] = [implied_vol(m, S, k, T_now / YEAR_MIN, R, Q, c) if m > 0 else np.nan for m, k, c in zip(ch.mid, ch.K, ch.call)]
    ch["iv"] = ch.sort_values("K").groupby("call").iv.transform(lambda s: s.interpolate(limit_direction="both"))
    ch = ch.dropna(subset=["iv"])
    atm_iv = float(ch.iloc[(ch.K - S).abs().argsort()[:4]].iv.median())
    sign = np.where(ch.call, 1.0, -1.0)            # dealer long calls, short puts
    K, v, q = ch.K.values, ch.iv.values, ch.q.values

    grid = np.linspace(S * 0.98, S * 1.02, 161)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06, subplot_titles=(
        "Dealer gamma exposure vs spot ($bn of index per 1% move)",
        "Dealer delta vs spot ($bn of index) - the hedge is the opposite sign",
        "Charm flow: $bn dealers must buy (+) / sell (-) over the next hour from time passing alone"))
    summary = []
    for (lab, m), c in zip(TIMES, COLS):
        T = m / YEAR_MIN
        G = np.array([(sign * gamma(x, K, T, v) * q * 100 * x * x * 0.01).sum() for x in grid]) / 1e9
        D = np.array([(sign * np.where(ch.call, delta(x, K, T, v, True), delta(x, K, T, v, False)) * q * 100 * x).sum()
                      for x in grid]) / 1e9
        F = np.array([-(sign * np.where(ch.call, charm_per_hour(x, K, T, v, True), charm_per_hour(x, K, T, v, False)) * q * 100 * x).sum()
                      for x in grid]) / 1e9
        fig.add_trace(go.Scatter(x=grid, y=G, name=lab, line=dict(color=c), legendgroup=lab), 1, 1)
        fig.add_trace(go.Scatter(x=grid, y=D, name=lab, line=dict(color=c), legendgroup=lab, showlegend=False), 2, 1)
        fig.add_trace(go.Scatter(x=grid, y=F, name=lab, line=dict(color=c), legendgroup=lab, showlegend=False), 3, 1)
        i = int(np.argmin(np.abs(grid - S)))
        flips = [grid[j] for j in range(1, len(grid)) if G[j - 1] * G[j] < 0]
        summary.append((lab, G[i], F[i], min(flips, key=lambda x: abs(x - S)) if flips else np.nan))
    for r in (1, 2, 3):
        fig.add_hline(y=0, line=dict(color="#888", width=1), row=r, col=1)
    fig.add_vline(x=S, line=dict(color="white", dash="dash"), annotation_text=f"SPX {S:.0f}", annotation_position="bottom right")

    try:
        lv, nq_now, nq_t = session_levels(y.bars("NQ=F", "1m", "5d")[0])
        for _, rw in lv[lv.level.str.endswith(("high", "low"))].iterrows():
            xs = rw.nq * S / nq_now
            if grid[0] <= xs <= grid[-1]:
                fig.add_vline(x=xs, line=dict(color="#90be6d", width=1, dash="dot"))
                fig.add_annotation(x=xs, y=1.0, yref="paper", text=f"{rw.level} {rw.nq:.0f}", textangle=-90, showarrow=False,
                                   font=dict(size=9, color="#90be6d"), xanchor="left", yanchor="top")
    except Exception as e:
        nq_now = None
        print("NQ session levels unavailable:", e)

    fig.update_layout(template="plotly_dark", height=1100, title=dict(
        text=f"SPX 0DTE ({exp_day}) dealer exposure through the day - positions = volume ({q.sum():,.0f} contracts), "
             f"ATM IV {atm_iv:.0%}<br><sup>Assumes dealers long calls / short puts. Green dotted = NQ session highs / lows "
             "mapped to SPX by % distance.</sup>"))
    fig.update_xaxes(title_text="SPX spot", row=3, col=1)
    fig.write_html(out / "charm_0dte_spx.html", include_plotlyjs=True)
    return S, atm_iv, exp_day, summary, nq_now


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--underlying", default="^SPX")
    ap.add_argument("--out", default=str(ROOT / "output" / "charm"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    y = Yahoo()
    S, iv, exp_day, summary, nq_now = market(y, a.underlying, out)
    theory(S, iv if iv == iv and iv > 0 else 0.15, out)
    print(f"{a.underlying} {S:.2f} · 0DTE expiry {exp_day} · ATM IV {iv:.1%}")
    print(f"{'time':>6} {'GEX at spot $bn/1%':>20} {'charm flow $bn/h':>18} {'NQ contracts/h':>15} {'zero gamma':>11}")
    for lab, g, f, z in summary:
        nqc = f * 1e9 / (nq_now * 20) if nq_now else float("nan")
        print(f"{lab:>6} {g:>20.2f} {f:>18.2f} {nqc:>15,.0f} {z:>11.0f}")
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
