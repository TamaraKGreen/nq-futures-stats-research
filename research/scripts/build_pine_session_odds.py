"""
Build the TradingView indicator "Session Odds - NQ Stats" from the research outputs.

    python3 research/scripts/build_pine_session_odds.py [--out "<path to Pinescript-indicators- repo>"]

Everything the indicator shows is computed here from the research data and pasted into the Pine source as constants:
  shapes      the six path shapes per session (mean dev path of each shape, 25 points, 0 = session low, 1 = high);
              the indicator samples the live session the same way and picks the nearest one at the session's end
  forecast    log(range %) = const + log usual + log ATR % + last four session ratios (+ gap and Monday for Asia),
              fitted on dev; bands = dev residual quantiles; "called small / normal / big" = dev thirds of the
              forecast multiple; with the share of sessions bigger than usual for each call (catalogue 3c)
  size third  fallback cut points (latest rolling 250-session thirds of range / ATR) for charts with too little
              history to build their own
  relative    later / earlier session range on the same day: median ratio and the share bigger, by the earlier
              session's size third (catalogue 3b)
  odds        catalogue rows that can be read live: sequences (70%+ rows only), level touches, IB breaks, noon-curve
              halves; filtered in the indicator by dev % and OOT % >= the threshold and dev n / OOT n minimums
  checkpoints at 02:00 / 08:00 / 12:00: chance of a new day high / low later (catalogue 5b)
Rates are dev (2010-06 -> 2022) and OOT (2025-07-10 -> 2026-11-24), the same numbers as the stats summary.
"""
import argparse
import json
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

OUT = ROOT / "research" / "output"
NAMES = ["Asia", "London", "NY AM", "NY PM"]
SHAPE_NAMES = ["Early high, sell-off, base", "Early low, rally, hold", "Flat start, then late rally",
               "Flat start, then late sell-off", "Rally, then fade", "Sell-off, then recover"]
SHORT = {"Early high, sell-off, base": "early high, sell-off", "Early low, rally, hold": "early low, rally",
         "Flat start, then late rally": "late rally", "Flat start, then late sell-off": "late sell-off",
         "Rally, then fade": "rally, fade", "Sell-off, then recover": "sell-off, recover"}
WINDOWS = ["Asia", "London", "NY AM", "NY PM", "NY 08-16", "RTH 09:30-16"]
SIZES = {"small": 0, "normal": 1, "big": 2}


# ------------------------------------------------------------------------------------------------ data
def centroids():
    from research.scripts.build_15y import load_15y
    from research.stats.session_timing import session_arrays
    import research.stats.session_patterns as SPAT
    df = load_15y("nq")
    lab = pd.read_csv(OUT / "session_pattern_labels.csv", parse_dates=["sess"])
    out = {}
    for nm, a, b in SPAT.SESS:
        arr, meta = session_arrays(df, nm, a, b)
        y, ok, *_ = SPAT.paths(arr)
        m = pd.DataFrame({"sess": pd.to_datetime(meta.sess.to_numpy())}).reset_index().merge(
            lab[lab.session == nm][["sess", "shape", "period"]], on="sess", how="inner")
        m = m[(m.period == "dev") & m["shape"].notna()]
        Y = y[m["index"].to_numpy()]
        good = ~np.isnan(Y).any(1)
        C = np.array([Y[good & (m["shape"].to_numpy() == s)].mean(0) for s in SHAPE_NAMES])
        agree = (np.array(SHAPE_NAMES)[((Y[good][:, None, :] - C[None]) ** 2).sum(2).argmin(1)] == m["shape"].to_numpy()[good]).mean()
        print(f"centroids {nm}: n {good.sum()}, nearest-centroid agreement with labels {agree:.3f}", file=sys.stderr)
        out[nm] = C
    return out


def forecast():
    import research.stats.session_size_forecast as SF
    d = SF.build()
    cat = catalog()
    res = {}
    for target in NAMES:
        g = d[d.name == target].copy()
        need = ["usual", "atr_pct", "gap_pct"] + [f"r{k}" for k in range(1, SF.LAGS + 1)]
        keep = g[need].notna().all(1) & g[[f"ok{k}" for k in range(1, SF.LAGS + 1)]].fillna(False).all(1) & (g[need[3:]] > 0).all(1)
        g = g.loc[keep]
        X, y = SF.design(g, target), np.log(g.rng_pct)
        dv = (g.period == "dev").to_numpy()
        b = SF.fit(X[dv], y[dv])
        e = (y - X @ b)[dv]
        mult = np.exp(X @ b - X["log usual"])
        cuts = np.percentile(mult[dv], [100 / 3, 200 / 3])
        coef = [b["const"], b["log usual"], b["log ATR %"]] + [b[f"log ratio lag{k}"] for k in range(1, 5)]
        coef += [b.get("gap %", 0.0), b.get("monday", 0.0)]
        rows = cat[cat.table.str.startswith("3c") & (cat.statistic == f"{target}: bigger than usual")]
        calls = {r["condition"].replace("forecast called ", ""): base(r) for r in rows.to_dict("records")}
        res[target] = {"coef": coef, "q": [float(np.percentile(e, p)) for p in (10, 25, 50, 75, 90)], "cuts": list(cuts),
                       "calls": [calls[c] for c in ("small", "normal", "big")]}
    return res


def size_fallback():
    s = pd.read_parquet(OUT / "session_profiles_nq.parquet").sort_values(["sess", "slot"])
    out = {}
    for nm in NAMES:
        x = s[s.name == nm].rng_atr.dropna().tail(250)
        out[nm] = (float(x.quantile(1 / 3)), float(x.quantile(2 / 3)), str(s[s.name == nm].sess.max().date()))
    return out


def relative():
    d = pd.read_parquet(OUT / "session_profiles_nq.parquet")
    d = d[d.rng > 0]
    w = d.pivot(index="sess", columns="name", values="rng"); sz = d.pivot(index="sess", columns="name", values="size")
    per = d.groupby("sess").period.first()
    rows = []
    for later, earlier in [("London", "Asia"), ("NY AM", "London"), ("NY AM", "Asia"), ("NY PM", "NY AM"), ("NY PM", "London"), ("NY PM", "Asia")]:
        z = pd.DataFrame({"r": w[later] / w[earlier], "e": sz[earlier], "period": per}).dropna(subset=["r"])
        for cond in ("small", "normal", "big"):
            r = {"later": NAMES.index(later), "earlier": NAMES.index(earlier), "size": SIZES[cond]}
            for p_ in ("dev", "oot"):
                g = z[(z.period == p_) & (z.e == cond)]
                r[f"{p_} med"] = float(g.r.median()); r[f"{p_} bigger"] = float(100 * (g.r > 1).mean()); r[f"{p_} n"] = len(g)
            rows.append(r)
    return rows


_CAT = None


def catalog():
    global _CAT
    if _CAT is None:
        _CAT = pd.read_csv(OUT / "session_stats_catalog.csv")
    return _CAT


def base(r):
    return {"devn": int(r["dev n"]), "dev": float(r["dev %"]), "ootn": int(r["oot n"]) if pd.notna(r["oot n"]) else 0,
            "oot": float(r["oot %"]) if pd.notna(r["oot %"]) else float("nan")}


def win_index(name):
    for i, w in enumerate(WINDOWS):
        if name == w or name.startswith(w + " ("):
            return i
    raise ValueError(name)


def ib_rows():
    t = catalog(); t = t[t.table.str.startswith("1d") & (t.condition != "one side broken first")]
    outc = {"IB high broken by the close": 1, "IB low broken by the close": 2, "either IB side broken by the close": 3,
            "both IB sides broken by the close": 4, "IB high broken first": 5, "IB low broken first": 6}
    cond = {"any": 0, "IB closed above its mid": 1, "IB closed below its mid": 2}
    words = {1: "IB high broken by close", 2: "IB low broken by close", 3: "either IB side broken", 4: "both IB sides broken",
             5: "IB high broken first", 6: "IB low broken first"}
    rows = []
    for _, r in t.iterrows():
        neg = r.statistic.startswith("NOT: ")
        win, what = r.statistic.replace("NOT: ", "").rsplit(": ", 1)
        o, c = outc[what], cond[r.condition]
        lab = {0: "any day", 1: "IB closed above its mid", 2: "IB closed below its mid"}[c]   # the condition; Pine words the outcome
        rows.append({"win": win_index(win), "cond": c, "out": o, "neg": int(neg), "label": lab, **base(r)})
    return rows


def halves_rows():
    t = catalog(); t = t[t.table.str.startswith("1c") & (t.condition == "any session")]
    outc = {"high and low in opposite halves": 1, "both extremes in the 1st half": 2}
    rows = []
    for _, r in t.iterrows():
        neg = r.statistic.startswith("NOT: ")
        win, what = r.statistic.replace("NOT: ", "").rsplit(": ", 1)
        if what not in outc:
            continue
        lab = ("NOT " if neg else "") + {1: "high & low in opposite halves", 2: "both extremes in 1st half"}[outc[what]]
        rows.append({"win": win_index(win), "out": outc[what], "neg": int(neg), "label": lab, **base(r)})
    return rows


def parse_cond(cond):
    """Sequence condition -> up to two (session, attribute, value). attribute 1 shape, 2 size, 3 direction, 4 vs previous."""
    head, val = cond.split(": ", 1)
    vals = [v.strip() for v in val.split(" | ")]
    parts = [p.strip() for p in head.split(" + ")]
    out = []
    m = re.fullmatch(r"(.+) and (.+) direction", head)
    if m:
        for v in vals:
            nm, d = v.rsplit(" ", 1)
            out.append((NAMES.index(nm), 3, 1 if d == "up" else 0))
        return out
    for p, v in zip(parts, vals if len(parts) > 1 else [val]):
        if p.endswith(" shape"):
            out.append((NAMES.index(p[:-6]), 1, SHAPE_NAMES.index(v)))
        elif p.endswith(" size"):
            out.append((NAMES.index(p[:-5]), 2, SIZES[v]))
        elif " vs " in p:
            nm = p.split(" vs ")[0]
            out.append((NAMES.index(nm), 4, {"inside": 0, "took high only": 1, "took low only": 2, "took both": 3}[v]))
        else:
            raise ValueError(cond)
    return out


def cond_text(cs):
    w = []
    for s, a, v in cs:
        nm = NAMES[s]
        pv = NAMES[s - 1] if s > 0 else "prior NY PM"
        words = {1: [SHORT[x] for x in SHAPE_NAMES], 2: ["small", "normal", "big"], 3: ["down", "up"],
                 4: [f"inside {pv}", f"took {pv} high only", f"took {pv} low only", f"took both {pv} sides"]}[a]
        w.append(f"{nm} {words[v]}")
    return " + ".join(w)


def seq_rows():
    """Sequence rows (70%+ only) and level touches (all), as one rule list: target session, outcome vs the previous session."""
    t = catalog()
    rows = []
    sq = t[t["high performer"] & (t.area == "Sequences")]
    for _, r in sq.iterrows():
        neg = r.statistic.startswith("NOT: ")
        tgt, what = r.statistic.replace("NOT: ", "").split(": ", 1)
        tgt = NAMES.index(tgt)
        o = 1 if what.endswith("high") else 2
        cs = parse_cond(r.condition)
        prev = NAMES[tgt - 1]
        lab = cond_text(cs)   # the condition; Pine words the outcome
        rows.append({"tgt": tgt, "out": o, "neg": int(neg), "c": cs, "label": lab, **base(r)})
    lv = t[t.table.str.startswith("2a")]
    levels = {"high": 1, "low": 2, "mid": 3, "open": 4, "close": 5}
    for _, r in lv.iterrows():
        neg = r.statistic.startswith("NOT: ")
        link, what = r.statistic.replace("NOT: ", "").split(": ", 1)
        prev, tgt = link.split(" -> ")
        lev = what.replace("touches previous ", "")
        lab = "any day"
        rows.append({"tgt": NAMES.index(tgt), "out": 10 + levels[lev], "neg": int(neg), "c": [], "label": lab, **base(r)})
    return rows


def checkpoint_rows():
    t = catalog(); t = t[t.table.str.startswith("5b") & ~t.complement]
    rows = {}
    for _, r in t.iterrows():
        at = ["02:00", "08:00", "12:00"].index(r.statistic[3:8]) + 1
        side = "high" if "high" in r.statistic else "low"
        m = re.match(r"price in (.+) of the day's range, (.+)", r.condition)
        third = {"bottom third": 0, "middle": 1, "top third": 2}[m.group(1)]
        last = {"last session down": 0, "last session up": 1, "any": 2}[m.group(2)]
        key = (at, third, last)
        rows.setdefault(key, {"k": at, "third": third, "last": last})
        rows[key].update({f"{side} {k}": v for k, v in base(r).items()})
    return list(rows.values())


# ------------------------------------------------------------------------------------------------ pine helpers
def f(x, nd=4):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "na"
    return f"{x:.{nd}f}".rstrip("0").rstrip(".") if nd else str(int(x))


def arr(kind, xs, nd=4):
    if kind == "float":
        body = ", ".join(f(x, nd) for x in xs)
    elif kind == "int":
        body = ", ".join(str(int(x)) for x in xs)
    else:
        body = ", ".join('"' + str(x).replace('"', "'") + '"' for x in xs)
    return f"array.from({body})"


def build_data():
    C = centroids()
    F = forecast()
    Q = size_fallback()
    R = relative()
    IB = ib_rows(); HV = halves_rows(); SQ = seq_rows(); CK = checkpoint_rows()
    print(f"rows: ib {len(IB)}, halves {len(HV)}, sequence/level {len(SQ)}, checkpoints {len(CK)}, relative {len(R)}", file=sys.stderr)
    d = {}
    for i, nm in enumerate(NAMES):
        d[f"CEN{i}"] = arr("float", C[nm].ravel(), 4)
    d["FC_COEF"] = arr("float", [c for nm in NAMES for c in F[nm]["coef"]], 5)
    d["FC_Q"] = arr("float", [q for nm in NAMES for q in F[nm]["q"]], 5)
    d["FC_CUT"] = arr("float", [c for nm in NAMES for c in F[nm]["cuts"]], 5)
    calls = [F[nm]["calls"][j] for nm in NAMES for j in range(3)]
    d["FC_DEV"] = arr("float", [c["dev"] for c in calls], 1)
    d["FC_DEVN"] = arr("int", [c["devn"] for c in calls])
    d["FC_OOT"] = arr("float", [c["oot"] for c in calls], 1)
    d["FC_OOTN"] = arr("int", [c["ootn"] for c in calls])
    d["SZ_Q1"] = arr("float", [Q[nm][0] for nm in NAMES], 4)
    d["SZ_Q2"] = arr("float", [Q[nm][1] for nm in NAMES], 4)
    d["SZ_ASOF"] = Q["NY PM"][2]
    for k in ("later", "earlier", "size"):
        d[f"RL_{k.upper()}"] = arr("int", [r[k] for r in R])
    for p_ in ("dev", "oot"):
        d[f"RL_{p_.upper()}MED"] = arr("float", [r[f"{p_} med"] for r in R], 3)
        d[f"RL_{p_.upper()}BIG"] = arr("float", [r[f"{p_} bigger"] for r in R], 1)
        d[f"RL_{p_.upper()}N"] = arr("int", [r[f"{p_} n"] for r in R])

    def stats(prefix, rows, keyprefix=""):
        d[f"{prefix}_DEV"] = arr("float", [r[keyprefix + "dev"] for r in rows], 1)
        d[f"{prefix}_DEVN"] = arr("int", [r[keyprefix + "devn"] for r in rows])
        d[f"{prefix}_OOT"] = arr("float", [r[keyprefix + "oot"] for r in rows], 1)
        d[f"{prefix}_OOTN"] = arr("int", [r[keyprefix + "ootn"] for r in rows])
    for k in ("win", "cond", "out", "neg"):
        d[f"IB_{k.upper()}"] = arr("int", [r[k] for r in IB])
    d["IB_LAB"] = arr("string", [r["label"] for r in IB]); stats("IB", IB)
    for k in ("win", "out", "neg"):
        d[f"HV_{k.upper()}"] = arr("int", [r[k] for r in HV])
    d["HV_LAB"] = arr("string", [r["label"] for r in HV]); stats("HV", HV)
    for k in ("tgt", "out", "neg"):
        d[f"SQ_{k.upper()}"] = arr("int", [r[k] for r in SQ])
    for j in (0, 1):
        for a, nm in enumerate(("S", "A", "V")):
            d[f"SQ_C{j}{nm}"] = arr("int", [r["c"][j][a] if len(r["c"]) > j else (-1 if nm == "S" else 0) for r in SQ])
    d["SQ_LAB"] = arr("string", [r["label"] for r in SQ]); stats("SQ", SQ)
    CK.sort(key=lambda r: (r["k"], r["third"], r["last"]))
    for k in ("k", "third", "last"):
        d[f"CK_{k.upper()}"] = arr("int", [r[k] for r in CK])
    stats("CKH", CK, "high "); stats("CKL", CK, "low ")
    return d


# ------------------------------------------------------------------------------------------------ pine source
PINE = r'''// This Pine Script® code is subject to the terms of the Mozilla Public License 2.0 at https://mozilla.org/MPL/2.0/
// Session Odds - NQ Stats
// Live odds for the four NQ sessions (NY time): Asia 19:00-02:00, London 02:00-08:00, NY AM 08:00-12:00, NY PM 12:00-17:00.
// Generated by research/scripts/build_pine_session_odds.py in nq-futures-stats-research - edit that script, not this file.
//
// Laid out like NQ Statistical Mapper: session boxes, the prior session's levels on the chart with their odds, and a
// table with Level | Dev / OOT | Status (Hit ✓ teal, Pending yellow, Invalidated grey). Hover a row for its sample size
// and the condition behind it. Every rate is historical: dev = 2010-06 -> 2022, OOT = 2025-07-10 -> 2026-11-24.
//   Size forecast   expected range of the current (or next) session, with 50% / 80% bands and the call (small / normal /
//                   big) -> chance the session beats its usual size. Chart: session low + median and high - median.
//   Relative size   chance this session's range beats each earlier session today, given that session's size third.
//   Levels          for each prior-session level (high / low / mid / open / close), the strongest rule that applies now.
//   IB / Timing     first-hour (IB) breaks and where the high and low fall (halves) for every running window.
//   Day high / low  at 02:00 / 08:00 / 12:00: chance of a new day high / low later, from where price sits in the day.
// Use a 1-5 minute chart (1 minute matches the research exactly; session shapes are sampled from chart bars).
// Usual sizes, the last four session ratios, ATR and the size thirds are built from 60-minute data, so they work
// whatever history the chart has. If fewer than 100 sessions of 60-minute history load, the size thirds fall back to
// the research cut points as of {{SZ_ASOF}}.
//@version=5
indicator("Session Odds - NQ Stats", shorttitle="Sess Odds", overlay=true, max_lines_count=100, max_labels_count=100, max_boxes_count=200, max_bars_back=500)

// ============================================================================================ inputs
var g_SESS = "========= Trading Sessions =========="
showAsia   = input.bool(true, '', inline='asia', group=g_SESS)
nmAsia     = input.string('Asia', '', inline='asia', group=g_SESS)
colAsia    = input.color(color.rgb(255, 152, 0), '', inline='asia', group=g_SESS)
showLondon = input.bool(true, '', inline='lon', group=g_SESS)
nmLondon   = input.string('London', '', inline='lon', group=g_SESS)
colLondon  = input.color(color.rgb(33, 150, 243), '', inline='lon', group=g_SESS)
showNYAM   = input.bool(true, '', inline='nyam', group=g_SESS)
nmNYAM     = input.string('NY AM', '', inline='nyam', group=g_SESS)
colNYAM    = input.color(color.rgb(255, 0, 55), '', inline='nyam', group=g_SESS)
showNYPM   = input.bool(true, '', inline='nypm', group=g_SESS)
nmNYPM     = input.string('NY PM', '', inline='nypm', group=g_SESS)
colNYPM    = input.color(color.rgb(156, 39, 176), '', inline='nypm', group=g_SESS)
showBox    = input.bool(true, 'Session range boxes', group=g_SESS)
boxTransp  = input.int(88, 'Box transparency', minval=0, maxval=100, group=g_SESS)
showOutline = input.bool(true, 'Box outline', group=g_SESS)

var g_LVL = "========= Levels =========="
showPrev   = input.bool(true, 'Prior session High / Low / Mid (with odds)', group=g_LVL, tooltip='Drawn when a session starts, in the prior session\'s colour. The label shows the best matching odds (dev % / OOT %) and gets a ✓ when the level trades.')
showFcLines = input.bool(true, 'Forecast range targets', group=g_LVL, tooltip='Session low + forecast median range (above) and session high - forecast median range (below). Dotted = the 80% band\'s upper edge.')
fcCol      = input.color(color.rgb(255, 152, 0), 'Forecast colour', group=g_LVL)
showIB     = input.bool(true, 'Session IB High / Low (first hour)', group=g_LVL, tooltip='IB = the first hour of each session window, labelled with the session (e.g. NY PM IB = 12:00-13:00). The table also covers the NY 08-16 IB (08:00-09:00) and the RTH IB (09:30-10:30).')
ibCol      = input.color(color.teal, 'IB colour', group=g_LVL)
lineStyleIn = input.string('Dashed', 'Line style', options=['Solid', 'Dashed', 'Dotted'], group=g_LVL)
lineWidth  = input.int(1, 'Line width', minval=1, maxval=4, group=g_LVL)
lblSizeIn  = input.string('Small', 'Label size', options=['Tiny', 'Small', 'Normal'], group=g_LVL)

var g_TBL = "========= Statistics Table =========="
showTable  = input.bool(true, 'Show table', group=g_TBL)
tblPos     = input.string('Top Right', 'Position', options=['Top Right', 'Middle Right', 'Bottom Right', 'Top Left', 'Middle Left', 'Bottom Left'], group=g_TBL)
tblSize    = input.string('Small', 'Text size', options=['Tiny', 'Small', 'Normal'], group=g_TBL)
showFc     = input.bool(true, 'Size forecast', group=g_TBL)
showRel    = input.bool(true, 'Relative size', group=g_TBL)
showOdds   = input.bool(true, 'Prior session level odds', group=g_TBL)
showIBT    = input.bool(true, 'IB odds', group=g_TBL)
showHv     = input.bool(true, 'High / low timing (halves)', group=g_TBL)
showCk     = input.bool(true, 'Day high / low checkpoint', group=g_TBL)

var g_FLT = "========= Odds Filter =========="
minPct     = input.float(70, 'Min dev % and OOT %', minval=50, maxval=100, step=1, group=g_FLT, tooltip='A row shows only when both its dev (2010-2022) and OOT (Jul 2025 - Nov 2026) rate are at least this. Sequence rows are stored only at 70%+, so going below 70 adds IB, level-touch and timing rows only.')
minDevN    = input.int(100, 'Min dev sessions', minval=1, group=g_FLT)
minOotN    = input.int(30, 'Min OOT sessions', minval=1, group=g_FLT)
maxRows    = input.int(16, 'Max odds rows', minval=1, maxval=40, group=g_FLT)

// ============================================================================================ research constants
var string[] NAMES = array.from(nmAsia, nmLondon, nmNYAM, nmNYPM)
var int[] S_START  = array.from(1140, 120, 480, 720)
var int[] S_LEN    = array.from(420, 360, 240, 300)
var string[] SHAPES = array.from("early high, sell-off", "early low, rally", "late rally", "late sell-off", "rally, fade", "sell-off, recover")
var string[] SIZEW  = array.from("small", "normal", "big")
// IB windows: Asia, London, NY AM, NY PM, NY 08-16, RTH 09:30-16
var string[] W_NAME = array.from("Asia", "London", "NY AM", "NY PM", "NY 08-16", "RTH")
var int[] W_START   = array.from(1140, 120, 480, 720, 480, 570)
var int[] W_LEN     = array.from(420, 360, 240, 300, 480, 390)
var string[] IB_TXT  = array.from("Breaks IB high", "Breaks IB low", "Breaks either IB side", "Breaks both IB sides", "IB high breaks first", "IB low breaks first")
var string[] IB_NTXT = array.from("IB high holds", "IB low holds", "Stays inside the IB", "One IB side holds", "IB high not broken first", "IB low not broken first")
// window name for labels: the session names from the inputs, then NY 08-16 and RTH
wName(int w) => w < 4 ? array.get(NAMES, math.max(math.min(w, 3), 0)) : array.get(W_NAME, w)
var string[] HV_TXT  = array.from("High & low in opposite halves", "High & low both in 1st half")
var string[] HV_NTXT = array.from("High & low in the same half", "New high or low in 2nd half")

var float[] CEN0 = {{CEN0}}
var float[] CEN1 = {{CEN1}}
var float[] CEN2 = {{CEN2}}
var float[] CEN3 = {{CEN3}}
// forecast: per session const, log usual, log ATR %, lag1..lag4, gap %, Monday
var float[] FC_COEF = {{FC_COEF}}
// dev residual quantiles 10 / 25 / 50 / 75 / 90 per session
var float[] FC_Q    = {{FC_Q}}
var float[] FC_CUT  = {{FC_CUT}}
// share of sessions bigger than usual when the forecast called small / normal / big
var float[] FC_DEV  = {{FC_DEV}}
var int[]   FC_DEVN = {{FC_DEVN}}
var float[] FC_OOT  = {{FC_OOT}}
var int[]   FC_OOTN = {{FC_OOTN}}
var float[] SZ_Q1 = {{SZ_Q1}}
var float[] SZ_Q2 = {{SZ_Q2}}
var int[]   RL_LATER = {{RL_LATER}}
var int[]   RL_EARLIER = {{RL_EARLIER}}
var int[]   RL_SIZE = {{RL_SIZE}}
var float[] RL_DEVMED = {{RL_DEVMED}}
var float[] RL_OOTMED = {{RL_OOTMED}}
var float[] RL_DEVBIG = {{RL_DEVBIG}}
var float[] RL_OOTBIG = {{RL_OOTBIG}}
var int[]   RL_DEVN = {{RL_DEVN}}
var int[]   RL_OOTN = {{RL_OOTN}}
// IB rows: window, condition (0 any, 1 IB closed above mid, 2 below), outcome (1 high by close, 2 low, 3 either, 4 both, 5 high first, 6 low first), NOT
var int[]    IB_WIN = {{IB_WIN}}
var int[]    IB_COND = {{IB_COND}}
var int[]    IB_OUT = {{IB_OUT}}
var int[]    IB_NEG = {{IB_NEG}}
var string[] IB_LAB = {{IB_LAB}}
var float[]  IB_DEV = {{IB_DEV}}
var int[]    IB_DEVN = {{IB_DEVN}}
var float[]  IB_OOT = {{IB_OOT}}
var int[]    IB_OOTN = {{IB_OOTN}}
// noon-curve halves: window, outcome (1 high and low in opposite halves, 2 both in the 1st half), NOT
var int[]    HV_WIN = {{HV_WIN}}
var int[]    HV_OUT = {{HV_OUT}}
var int[]    HV_NEG = {{HV_NEG}}
var string[] HV_LAB = {{HV_LAB}}
var float[]  HV_DEV = {{HV_DEV}}
var int[]    HV_DEVN = {{HV_DEVN}}
var float[]  HV_OOT = {{HV_OOT}}
var int[]    HV_OOTN = {{HV_OOTN}}
// sequences and level touches: target session, outcome vs the previous session (1 takes high, 2 takes low,
// 11-15 touches high / low / mid / open / close), NOT, up to two conditions (session, attribute 1 shape 2 size 3 up 4 vs previous, value)
var int[]    SQ_TGT = {{SQ_TGT}}
var int[]    SQ_OUT = {{SQ_OUT}}
var int[]    SQ_NEG = {{SQ_NEG}}
var int[]    SQ_C0S = {{SQ_C0S}}
var int[]    SQ_C0A = {{SQ_C0A}}
var int[]    SQ_C0V = {{SQ_C0V}}
var int[]    SQ_C1S = {{SQ_C1S}}
var int[]    SQ_C1A = {{SQ_C1A}}
var int[]    SQ_C1V = {{SQ_C1V}}
var string[] SQ_LAB = {{SQ_LAB}}
var float[]  SQ_DEV = {{SQ_DEV}}
var int[]    SQ_DEVN = {{SQ_DEVN}}
var float[]  SQ_OOT = {{SQ_OOT}}
var int[]    SQ_OOTN = {{SQ_OOTN}}
// day checkpoints: k (1 = 02:00, 2 = 08:00, 3 = 12:00), price third of the day range (0 bottom, 1 middle, 2 top), last session (0 down, 1 up, 2 any)
var int[]   CK_K = {{CK_K}}
var int[]   CK_THIRD = {{CK_THIRD}}
var int[]   CK_LAST = {{CK_LAST}}
var float[] CKH_DEV = {{CKH_DEV}}
var int[]   CKH_DEVN = {{CKH_DEVN}}
var float[] CKH_OOT = {{CKH_OOT}}
var int[]   CKH_OOTN = {{CKH_OOTN}}
var float[] CKL_DEV = {{CKL_DEV}}
var int[]   CKL_DEVN = {{CKL_DEVN}}
var float[] CKL_OOT = {{CKL_OOT}}
var int[]   CKL_OOTN = {{CKL_OOTN}}

// ============================================================================================ helpers
TZ = "America/New_York"
sessOfMin(int m) => m >= 1140 or m < 120 ? 0 : m < 480 ? 1 : m < 720 ? 2 : m < 1020 ? 3 : -1

// linear-interpolated quantile, same as pandas' default
quant(float[] a, float p) =>
    int n = array.size(a)
    float r = na
    if n > 0
        b = array.copy(a)
        array.sort(b, order.ascending)
        float pos = (n - 1) * p
        int lo = int(math.floor(pos))
        int hi = math.min(lo + 1, n - 1)
        r := array.get(b, lo) + (array.get(b, hi) - array.get(b, lo)) * (pos - lo)
    r

pushN(float[] a, float v, int n) =>
    array.push(a, v)
    if array.size(a) > n
        array.shift(a)

pctTxt(float x) => na(x) ? "-" : str.tostring(x, "0.0") + "%"
ptsTxt(float x) => na(x) ? "-" : str.tostring(math.round(x))

// ============================================================================================ history (60-minute data)
// Per session: the last 20 ranges in % of the open (usual size = their median, needs 15), the last 250 range / ATR
// (size thirds, need 100), the chain of the last four session ratios (range % / usual), and the 14-day ATR of the
// futures day (18:00-17:00). Session ends are taken at the close of the session's last hour.
type SessHist
    float[] rp
    float[] ra
    float usual = na
    float q1 = na
    float q2 = na

hist() =>
    var SessHist[] H = array.from(SessHist.new(array.new_float(), array.new_float()), SessHist.new(array.new_float(), array.new_float()), SessHist.new(array.new_float(), array.new_float()), SessHist.new(array.new_float(), array.new_float()))
    var float[] lagR = array.new_float()
    var float[] lagT = array.new_float()
    var float[] trs = array.new_float()
    var float[] st = array.from(-1.0, 0.0, 0.0, 0.0, 0.0, 0.0)   // current session (-1 none), open, high, low, close, start time
    var float atr = na
    var float hdH = na
    var float hdL = na
    var float hdC = na
    var float hpdC = na
    var float lastC = na
    hr = hour(time, TZ)
    int hs = hr >= 19 or hr < 2 ? 0 : hr < 8 ? 1 : hr < 12 ? 2 : hr < 17 ? 3 : -1
    int lastHr = hs == 0 ? 1 : hs == 1 ? 7 : hs == 2 ? 11 : 16
    bool newDay = time_tradingday != time_tradingday[1]
    if newDay and not na(hdH)
        float tr = na(hpdC) ? hdH - hdL : math.max(hdH - hdL, math.abs(hdH - hpdC), math.abs(hdL - hpdC))
        pushN(trs, tr, 14)
        hpdC := hdC
        atr := array.size(trs) == 14 ? array.avg(trs) : na
        hdH := na
        hdL := na
    hdH := na(hdH) ? high : math.max(hdH, high)
    hdL := na(hdL) ? low : math.min(hdL, low)
    hdC := close
    bool gap = not na(time[1]) and time - time[1] > 3 * 3600000
    // up to two session ends per bar: the previous session (if it was not closed at its last hour) and this one
    for pass = 0 to 1
        int hcur = int(array.get(st, 0))
        bool endPrev = pass == 0 and hcur != -1 and (hs != hcur or gap)
        if pass == 1
            if hs != -1 and (hs != hcur or gap or hcur == -1)
                array.set(st, 0, hs), array.set(st, 1, open), array.set(st, 2, high), array.set(st, 3, low), array.set(st, 4, close), array.set(st, 5, time)
            else if hs != -1
                array.set(st, 2, math.max(array.get(st, 2), high)), array.set(st, 3, math.min(array.get(st, 3), low)), array.set(st, 4, close)
        bool endNow = pass == 1 and hs != -1 and hr == lastHr
        if endPrev or endNow
            int i = int(array.get(st, 0))
            float so = array.get(st, 1)
            float rng = array.get(st, 2) - array.get(st, 3)
            if rng > 0 and so > 0
                SessHist h = array.get(H, i)
                float rp = rng / so * 100
                float ratio = na(h.usual) ? na : rp / h.usual
                pushN(h.rp, rp, 20)
                h.usual := array.size(h.rp) >= 15 ? quant(h.rp, 0.5) : na
                if not na(atr) and atr > 0
                    pushN(h.ra, rng / atr, 250)
                    if array.size(h.ra) >= 100
                        h.q1 := quant(h.ra, 1.0 / 3)
                        h.q2 := quant(h.ra, 2.0 / 3)
                pushN(lagR, ratio, 4)
                pushN(lagT, array.get(st, 5), 4)
            lastC := array.get(st, 4)
            array.set(st, 0, -1.0)
    float u0 = array.get(H, 0).usual
    float u1 = array.get(H, 1).usual
    float u2 = array.get(H, 2).usual
    float u3 = array.get(H, 3).usual
    int nl = array.size(lagR)
    float r1 = na
    float r2 = na
    float r3 = na
    float r4 = na
    float tOld = na
    if nl >= 4
        r1 := array.get(lagR, nl - 1)
        r2 := array.get(lagR, nl - 2)
        r3 := array.get(lagR, nl - 3)
        r4 := array.get(lagR, nl - 4)
        tOld := array.get(lagT, 0)
    float a10 = array.get(H, 0).q1
    float a11 = array.get(H, 1).q1
    float a12 = array.get(H, 2).q1
    float a13 = array.get(H, 3).q1
    float a20 = array.get(H, 0).q2
    float a21 = array.get(H, 1).q2
    float a22 = array.get(H, 2).q2
    float a23 = array.get(H, 3).q2
    float atrNow = atr
    float lc = lastC
    // values as of the previous completed hour (no repainting)
    [atrNow[1], u0[1], u1[1], u2[1], u3[1], r1[1], r2[1], r3[1], r4[1], tOld[1], lc[1], a10[1], a11[1], a12[1], a13[1], a20[1], a21[1], a22[1], a23[1]]

[hATR, hU0, hU1, hU2, hU3, hR1, hR2, hR3, hR4, hTOld, hLastC, hQ10, hQ11, hQ12, hQ13, hQ20, hQ21, hQ22, hQ23] = request.security(syminfo.tickerid, "60", hist(), lookahead=barmerge.lookahead_on)
usualOf(int i) => i == 0 ? hU0 : i == 1 ? hU1 : i == 2 ? hU2 : hU3
q1Of(int i) =>
    float v = i == 0 ? hQ10 : i == 1 ? hQ11 : i == 2 ? hQ12 : hQ13
    na(v) ? array.get(SZ_Q1, i) : v
q2Of(int i) =>
    float v = i == 0 ? hQ20 : i == 1 ? hQ21 : i == 2 ? hQ22 : hQ23
    na(v) ? array.get(SZ_Q2, i) : v
sizeOf(float rngAtr, float q1, float q2) => na(rngAtr) ? -1 : rngAtr < q1 ? 0 : rngAtr > q2 ? 2 : 1

// ============================================================================================ chart state
int tfMin = int(timeframe.in_seconds() / 60)
bool tfOk = timeframe.isintraday and tfMin >= 1 and tfMin <= 60
int mod = hour(time, TZ) * 60 + minute(time, TZ)
int s = sessOfMin(mod)
int si = math.max(s, 0)                    // safe array index (Pine evaluates both sides of 'and' / '?:')
int el = s == -1 ? -1 : (mod - array.get(S_START, math.max(s, 0)) + 1440) % 1440
bool bigGap = not na(time[1]) and time - time[1] > 3 * 3600000

// today (futures day, Asia open -> NY PM close); index = session
var float[] dO = array.new_float(4, na)
var float[] dH = array.new_float(4, na)
var float[] dL = array.new_float(4, na)
var float[] dC = array.new_float(4, na)
var int[] dTH = array.new_int(4, -1)       // elapsed minute of the first bar at the high / low
var int[] dTL = array.new_int(4, -1)
var int[] dShape = array.new_int(4, -1)
var int[] dSize = array.new_int(4, -1)
var int[] dUp = array.new_int(4, -1)
var int[] dVs = array.new_int(4, -1)
var bool[] dDone = array.new_bool(4, false)
var float[] dQ1 = array.new_float(4, na)
var float[] dQ2 = array.new_float(4, na)
var float[] dFcMed = array.new_float(4, na)
// previous day's NY PM
var float pmH = na
var float pmL = na
var float pmO = na
var float pmC = na
var float dayATR = na
var int cur = -1
var float[] pts = array.new_float(25, na)
// checkpoint
var int ckK = 0
var int ckThird = -1
var int ckUp = -1
var float ckHi = na
var float ckLo = na
var float dayHi = na
var float dayLo = na

prevH(int t) => t == 0 ? pmH : array.get(dH, math.max(t - 1, 0))
prevL(int t) => t == 0 ? pmL : array.get(dL, math.max(t - 1, 0))
prevO(int t) => t == 0 ? pmO : array.get(dO, math.max(t - 1, 0))
prevC(int t) => t == 0 ? pmC : array.get(dC, math.max(t - 1, 0))

edgeOf(int i, int j) => int(math.floor(j * array.get(S_LEN, i) / 24.0)) - 1

nearestShape(int i, float lo, float rng) =>
    float[] c = i == 0 ? CEN0 : i == 1 ? CEN1 : i == 2 ? CEN2 : CEN3
    float best = na
    int bi = -1
    for g = 0 to 5
        float d = 0.0
        for j = 0 to 24
            float p = array.get(pts, j)
            float y = (nz(p, array.get(pts, 0)) - lo) / rng
            d += math.pow(y - array.get(c, g * 25 + j), 2)
        if na(best) or d < best
            best := d
            bi := g
    bi

finalize(int i) =>
    float h = array.get(dH, i)
    float l = array.get(dL, i)
    if not na(h) and h > l
        array.set(dShape, i, nearestShape(i, l, h - l))
        array.set(dSize, i, sizeOf(na(dayATR) ? na : (h - l) / dayATR, array.get(dQ1, i), array.get(dQ2, i)))
        array.set(dUp, i, array.get(dC, i) > array.get(dO, i) ? 1 : 0)
        float ph = prevH(i)
        float pl = prevL(i)
        if not na(ph)
            array.set(dVs, i, h > ph and l < pl ? 3 : h > ph ? 1 : l < pl ? 2 : 0)
    array.set(dDone, i, true)

// 1) close the previous session
if cur != -1
    if not array.get(dDone, cur) and (s != cur or bigGap)
        finalize(cur)

// 2) a new session starts
bool newSess = tfOk and s != -1 and (s != cur or bigGap)
if newSess
    if s == 0
        pmH := array.get(dH, 3), pmL := array.get(dL, 3), pmO := array.get(dO, 3), pmC := array.get(dC, 3)
        for i = 0 to 3
            array.set(dO, i, na), array.set(dH, i, na), array.set(dL, i, na), array.set(dC, i, na)
            array.set(dTH, i, -1), array.set(dTL, i, -1), array.set(dShape, i, -1), array.set(dSize, i, -1)
            array.set(dUp, i, -1), array.set(dVs, i, -1), array.set(dDone, i, false), array.set(dFcMed, i, na)
        ckK := 0, dayHi := na, dayLo := na
    else
        // checkpoint at 02:00 / 08:00 / 12:00: where price is in the day's range so far, and the last session's direction
        float c0 = array.get(dC, s - 1)
        if not na(dayHi) and not na(c0) and dayHi > dayLo
            float pos = (c0 - dayLo) / (dayHi - dayLo)
            ckK := s
            ckThird := pos < 1.0 / 3 ? 0 : pos > 2.0 / 3 ? 2 : 1
            float ref = s == 1 ? array.get(dO, 0) : array.get(dC, math.max(s - 2, 0))
            ckUp := na(ref) ? -1 : c0 > ref ? 1 : 0
            ckHi := dayHi
            ckLo := dayLo
    cur := s
    dayATR := hATR
    array.set(dDone, s, false)
    array.set(dO, s, open), array.set(dH, s, high), array.set(dL, s, low), array.set(dC, s, close)
    array.set(dTH, s, el), array.set(dTL, s, el)
    array.set(dQ1, s, q1Of(s)), array.set(dQ2, s, q2Of(s))
    array.fill(pts, na)
    array.set(pts, 0, open)
else if tfOk and s != -1 and s == cur and not array.get(dDone, si)
    if high > array.get(dH, s)
        array.set(dH, s, high), array.set(dTH, s, el)
    if low < array.get(dL, s)
        array.set(dL, s, low), array.set(dTL, s, el)
    array.set(dC, s, close)

// 3) path points: close of the last bar that ends at or before each of the 24 edges (as the research does on 1-minute bars)
if tfOk and s != -1 and s == cur and not array.get(dDone, si)
    int barEnd = el + tfMin - 1
    for j = 1 to 24
        if barEnd <= edgeOf(s, j)
            array.set(pts, j, close)
    dayHi := na(dayHi) ? high : math.max(dayHi, high)
    dayLo := na(dayLo) ? low : math.min(dayLo, low)
    if el + tfMin >= array.get(S_LEN, s) and barstate.isconfirmed
        finalize(s)

// ============================================================================================ IB trackers
var int[] wState = array.new_int(6, 0)       // 0 off, 1 building IB, 2 after IB
var float[] wH = array.new_float(6, na)
var float[] wL = array.new_float(6, na)
var float[] wC = array.new_float(6, na)
var int[] wOk = array.new_int(6, -1)
var int[] wSide = array.new_int(6, 0)        // 1 IB closed above mid, 2 below, 0 at mid
var bool[] wUp = array.new_bool(6, false)
var bool[] wDn = array.new_bool(6, false)
var int[] wFirst = array.new_int(6, 0)       // 1 high, 2 low, 3 same bar
var float[] wSH = array.new_float(6, na)     // window high / low and first bars at them (noon-curve halves)
var float[] wSL = array.new_float(6, na)
var int[] wTH = array.new_int(6, -1)
var int[] wTL = array.new_int(6, -1)
var int[] wEl = array.new_int(6, -1)
float tick = syminfo.mintick
if tfOk
    for w = 0 to 5
        int we = (mod - array.get(W_START, w) + 1440) % 1440
        bool inW = we < array.get(W_LEN, w)
        int stt = array.get(wState, w)
        bool start = inW and (stt == 0 or we < array.get(wEl, w) or bigGap)
        if not inW
            array.set(wState, w, 0)
        else
            if start
                array.set(wState, w, 1), array.set(wH, w, high), array.set(wL, w, low), array.set(wC, w, close)
                array.set(wOk, w, -1), array.set(wUp, w, false), array.set(wDn, w, false), array.set(wFirst, w, 0)
                array.set(wSH, w, high), array.set(wSL, w, low), array.set(wTH, w, we), array.set(wTL, w, we)
            else
                if high > array.get(wSH, w)
                    array.set(wSH, w, high), array.set(wTH, w, we)
                if low < array.get(wSL, w)
                    array.set(wSL, w, low), array.set(wTL, w, we)
                if we < 60
                    array.set(wH, w, math.max(array.get(wH, w), high)), array.set(wL, w, math.min(array.get(wL, w), low)), array.set(wC, w, close)
                else
                    float ih = array.get(wH, w)
                    float il = array.get(wL, w)
                    if array.get(wState, w) == 1
                        array.set(wState, w, 2)
                        array.set(wOk, w, open <= ih and open >= il and ih > il ? 1 : 0)
                        float mid = (ih + il) / 2
                        array.set(wSide, w, array.get(wC, w) > mid ? 1 : array.get(wC, w) < mid ? 2 : 0)
                    bool u = high >= ih + tick
                    bool d = low <= il - tick
                    if array.get(wFirst, w) == 0 and (u or d)
                        array.set(wFirst, w, u and d ? 3 : u ? 1 : 2)
                    if u
                        array.set(wUp, w, true)
                    if d
                        array.set(wDn, w, true)
            array.set(wEl, w, we)

// ============================================================================================ size forecast
int fcS = s != -1 ? s : mod >= 1020 and mod < 1140 ? 0 : -1
float fcOpen = na
float fcUsual = na
if fcS != -1
    fcOpen := s == fcS and not na(array.get(dO, si)) ? array.get(dO, si) : close
    fcUsual := usualOf(fcS)
float fcAtrPct = na(hATR) or na(fcOpen) ? na : hATR / fcOpen * 100
bool lagsOk = not na(hR4) and hR1 > 0 and hR2 > 0 and hR3 > 0 and hR4 > 0 and not na(hTOld) and (time - hTOld) <= 5.5 * 86400000
float fcPred = na
if fcS != -1 and not na(fcUsual) and not na(fcAtrPct) and lagsOk
    int b = fcS * 9
    fcPred := array.get(FC_COEF, b) + array.get(FC_COEF, b + 1) * math.log(fcUsual) + array.get(FC_COEF, b + 2) * math.log(fcAtrPct)
    fcPred += array.get(FC_COEF, b + 3) * math.log(hR1) + array.get(FC_COEF, b + 4) * math.log(hR2) + array.get(FC_COEF, b + 5) * math.log(hR3) + array.get(FC_COEF, b + 6) * math.log(hR4)
    if fcS == 0
        float pc = na(pmC) ? hLastC : pmC
        float gapPct = na(pc) ? 0.0 : math.abs(fcOpen - pc) / fcOpen * 100
        bool monday = dayofweek(time_tradingday, "UTC") == dayofweek.monday
        fcPred += array.get(FC_COEF, b + 7) * gapPct + array.get(FC_COEF, b + 8) * (monday ? 1.0 : 0.0)
fcPts(float q) => na(fcPred) ? na : math.exp(fcPred + q) / 100 * fcOpen
qOf(int k) => array.get(FC_Q, math.max(fcS, 0) * 5 + k)
float fcMed = fcPts(qOf(2))
float fc25 = fcPts(qOf(1))
float fc75 = fcPts(qOf(3))
float fc10 = fcPts(qOf(0))
float fc90 = fcPts(qOf(4))
int fcCall = -1
if not na(fcPred)
    float mult = math.exp(fcPred) / fcUsual
    fcCall := mult < array.get(FC_CUT, fcS * 2) ? 0 : mult > array.get(FC_CUT, fcS * 2 + 1) ? 2 : 1
if s != -1 and s == cur and na(array.get(dFcMed, si))
    array.set(dFcMed, s, fcMed)

// ============================================================================================ odds lookup
passes(float dv, int dn, float ov, int on) => dv >= minPct and ov >= minPct and dn >= minDevN and on >= minOotN
score(float dv, float ov) => math.min(dv, ov)
pct0(float x) => na(x) ? "-" : str.tostring(x, "0") + "%"
dvo(float dv, float ov) => pct0(dv) + " / " + pct0(ov)
nTip(int dn, int on) => "dev n " + str.tostring(dn) + " · OOT n " + str.tostring(on)
pxTxt(float x) => na(x) ? "-" : str.tostring(x, format.mintick)

condOk(int cs, int ca, int cv) =>
    bool ok = true
    if cs >= 0
        int v = ca == 1 ? array.get(dShape, cs) : ca == 2 ? array.get(dSize, cs) : ca == 3 ? array.get(dUp, cs) : array.get(dVs, cs)
        ok := array.get(dDone, cs) and v == cv
    ok

// best applicable sequence / level rule per outcome for the current session: key = outcome * 2 + NOT
var int[] sqBest = array.new_int(32, -1)
array.fill(sqBest, -1)
if s != -1 and s == cur
    for k = 0 to array.size(SQ_TGT) - 1
        if array.get(SQ_TGT, k) == s and passes(array.get(SQ_DEV, k), array.get(SQ_DEVN, k), array.get(SQ_OOT, k), array.get(SQ_OOTN, k)) and condOk(array.get(SQ_C0S, k), array.get(SQ_C0A, k), array.get(SQ_C0V, k)) and condOk(array.get(SQ_C1S, k), array.get(SQ_C1A, k), array.get(SQ_C1V, k))
            int key = array.get(SQ_OUT, k) * 2 + array.get(SQ_NEG, k)
            int b = array.get(sqBest, key)
            if b == -1
                array.set(sqBest, key, k)
            else if score(array.get(SQ_DEV, k), array.get(SQ_OOT, k)) > score(array.get(SQ_DEV, b), array.get(SQ_OOT, b))
                array.set(sqBest, key, k)

// level of an outcome vs the prior session, and whether it has traded
lvlOf(int o) =>
    float ph = prevH(si)
    float pl = prevL(si)
    o == 1 or o == 11 ? ph : o == 2 or o == 12 ? pl : o == 13 ? (ph + pl) / 2 : o == 14 ? prevO(si) : prevC(si)
sqHit(int o) =>
    float h = array.get(dH, si)
    float l = array.get(dL, si)
    float lev = lvlOf(o)
    o == 1 ? h > lev : o == 2 ? l < lev : (l <= lev and h >= lev)
lvlWord(int o) => o == 1 or o == 11 ? "High" : o == 2 or o == 12 ? "Low" : o == 13 ? "Mid" : o == 14 ? "Open" : "Close"
sqText(int o, bool neg, string pn) =>
    string verb = o <= 2 ? (neg ? "Won't take " : "Takes ") : (neg ? "Won't touch " : "Touches ")
    verb + pn + " " + lvlWord(o)
// short odds text for a chart label: the best rule for a level (outcome a = take, b = touch)
lvlOdds(int a, int b) =>
    string t = ""
    float best = na
    for o in array.from(a, b)
        if o > 0
            for ng = 0 to 1
                int k = array.get(sqBest, o * 2 + ng)
                if k >= 0
                    float sc = score(array.get(SQ_DEV, k), array.get(SQ_OOT, k))
                    if na(best) or sc > best
                        best := sc
                        t := (ng == 1 ? "hold " : o <= 2 ? "take " : "touch ") + dvo(array.get(SQ_DEV, k), array.get(SQ_OOT, k))
    t

// ============================================================================================ drawing
lnStyle = lineStyleIn == 'Solid' ? line.style_solid : lineStyleIn == 'Dotted' ? line.style_dotted : line.style_dashed
lblSz = lblSizeIn == 'Tiny' ? size.tiny : lblSizeIn == 'Normal' ? size.normal : size.small
sessCol(int i) => i == 0 ? colAsia : i == 1 ? colLondon : i == 2 ? colNYAM : colNYPM
sessOn(int i) => i == 0 ? showAsia : i == 1 ? showLondon : i == 2 ? showNYAM : showNYPM
int pv = s == 0 ? 3 : math.max(s - 1, 0)          // prior session
bool live = tfOk and s != -1 and s == cur and not array.get(dDone, si)

newLbl(float y, string txt, color c) => label.new(bar_index, y, txt, style=label.style_label_left, color=color.new(c, 100), textcolor=c, size=lblSz, textalign=text.align_left, text_font_family=font.family_monospace)
newLn(float y, color c, string st) => line.new(bar_index, y, bar_index, y, color=c, style=st, width=lineWidth)

// session box
var int sBar = na
var box bxCur = na
if newSess
    sBar := bar_index
    bxCur := na
    if showBox and sessOn(s)
        bxCur := box.new(bar_index, high, bar_index, low, bgcolor=color.new(sessCol(s), boxTransp), border_color=showOutline ? sessCol(s) : na, border_style=line.style_dotted, text=array.get(NAMES, s), text_color=color.new(sessCol(s), 30), text_size=size.small, text_halign=text.align_left, text_valign=text.align_top)
if live and not na(bxCur)
    box.set_top(bxCur, array.get(dH, si))
    box.set_bottom(bxCur, array.get(dL, si))
    box.set_right(bxCur, bar_index)

// prior-session levels: High / Low / Mid always, Open / Close when a rule for them passes the filter
var line[] pvLn = array.new_line(5)
var label[] pvLb = array.new_label(5)
var float[] pvY = array.new_float(5, na)
if newSess
    for j = 0 to 4
        line.delete(array.get(pvLn, j))
        label.delete(array.get(pvLb, j))
        array.set(pvLn, j, line(na))
        array.set(pvLb, j, label(na))
        array.set(pvY, j, na)
    if showPrev and sessOn(s) and not na(prevH(s))
        array.set(pvY, 0, prevH(s)), array.set(pvY, 1, prevL(s)), array.set(pvY, 2, (prevH(s) + prevL(s)) / 2)
        array.set(pvY, 3, prevO(s)), array.set(pvY, 4, prevC(s))
        for j = 0 to 4
            bool want = j < 3 or array.get(sqBest, (11 + j) * 2) >= 0 or array.get(sqBest, (11 + j) * 2 + 1) >= 0
            if want and not na(array.get(pvY, j))
                array.set(pvLn, j, newLn(array.get(pvY, j), sessCol(pv), j == 2 ? line.style_dotted : lnStyle))
                array.set(pvLb, j, newLbl(array.get(pvY, j), "", sessCol(pv)))
if live
    string pn = array.get(NAMES, pv)
    for j = 0 to 4
        line ln = array.get(pvLn, j)
        if not na(ln)
            line.set_x2(ln, bar_index)
            label lb = array.get(pvLb, j)
            label.set_x(lb, bar_index)
            int oT = j == 0 ? 1 : j == 1 ? 2 : 0      // "takes" outcome (high / low only)
            int oC = 11 + j                            // "touches" outcome
            bool hit = j == 0 ? array.get(dH, si) >= array.get(pvY, j) : j == 1 ? array.get(dL, si) <= array.get(pvY, j) : (array.get(dL, si) <= array.get(pvY, j) and array.get(dH, si) >= array.get(pvY, j))
            string odds = lvlOdds(oT, oC)
            label.set_text(lb, pn + " " + lvlWord(oC) + (odds == "" ? "" : ": " + odds) + (hit ? " ✓" : ""))
            if hit
                line.set_color(ln, color.new(sessCol(pv), 60))
                label.set_textcolor(lb, color.new(sessCol(pv), 40))

// forecast range targets
var line[] fcLn = array.new_line(4)
var label[] fcLb = array.new_label(4)
if newSess
    for j = 0 to 3
        line.delete(array.get(fcLn, j))
        label.delete(array.get(fcLb, j))
        array.set(fcLn, j, line(na))
        array.set(fcLb, j, label(na))
if showFcLines and live and sessOn(s) and not na(array.get(dFcMed, si))
    float med = array.get(dFcMed, si)
    float r90 = med * math.exp(qOf(4) - qOf(2))
    float lo = array.get(dL, si)
    float hi = array.get(dH, si)
    float rr = hi - lo
    float[] ys = array.from(lo + med, hi - med, lo + r90, hi - r90)
    for j = 0 to 3
        if na(array.get(fcLn, j))
            array.set(fcLn, j, newLn(array.get(ys, j), fcCol, j < 2 ? line.style_solid : line.style_dotted))
            array.set(fcLb, j, newLbl(array.get(ys, j), "", fcCol))
        line ln = array.get(fcLn, j)
        line.set_y1(ln, array.get(ys, j)), line.set_y2(ln, array.get(ys, j)), line.set_x2(ln, bar_index)
        bool done = rr >= (j < 2 ? med : r90)
        label lb = array.get(fcLb, j)
        label.set_xy(lb, bar_index, array.get(ys, j))
        label.set_text(lb, (j < 2 ? "Fcst median " : "Fcst 80% max ") + (j % 2 == 0 ? "↑ " : "↓ ") + str.tostring(math.round(j < 2 ? med : r90)) + " pts" + (done ? " ✓" : ""))
        label.set_textcolor(lb, done ? color.new(fcCol, 50) : fcCol)

// IB high / low of the current session
var line ibH = na
var line ibL = na
var label ibHL = na
var label ibLL = na
if newSess
    line.delete(ibH), line.delete(ibL), label.delete(ibHL), label.delete(ibLL)
    ibH := na, ibL := na, ibHL := na, ibLL := na
if showIB and live and sessOn(s) and array.get(wState, si) == 2
    if na(ibH)
        ibH := newLn(array.get(wH, si), ibCol, lnStyle)
        ibL := newLn(array.get(wL, si), ibCol, lnStyle)
        ibHL := newLbl(array.get(wH, si), "", ibCol)
        ibLL := newLbl(array.get(wL, si), "", ibCol)
        line.set_x1(ibH, sBar), line.set_x1(ibL, sBar)
    line.set_x2(ibH, bar_index), line.set_x2(ibL, bar_index)
    label.set_x(ibHL, bar_index), label.set_x(ibLL, bar_index)
    label.set_text(ibHL, array.get(NAMES, si) + " IB High" + (array.get(wUp, si) ? " ✓ broken" : ""))
    label.set_text(ibLL, array.get(NAMES, si) + " IB Low" + (array.get(wDn, si) ? " ✓ broken" : ""))

// ============================================================================================ table
tPos = tblPos == 'Top Right' ? position.top_right : tblPos == 'Middle Right' ? position.middle_right : tblPos == 'Bottom Right' ? position.bottom_right : tblPos == 'Top Left' ? position.top_left : tblPos == 'Middle Left' ? position.middle_left : position.bottom_left
tSz = tblSize == 'Tiny' ? size.tiny : tblSize == 'Normal' ? size.normal : size.small
HDR_BG = color.rgb(64, 64, 64)
SUB_BG = color.rgb(96, 96, 96)
CELL_BG = color.white
CELL_TX = color.rgb(32, 32, 32)
MAXR = 70
// status codes: 0 plain, 1 hit (teal), 2 pending (yellow), 3 invalidated (grey)
stBg(int c) => c == 1 ? color.teal : c == 2 ? color.yellow : CELL_BG
stTx(int c) => c == 1 ? color.white : c == 3 ? color.rgb(160, 160, 160) : CELL_TX

hdrRow(table t, int r, string txt) =>
    if r < MAXR
        table.cell(t, 0, r, txt, bgcolor=HDR_BG, text_color=color.white, text_size=tSz, text_font_family=font.family_monospace)
        table.merge_cells(t, 0, r, 2, r)
    r + 1
noteRow(table t, int r, string txt, string tip) =>
    if r < MAXR
        table.cell(t, 0, r, txt, bgcolor=CELL_BG, text_color=CELL_TX, text_size=tSz, text_halign=text.align_left, text_font_family=font.family_monospace, tooltip=tip)
        table.merge_cells(t, 0, r, 2, r)
    r + 1
subRow(table t, int r, string a, string b, string c) =>
    if r < MAXR
        table.cell(t, 0, r, a, bgcolor=SUB_BG, text_color=color.white, text_size=tSz, text_halign=text.align_left, text_font_family=font.family_monospace)
        table.cell(t, 1, r, b, bgcolor=SUB_BG, text_color=color.white, text_size=tSz, text_font_family=font.family_monospace)
        table.cell(t, 2, r, c, bgcolor=SUB_BG, text_color=color.white, text_size=tSz, text_font_family=font.family_monospace)
    r + 1
row3(table t, int r, string a, string b, string st, int code, string tip) =>
    if r < MAXR
        table.cell(t, 0, r, a, bgcolor=CELL_BG, text_color=code == 3 ? color.rgb(160, 160, 160) : CELL_TX, text_size=tSz, text_halign=text.align_left, text_font_family=font.family_monospace, tooltip=tip)
        table.cell(t, 1, r, b, bgcolor=CELL_BG, text_color=code == 3 ? color.rgb(160, 160, 160) : CELL_TX, text_size=tSz, text_font_family=font.family_monospace, tooltip=tip)
        table.cell(t, 2, r, st, bgcolor=stBg(code), text_color=stTx(code), text_size=tSz, text_font_family=font.family_monospace, tooltip=tip)
    r + 1
// status of a yes / no rule: hit = the event has happened; fin = it can no longer change
ruleSt(bool hit, bool neg, bool fin) => neg ? (hit ? "Invalidated" : fin ? "Held ✓" : "Holding") : (hit ? "Hit ✓" : fin ? "Missed" : "Pending")
ruleCode(bool hit, bool neg, bool fin) => neg ? (hit ? 3 : fin ? 1 : 2) : (hit ? 1 : fin ? 3 : 2)

var table T = na
if barstate.islast and showTable
    table.delete(T)
    T := table.new(tPos, 3, MAXR, border_width=1, border_color=color.rgb(64, 64, 64), bgcolor=CELL_BG)
    int r = 0
    if not tfOk
        r := hdrRow(T, r, "━━━ SESSION ODDS ━━━")
        r := noteRow(T, r, "Use an intraday chart of 60 min or less (1-5 min best)", "")
    else
        bool inSess = s != -1 and s == cur
        string sn = fcS == -1 ? "-" : array.get(NAMES, math.max(fcS, 0))
        r := hdrRow(T, r, inSess ? "━━━ " + str.upper(sn) + " SESSION ━━━" : "━━━ NEXT: " + str.upper(sn) + " ━━━")
        float rr = inSess ? array.get(dH, si) - array.get(dL, si) : na
        if inSess
            int third = sizeOf(na(dayATR) ? na : rr / dayATR, array.get(dQ1, si), array.get(dQ2, si))
            r := row3(T, r, "Range so far", str.tostring(math.round(rr)) + " pts", third >= 0 ? str.upper(array.get(SIZEW, math.max(third, 0))) : "-", 0, "Size third = range / ATR vs this session's last 250 (small / normal / big). It can only grow until the close.")
        // ---- size forecast
        if showFc and fcS != -1
            r := hdrRow(T, r, "━━━ SIZE FORECAST ━━━")
            if na(fcPred)
                r := noteRow(T, r, "Needs ~20 sessions of 60-min history", "")
            else
                r := subRow(T, r, "Range", "Points", "Status")
                bool isNow = inSess and fcS == s
                float medFix = isNow and not na(array.get(dFcMed, si)) ? array.get(dFcMed, si) : fcMed
                r := row3(T, r, "Median", str.tostring(math.round(medFix)), isNow ? (rr >= medFix ? "Reached ✓" : str.tostring(math.round(rr / medFix * 100)) + "% done") : "", isNow ? (rr >= medFix ? 1 : 2) : 0, "Half of dev sessions with this forecast were bigger, half smaller.")
                r := row3(T, r, "Likely (50%)", ptsTxt(fc25) + "-" + ptsTxt(fc75), "", 0, "Half of dev sessions landed inside this band.")
                r := row3(T, r, "Wide (80%)", ptsTxt(fc10) + "-" + ptsTxt(fc90), "", 0, "Four in five dev sessions landed inside this band.")
                int k = fcS * 3 + math.max(fcCall, 0)
                r := subRow(T, r, "Called " + str.upper(array.get(SIZEW, math.max(fcCall, 0))), "Dev / OOT", "Status")
                bool bigger = isNow and rr / array.get(dO, si) * 100 > fcUsual
                r := row3(T, r, "Beats usual (" + ptsTxt(fcUsual / 100 * fcOpen) + ")", dvo(array.get(FC_DEV, k), array.get(FC_OOT, k)), isNow ? (bigger ? "Hit ✓" : "Pending") : "", isNow ? (bigger ? 1 : 2) : 0, "Usual = median of this session's last 20 ranges. Share of sessions bigger than usual when the forecast called it " + array.get(SIZEW, math.max(fcCall, 0)) + ". " + nTip(array.get(FC_DEVN, k), array.get(FC_OOTN, k)))
        // ---- relative size
        if showRel and inSess and s > 0
            bool got = false
            for k = 0 to array.size(RL_LATER) - 1
                int e = array.get(RL_EARLIER, k)
                if array.get(RL_LATER, k) == s and array.get(dDone, e) and array.get(dSize, e) == array.get(RL_SIZE, k)
                    if not got
                        r := hdrRow(T, r, "━━━ RELATIVE SIZE ━━━")
                        r := subRow(T, r, "Bigger than", "Dev / OOT", "Status")
                        got := true
                    float er = array.get(dH, e) - array.get(dL, e)
                    bool big = rr > er
                    r := row3(T, r, array.get(NAMES, e) + " " + str.tostring(math.round(er)) + " (" + array.get(SIZEW, array.get(RL_SIZE, k)) + ")", dvo(array.get(RL_DEVBIG, k), array.get(RL_OOTBIG, k)), big ? "Hit ✓" : "Pending", big ? 1 : 2, "Typical " + array.get(NAMES, s) + " range = " + str.tostring(array.get(RL_DEVMED, k), "0.00") + "x " + array.get(NAMES, e) + " ≈ " + str.tostring(math.round(er * array.get(RL_DEVMED, k))) + " pts (OOT " + str.tostring(array.get(RL_OOTMED, k), "0.00") + "x). " + nTip(array.get(RL_DEVN, k), array.get(RL_OOTN, k)))
        int shown = 0
        // ---- prior session level odds
        if showOdds and inSess and not na(prevH(s))
            string pn = array.get(NAMES, pv)
            bool got = false
            for o in array.from(1, 11, 2, 12, 13, 14, 15)
                for ng = 0 to 1
                    int k = array.get(sqBest, o * 2 + ng)
                    if k >= 0 and shown < maxRows
                        if not got
                            r := hdrRow(T, r, "━━━ " + str.upper(pn) + " LEVELS ━━━")
                            r := subRow(T, r, "Level", "Dev / OOT", "Status")
                            got := true
                        bool hit = sqHit(o)
                        r := row3(T, r, sqText(o, ng == 1, pn), dvo(array.get(SQ_DEV, k), array.get(SQ_OOT, k)), ruleSt(hit, ng == 1, false), ruleCode(hit, ng == 1, false), "Level " + pxTxt(lvlOf(o)) + " · when: " + array.get(SQ_LAB, k) + " · " + nTip(array.get(SQ_DEVN, k), array.get(SQ_OOTN, k)))
                        shown += 1
        // ---- IB odds (every window past its first hour)
        if showIBT
            for w = 0 to 5
                if array.get(wState, w) == 2 and array.get(wOk, w) == 1
                    int[] best = array.new_int(14, -1)
                    for k = 0 to array.size(IB_WIN) - 1
                        int c = array.get(IB_COND, k)
                        if array.get(IB_WIN, k) == w and (c == 0 or c == array.get(wSide, w)) and passes(array.get(IB_DEV, k), array.get(IB_DEVN, k), array.get(IB_OOT, k), array.get(IB_OOTN, k))
                            int key = array.get(IB_OUT, k) * 2 + array.get(IB_NEG, k)
                            int b = array.get(best, key)
                            if b == -1
                                array.set(best, key, k)
                            else if score(array.get(IB_DEV, k), array.get(IB_OOT, k)) > score(array.get(IB_DEV, b), array.get(IB_OOT, b))
                                array.set(best, key, k)
                    bool got = false
                    for key = 2 to 13
                        int k = array.get(best, key)
                        if k >= 0 and shown < maxRows
                            if not got
                                r := hdrRow(T, r, "━━━ " + str.upper(wName(w)) + " IB ━━━")
                                r := subRow(T, r, "Range " + pxTxt(array.get(wL, w)) + "-" + pxTxt(array.get(wH, w)), "Dev / OOT", "Status")
                                got := true
                            int o = array.get(IB_OUT, k)
                            bool neg = array.get(IB_NEG, k) == 1
                            bool u = array.get(wUp, w)
                            bool d = array.get(wDn, w)
                            int f1 = array.get(wFirst, w)
                            bool hit = o == 1 ? u : o == 2 ? d : o == 3 ? (u or d) : o == 4 ? (u and d) : o == 5 ? f1 == 1 : f1 == 2
                            bool fin = (o == 5 or o == 6) and f1 != 0
                            string txt = str.replace_all(neg ? array.get(IB_NTXT, o - 1) : array.get(IB_TXT, o - 1), "IB", wName(w) + " IB")
                            r := row3(T, r, txt, dvo(array.get(IB_DEV, k), array.get(IB_OOT, k)), ruleSt(hit, neg, fin), ruleCode(hit, neg, fin), "When: " + array.get(IB_LAB, k) + " · by the window's close · " + nTip(array.get(IB_DEVN, k), array.get(IB_OOTN, k)))
                            shown += 1
        // ---- high / low timing (halves of each running window)
        if showHv
            for w = 0 to 5
                if array.get(wState, w) >= 1
                    int half = int(math.floor(array.get(W_LEN, w) / 2))
                    bool h1 = array.get(wTH, w) < half
                    bool l1 = array.get(wTL, w) < half
                    bool inSecond = array.get(wEl, w) >= half
                    bool got = false
                    for k = 0 to array.size(HV_WIN) - 1
                        if array.get(HV_WIN, k) == w and shown < maxRows and passes(array.get(HV_DEV, k), array.get(HV_DEVN, k), array.get(HV_OOT, k), array.get(HV_OOTN, k))
                            if not got
                                r := hdrRow(T, r, "━━━ " + str.upper(wName(w)) + " TIMING ━━━")
                                r := subRow(T, r, "High / low", "Dev / OOT", "Status")
                                got := true
                            int o = array.get(HV_OUT, k)
                            bool neg = array.get(HV_NEG, k) == 1
                            // o 1: high and low in opposite halves (can change until the close)
                            // o 2: both in the 1st half (fails for good once a new extreme prints in the 2nd half)
                            bool sofar = o == 1 ? (h1 != l1) : (h1 and l1)
                            bool yes = neg ? not sofar : sofar
                            bool fin = o == 2 and inSecond and not sofar
                            string st = not inSecond ? "1st half" : fin ? (neg ? "Hit ✓" : "Invalidated") : yes ? "So far ✓" : "Pending"
                            int code = not inSecond ? 2 : fin ? (neg ? 1 : 3) : yes ? 1 : 2
                            r := row3(T, r, neg ? array.get(HV_NTXT, o - 1) : array.get(HV_TXT, o - 1), dvo(array.get(HV_DEV, k), array.get(HV_OOT, k)), st, code, "Halves split at the window's midpoint · " + nTip(array.get(HV_DEVN, k), array.get(HV_OOTN, k)))
                            shown += 1
        // ---- day high / low checkpoint
        if showCk and ckK > 0 and s > 0
            for k = 0 to array.size(CK_K) - 1
                if array.get(CK_K, k) == ckK and array.get(CK_THIRD, k) == ckThird and array.get(CK_LAST, k) == ckUp
                    string atTxt = ckK == 1 ? "02:00" : ckK == 2 ? "08:00" : "12:00"
                    string lastW = array.get(NAMES, ckK - 1)
                    r := hdrRow(T, r, "━━━ DAY HIGH / LOW (from " + atTxt + ") ━━━")
                    r := noteRow(T, r, "At " + atTxt + " price was in the " + array.get(array.from("bottom third", "middle", "top third"), math.max(ckThird, 0)) + " of the day, " + lastW + " closed " + (ckUp == 1 ? "up" : "down"), "Day = from the 19:00 Asia open. 'Later' = any time until 17:00.")
                    r := subRow(T, r, "Later today", "Dev / OOT", "Status")
                    bool nh = dayHi > ckHi
                    bool nl = dayLo < ckLo
                    r := row3(T, r, "New day high > " + pxTxt(ckHi), dvo(array.get(CKH_DEV, k), array.get(CKH_OOT, k)), nh ? "Hit ✓" : "Pending", nh ? 1 : 2, nTip(array.get(CKH_DEVN, k), array.get(CKH_OOTN, k)))
                    r := row3(T, r, "New day low < " + pxTxt(ckLo), dvo(array.get(CKL_DEV, k), array.get(CKL_OOT, k)), nl ? "Hit ✓" : "Pending", nl ? 1 : 2, nTip(array.get(CKL_DEVN, k), array.get(CKL_OOTN, k)))
        r := noteRow(T, r, "Dev 2010-22 / OOT Jul 25-Nov 26 · hover for n", "Rates are historical hit rates. Dev = 2010-06 to 2022, OOT = 2025-07-10 to 2026-11-24 (never used to pick the rules).")
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "Pinescript-indicators-"))
    out = Path(ap.parse_args().out) / "Sessions" / "Session Odds - NQ Stats.txt"
    d = build_data()
    src = PINE
    for k, v in d.items():
        src = src.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{\w+\}\}", src)
    if left:
        raise SystemExit(f"unfilled placeholders: {left}")
    out.write_text(src, encoding="utf-8")
    print(f"wrote {out} ({len(src.splitlines())} lines)")


if __name__ == "__main__":
    main()
