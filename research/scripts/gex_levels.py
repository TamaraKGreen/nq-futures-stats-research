"""Gamma exposure (GEX) levels from today's index option chain, mapped onto NQ and listed next to the session levels.

    python3 research/scripts/gex_levels.py [--underlying ^SPX] [--days 45] [--out research/output/gex]

Data: Yahoo Finance (delayed). The chain gives bid / ask / open interest per contract; implied volatility and gamma are
recomputed here from the mid price with Black-Scholes, because Yahoo's own IV field is unreliable for deep ITM / 0DTE.

GEX convention (the usual "naive dealer" one): dealers are long the calls and short the puts customers hold, so
    call GEX = +gamma * OI * 100 * S^2 * 1%     put GEX = -gamma * OI * 100 * S^2 * 1%
i.e. dollars of delta dealers must trade per 1% move. Positive total = dealers dampen moves, negative = they amplify.
Levels reported:
    zero gamma (flip)  spot where the total GEX profile crosses zero (profile recomputed over a spot grid)
    call wall          strike with the largest call GEX
    put wall           strike with the largest put GEX (absolute)
    top net strikes    largest absolute net GEX strikes
SPX levels are mapped to NQ by percentage distance from spot: NQ level = NQ now * K / SPX now. That assumes NQ moves
1:1 in % with SPX (it usually moves more), so treat the NQ prices as zones, not ticks.

Session levels come from Yahoo NQ=F 1-minute bars (NY time): Asia 19:00-02:00, London 02:00-08:00, NY AM 08:00-12:00,
NY PM 12:00-17:00, for the current futures day and the previous NY PM.
"""
import argparse
import http.cookiejar
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0"}
ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------------------------------------ Yahoo
class Yahoo:
    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        try:
            self.op.open(urllib.request.Request("https://fc.yahoo.com/", headers=UA), timeout=20)
        except Exception:
            pass  # 404 is normal; it still sets the session cookie
        self.crumb = self._get("https://query1.finance.yahoo.com/v1/test/getcrumb", raw=True)

    def _get(self, url, raw=False):
        for attempt in range(4):
            try:
                with self.op.open(urllib.request.Request(url, headers=UA), timeout=30) as r:
                    b = r.read().decode()
                return b if raw else json.loads(b)
            except Exception as e:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)

    def chain(self, sym, date=None):
        u = f"https://query2.finance.yahoo.com/v7/finance/options/{urllib.parse.quote(sym)}?crumb={self.crumb}"
        if date:
            u += f"&date={date}"
        return self._get(u)["optionChain"]["result"][0]

    def bars(self, sym, interval="1m", rng="5d"):
        d = self._get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval={interval}&range={rng}")
        r = d["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        df = pd.DataFrame({"time": pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(NY),
                           "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"]}).dropna()
        return df, r["meta"]


# ------------------------------------------------------------------------------------------------ Black-Scholes
def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_price(S, K, T, r, q, v, call):
    if v <= 0 or T <= 0:
        return max(0.0, (S - K) if call else (K - S))
    d1 = (math.log(S / K) + (r - q + 0.5 * v * v) * T) / (v * math.sqrt(T))
    d2 = d1 - v * math.sqrt(T)
    if call:
        return S * math.exp(-q * T) * _ncdf(d1) - K * math.exp(-r * T) * _ncdf(d2)
    return K * math.exp(-r * T) * _ncdf(-d2) - S * math.exp(-q * T) * _ncdf(-d1)


def implied_vol(px, S, K, T, r, q, call):
    lo, hi = 1e-4, 5.0
    if px <= bs_price(S, K, T, r, q, lo, call) or px >= bs_price(S, K, T, r, q, hi, call):
        return float("nan")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if bs_price(S, K, T, r, q, mid, call) > px:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def gamma(S, K, T, r, q, v):
    """Vectorised Black-Scholes gamma."""
    S, K, T, v = np.broadcast_arrays(np.asarray(S, float), K, T, v)
    with np.errstate(all="ignore"):
        d1 = (np.log(S / K) + (r - q + 0.5 * v * v) * T) / (v * np.sqrt(T))
        g = np.exp(-q * T) * np.exp(-0.5 * d1 * d1) / (np.sqrt(2 * np.pi) * S * v * np.sqrt(T))
    return np.nan_to_num(g)


# ------------------------------------------------------------------------------------------------ chain -> GEX
def load_chain(y, sym, days, r, q):
    first = y.chain(sym)
    S = first["quote"]["regularMarketPrice"]
    now = datetime.now(timezone.utc)
    rows = []
    for e in first["expirationDates"]:
        exp_day = datetime.fromtimestamp(e, timezone.utc).date()
        if (exp_day - now.date()).days > days:
            break
        exp = datetime(exp_day.year, exp_day.month, exp_day.day, 16, 0, tzinfo=NY)   # PM settlement
        T = (exp - now).total_seconds() / (365 * 86400)
        if T <= 0:
            continue
        res = first if e == first["expirationDates"][0] else y.chain(sym, e)
        for side, call in (("calls", True), ("puts", False)):
            for c in res["options"][0][side]:
                bid, ask = c.get("bid") or 0, c.get("ask") or 0
                mid = (bid + ask) / 2 if bid > 0 and ask > 0 else (c.get("lastPrice") or 0)
                rows.append({"exp": exp_day, "T": T, "K": c["strike"], "call": call, "oi": c.get("openInterest") or 0,
                             "vol": c.get("volume") or 0, "mid": mid})
    df = pd.DataFrame(rows)
    df["iv"] = [implied_vol(m, S, k, t, r, q, c) if m > 0 else np.nan for m, k, t, c in zip(df.mid, df.K, df["T"], df.call)]
    # fill IVs that would not solve (deep ITM / no quote) from the same expiry's nearest-strike OTM smile
    df["iv"] = df.groupby("exp")["iv"].transform(lambda s: s.interpolate(limit_direction="both"))
    return S, df


def gex_by_strike(S, df, r, q):
    g = gamma(S, df.K.values, df["T"].values, r, q, df.iv.values)
    sign = np.where(df.call, 1.0, -1.0)
    d = df.assign(gex=sign * g * df.oi * 100 * S * S * 0.01)
    t = d.groupby(["K", "call"]).gex.sum().unstack(fill_value=0.0).rename(columns={True: "call_gex", False: "put_gex"})
    t["net"] = t.call_gex + t.put_gex
    return t


def gex_profile(S, df, r, q, span=0.05, n=201):
    grid = np.linspace(S * (1 - span), S * (1 + span), n)
    sign = np.where(df.call, 1.0, -1.0)
    tot = [float((sign * gamma(x, df.K.values, df["T"].values, r, q, df.iv.values) * df.oi * 100 * x * x * 0.01).sum()) for x in grid]
    return pd.DataFrame({"spot": grid, "gex": tot})


def zero_gamma(prof, S):
    p = prof.reset_index(drop=True)
    flips = []
    for i in range(1, len(p)):
        a, b = p.gex[i - 1], p.gex[i]
        if a == 0 or a * b < 0:
            flips.append(p.spot[i - 1] + (p.spot[i] - p.spot[i - 1]) * (-a / (b - a) if b != a else 0))
    return min(flips, key=lambda x: abs(x - S)) if flips else float("nan")


# ------------------------------------------------------------------------------------------------ NQ session levels
SESS = [("Asia", 19 * 60, 2 * 60), ("London", 2 * 60, 8 * 60), ("NY AM", 8 * 60, 12 * 60), ("NY PM", 12 * 60, 17 * 60)]


def session_levels(nq):
    nq = nq.copy()
    m = nq.time.dt.hour * 60 + nq.time.dt.minute
    # futures day: bars from 18:00 belong to the next day
    nq["fday"] = (nq.time + pd.to_timedelta((m >= 18 * 60).astype(int), unit="D")).dt.date
    today = nq.fday.max()
    days = sorted(nq.fday.unique())
    prev = days[-2] if len(days) > 1 else None
    out = []

    def add(day, name, a, b, tag):
        mm = nq.time.dt.hour * 60 + nq.time.dt.minute
        inw = (mm >= a) | (mm < b) if a > b else (mm >= a) & (mm < b)
        w = nq[(nq.fday == day) & inw]
        if w.empty:
            return
        live = day == today and name == current
        h, l = w.high.max(), w.low.min()
        lab = f"{tag}{name}" + (" (so far)" if live else "")
        out.extend([(lab + " high", h), (lab + " low", l), (lab + " mid", (h + l) / 2)])

    m_now = nq.time.iloc[-1].hour * 60 + nq.time.iloc[-1].minute
    current = next((n for n, a, b in SESS if (((m_now >= a) or (m_now < b)) if a > b else (a <= m_now < b))), None)
    if prev is not None:
        add(prev, "NY PM", 12 * 60, 17 * 60, "Prev ")
    for n, a, b in SESS:
        add(today, n, a, b, "")
    return pd.DataFrame(out, columns=["level", "nq"]), nq.close.iloc[-1], nq.time.iloc[-1]


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--underlying", default="^SPX")
    ap.add_argument("--days", type=int, default=45, help="expirations up to this many days out")
    ap.add_argument("--r", type=float, default=0.04)
    ap.add_argument("--q", type=float, default=0.013)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--out", default=str(ROOT / "output" / "gex"))
    ap.add_argument("--oi-from-volume", action="store_true", help="pipeline test only: use today's volume in place of OI")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    y = Yahoo()
    S, ch = load_chain(y, a.underlying, a.days, a.r, a.q)
    stamp = datetime.now(NY).strftime("%Y-%m-%d_%H%M")
    ch.to_csv(out / f"chain_{a.underlying.strip('^')}_{stamp}.csv", index=False)
    if a.oi_from_volume:
        ch["oi"] = ch.vol
        print("TEST MODE: volume used as open interest - levels are not real GEX")
    oi = ch.oi.sum()
    print(f"{a.underlying} {S:.2f} · {ch.exp.nunique()} expirations · {len(ch)} contracts · total OI {oi:,.0f}")
    if oi < 0.2 * ch.vol.sum():
        sys.exit(f"Open interest is missing from the chain (total OI {oi:,.0f} vs volume {ch.vol.sum():,.0f}; Yahoo blanks it "
                 "before the open / on some days) - GEX needs OI. "
                 "Chain saved; try again after the US open.")

    by = gex_by_strike(S, ch, a.r, a.q)
    prof = gex_profile(S, ch, a.r, a.q)
    flip = zero_gamma(prof, S)
    total = float(by.net.sum())
    call_wall = by.call_gex.idxmax()
    put_wall = by.put_gex.idxmin()
    top = by.net.abs().sort_values(ascending=False).head(a.top).index

    nq, nq_now, nq_t = session_levels(y.bars("NQ=F", "1m", "5d")[0])
    to_nq = lambda k: nq_now * k / S

    lv = [("GEX zero gamma (flip)", flip), ("GEX call wall", call_wall), ("GEX put wall", put_wall)]
    lv += [(f"GEX {'+' if by.net[k] > 0 else '-'} strike ({by.net[k] / 1e9:+.2f}bn/1%)", k) for k in top
           if k not in (call_wall, put_wall)]
    g = pd.DataFrame(lv, columns=["level", "spx"]).assign(nq=lambda d: d.spx.map(to_nq))
    allv = pd.concat([g, nq.assign(spx=nq.nq * S / nq_now)], ignore_index=True)
    allv["pts from NQ"] = allv.nq - nq_now
    allv = allv.sort_values("nq", ascending=False).reset_index(drop=True)

    by.to_csv(out / f"gex_by_strike_{stamp}.csv")
    prof.to_csv(out / f"gex_profile_{stamp}.csv", index=False)
    allv.to_csv(out / f"levels_{stamp}.csv", index=False)

    print(f"NQ=F {nq_now:.2f} at {nq_t:%H:%M} NY · total GEX {total / 1e9:+.2f}bn per 1% "
          f"({'positive: dealers dampen' if total > 0 else 'negative: dealers amplify'})")
    with pd.option_context("display.width", 140, "display.max_rows", 100):
        print(allv.to_string(index=False, formatters={"spx": "{:.0f}".format, "nq": "{:.2f}".format, "pts from NQ": "{:+.1f}".format}))
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
