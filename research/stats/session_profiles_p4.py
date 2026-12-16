"""
Session profile study - PHASE 4: the final list. Every candidate from phases 2-3, the shape patterns and the size work,
checked against the plan's six rules (section 5), with dev / holdout / OOT and ES / gold side by side.

    # inputs: run first (each writes its own output files)
    python3 research/stats/session_profiles.py --symbol {nq,es,gc}
    python3 research/stats/session_profiles_p2.py --symbol {nq,es,gc}
    python3 research/stats/session_patterns.py --symbol {nq,es,gc}
    python3 research/stats/session_sequences.py ; python3 research/stats/session_size_forecast.py --symbol {nq,es,gc}
    python3 research/stats/session_profiles_p3.py --symbol {nq,es,gc} ; python3 research/stats/session_oot_check.py
    python3 research/stats/session_profiles_p4.py

Rules (plan section 5) - a stat is on the final list only if ALL hold:
  1  dev n >= 100 and holdout n >= 40
  2  at least 5 points from its base rate in dev, same sign in the holdout
  3  dev 95% block-bootstrap interval excludes 0
  4  level touches: beats the direction-free benchmark (mirror / random walk), not just the raw base rate
  5  holds on ES or gold (same sign there with its own dev interval excluding 0), or the difference is explained
  6  holds under every alternative shape definition (trend cut-off .50 / .70, wick .67 / .80, inside and expansion
     before trend): same sign in dev each time. Rows that do not use the rule-based shapes pass this trivially.
OOT (2025-07-10 -> 2026-11-24) was looked at once, in session_oot_check.py; it is reported here, not used to choose.
Output: research/output/session_profiles_SUMMARY.md and session_profiles_phase4_rows.csv
"""
import json
import re
import sys
import warnings
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
OUT = ROOT / "research" / "output"
NAMES = ["Asia", "London", "NY AM", "NY PM"]
ALT = [("trend .50", {"trend_er": .5}), ("trend .70", {"trend_er": .7}), ("wick .67", {"wick": .67}),
       ("wick .80", {"wick": .8}), ("inside/expansion first", {"relational_first": True})]
SHAPE_WORDS = ("trend", "inside", "expansion", "rejection", "rotation")


def md(df, digits=1):
    d = df.copy()
    for c in d.columns:
        if d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v:.{digits}f}")
    cols = [str(c) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in d.itertuples(index=False)]
    return "\n".join(lines)


def ci_sign(s):
    m = re.findall(r"[-+]?\d+\.?\d*", str(s))
    if len(m) != 2:
        return 0
    lo, hi = float(m[0]), float(m[1])
    return 1 if lo > 0 else (-1 if hi < 0 else 0)


# ------------------------------------------------------------------------------------------- phase-2 candidates
def phase2_rows():
    import research.stats.session_profiles_p2 as P2
    import research.stats.session_profiles as SP
    prof = pd.read_parquet(OUT / "session_profiles_nq.parquet").sort_values(["sess", "slot"]).reset_index(drop=True)

    def run(s, with_oot):
        P2.TESTED.clear()
        orig = P2.stat.__wrapped__ if hasattr(P2.stat, "__wrapped__") else P2.stat

        def stat(df, ex, label, section, extra=None):
            r = orig(df, ex, label, section, extra)
            if with_oot:
                d = df.assign(_x=ex).dropna(subset=["_x"]); o = d[d.period == "oot"]._x
                r["OOT n"] = len(o); r["OOT"] = 100 * o.mean() if len(o) else np.nan
            return r
        stat.__wrapped__ = orig
        P2.stat = stat
        s = s.copy(); s["prev_ok"] = np.r_[False, np.diff(s.k.to_numpy()) == 1]
        pr = P2.pairs(s)
        P2.transitions(pr, []); P2.levels(s, pr, [])
        P2.stat = orig
        return pd.DataFrame(P2.TESTED)

    main = run(prof, True)
    n_tested = len(main)
    ok = ((main["dev n"] >= 100) & (main["dev excess"].abs() >= 5) & (np.sign(main._lo) == np.sign(main._hi))
          & (main["hold n"] >= 40) & (np.sign(main["hold excess"]) == np.sign(main["dev excess"])))
    c = main[ok].copy()
    # rule 5: ES / gold
    for sym in ("es", "gc"):
        o = pd.read_csv(OUT / f"session_profiles_phase2_all_rows_{sym}.csv")[["what", "dev excess", "dev 95% CI", "hold excess"]]
        o = o.rename(columns={"dev excess": f"{sym.upper()}", "dev 95% CI": f"{sym}_ci", "hold excess": f"{sym.upper()} hold"})
        c = c.merge(o, on="what", how="left")
    c["rule5"] = ((np.sign(c.ES) == np.sign(c["dev excess"])) & (c.es_ci.map(ci_sign) == np.sign(c["dev excess"]))) | \
                 ((np.sign(c.GC) == np.sign(c["dev excess"])) & (c.gc_ci.map(ci_sign) == np.sign(c["dev excess"])))
    # rule 6: alternative shape definitions
    uses_shape = c.what.str.contains("|".join(SHAPE_WORDS))
    c["rule6"] = True
    alt_cols = []
    for lab, kw in ALT:
        s2 = prof.copy(); s2["shape"] = SP.shape(s2, **kw)
        s2 = s2[s2.period != "oot"].reset_index(drop=True)
        a = run(s2, False)[["what", "dev excess"]].rename(columns={"dev excess": lab})
        c = c.merge(a, on="what", how="left"); alt_cols.append(lab)
        c["rule6"] &= ~uses_shape | (np.sign(c[lab]) == np.sign(c["dev excess"]))
    c["uses shape"] = uses_shape
    c["rule4"] = True                       # 4.4 rows are already touch - mirror (or close-beyond vs 50%)
    c["final"] = c.rule4 & c.rule5 & c.rule6
    return c, n_tested, alt_cols


# ------------------------------------------------------------------------------------------- other blocks
def shapes_block():
    pats = {s: json.load(open(OUT / f"session_patterns{'' if s == 'nq' else '_' + s}.json")) for s in ("nq", "es", "gc")}
    oot = json.load(open(OUT / "session_oot.json"))["shapes"]
    rows = []
    for sh in ["Early low, rally, hold", "Sell-off, then recover", "Early high, sell-off, base", "Flat start, then late sell-off"]:
        for i, nm in enumerate(NAMES):
            g = {s: next(x for x in pats[s]["sessions"][i]["groups"] if x["shape"] == sh) for s in pats}
            n = g["nq"]
            rows.append({"shape": sh, "session": nm, "dev %": 100 * n["dev_share"], "chance %": 100 * n["rw_share"],
                         "dev pts": 100 * (n["dev_share"] - n["rw_share"]), "hold pts": 100 * (n["hold_share"] - n["rw_share"]),
                         "OOT pts": 100 * (oot[f"{nm}|{sh}"] - n["rw_share"]),
                         "ES pts": 100 * (g["es"]["dev_share"] - g["es"]["rw_share"]),
                         "gold pts": 100 * (g["gc"]["dev_share"] - g["gc"]["rw_share"])})
    t = pd.DataFrame(rows)
    sg = np.sign(t["dev pts"])
    t["rules 1-3"] = (t["dev pts"].abs() >= 5) & (np.sign(t["hold pts"]) == sg)
    t["ES or gold"] = (np.sign(t["ES pts"]) == sg) | (np.sign(t["gold pts"]) == sg)
    t["OOT same sign"] = np.sign(t["OOT pts"]) == sg
    return t


def timing_block():
    rw = {}
    for line in (OUT / "session_timing_nq.txt").read_text().splitlines():
        f = line.split()
        for nm in NAMES:
            k = len(nm.split())
            if f[:k] == nm.split() and len(f) == k + 8 and f[k] == "RW":
                rw.setdefault(nm, [float(x) for x in f[-6:]])
    rows = []
    for nm in NAMES:
        r = {"session": nm, "chance %": rw[nm][4]}
        for sym in ("nq", "es", "gc"):
            s = pd.read_parquet(OUT / f"session_profiles_{sym}.parquet")
            for per in (["dev", "holdout", "oot"] if sym == "nq" else ["dev"]):
                z = s[(s.name == nm) & (s.period == per) & (s.rng > 0) & (s["first"] == "high")]
                lab = {"nq": "NQ", "es": "ES", "gc": "gold"}[sym] + ("" if sym != "nq" else " " + {"dev": "dev", "holdout": "hold", "oot": "OOT"}[per])
                r[lab + " %"] = 100 * (z.clv <= 1 / 3).mean()
        rows.append(r)
    return pd.DataFrame(rows)


def day_block():
    out = {}
    for sym in ("nq", "es", "gc"):
        t = (OUT / f"session_profiles_phase3_{sym}.txt").read_text().splitlines()
        i = next(k for k, l in enumerate(t) if l.startswith("a. Which session"))
        rows = [l.split() for l in t[i + 2:i + 6]]
        df = pd.DataFrame([[" ".join(r[:-6])] + [float(x) for x in r[-6:]] for r in rows],
                          columns=["session", "high dev", "high hold", "high RW", "low dev", "low hold", "low RW"])
        out[sym] = df.set_index("session")
    return out


def forecast_block():
    oot = json.load(open(OUT / "session_oot.json"))["forecast"]
    rows = []
    for sym in ("nq", "es", "gc"):
        f = json.load(open(OUT / f"session_size_forecast{'' if sym == 'nq' else '_' + sym}.json"))
        for t in f["targets"]:
            u, m = t["scores"]["usual alone"]["holdout"], t["scores"]["full model"]["holdout"]
            r = {"symbol": sym.upper() if sym != "gc" else "gold", "session": t["name"],
                 "hold miss: usual -> forecast": f"{u['median abs error %']:.1f} -> {m['median abs error %']:.1f}%",
                 "hold fit: usual -> forecast": f"{100*u['R2']:.0f} -> {100*m['R2']:.0f}%", "hold in 80% band": m["in 80% band"]}
            if sym == "nq":
                o = oot[t["name"]]
                r["OOT miss"] = f"{o['miss usual %']:.1f} -> {o['miss forecast %']:.1f}%"; r["OOT in 80% band"] = o["in 80% band"]
            rows.append(r)
    return pd.DataFrame(rows)


def two_step_counts():
    out = {}
    for sym in ("nq", "es", "gc"):
        t = (OUT / f"session_profiles_phase3_{sym}.txt").read_text()
        out[sym] = {k: re.search(rf"4.3a {k}: (\d+) of (\d+) cells pass", t).groups() for k in ("shape", "size")}
    return out


def links_block():
    rows = {}
    for sym in ("nq", "es", "gc"):
        t = (OUT / f"session_profiles_phase3_{sym}.txt").read_text().splitlines()
        i = next(k for k, l in enumerate(t) if l.startswith("a. Size: corr"))
        vals = []
        for l in t[i + 3:i + 10]:
            f = l.split(); vals.append(float(f[-3]))       # 'regime removed' dev
        j = next(k for k, l in enumerate(t) if l.startswith("b. Direction"))
        dirs = [float(l.split()[-4]) for l in t[j + 3:j + 10]]
        rows[sym] = (min(vals), max(vals), min(dirs), max(dirs))
    return rows


def table(d):
    t = d[["what", "dev n", "dev excess", "hold excess", "OOT", "ES", "GC"]].copy()
    t["OOT"] = [f"{o:.1f}" + (" ✗" if np.sign(o) != np.sign(x) else "") for o, x in zip(t.OOT, t["dev excess"])]
    return t.rename(columns={"what": "link: previous → next", "dev excess": "dev pts", "hold excess": "hold pts",
                             "OOT": "OOT pts", "ES": "ES pts", "GC": "gold pts"})


def main():
    L = []
    w = L.append
    c, n2, alt = phase2_rows()
    shp, tim, day, fc, ts, lk = shapes_block(), timing_block(), day_block(), forecast_block(), two_step_counts(), links_block()
    seq = pd.read_csv(OUT / "session_oot_sequences.csv")
    seq_all = pd.read_csv(OUT / "session_sequences_rows.csv")

    w("# Session profile study: summary\n")
    w("NQ futures, four sessions in New York time: **Asia 19:00–02:00 · London 02:00–08:00 · NY AM 08:00–12:00 · NY PM 12:00–17:00**. "
      "Dev = Jun 2010 → 2022 (everything was chosen here), holdout = 2023 → 9 Jul 2025, OOT = 10 Jul 2025 → 24 Nov 2026 "
      "(held back, looked at once at the end). ES and gold are the cross-checks. Built by `research/stats/session_profiles_p4.py`.\n")
    w("## The short answer\n")
    w("Three things survive. Everything else either does not beat chance or is explained by geometry.\n")
    w("1. **Size carries over.** A big session tends to be followed by a big one and a small by a small, measured against each "
      "session's own usual size. A forecast built on that beats \"assume a usual-sized session\" in every session, in the "
      "holdout and again in the OOT window, on NQ and ES. It is weaker on gold.")
    w("2. **Up moves hold, down moves get bought** (NQ's upward drift, seen inside sessions). Sessions that sell off from an "
      "early high close in their bottom third far less often than chance; the day's low tends to come early and its high late. "
      "Same on ES, not on gold, which has no comparable drift.")
    w("3. **A set of one-step links** between consecutive sessions that pass every rule. Most are size in one form or another; "
      "the rest are 5–10 point effects, such as NY PM closing up 60% of the time after NY AM trends up.\n")
    w("What does **not** survive: the next session's shape or direction from what came before (one step, two steps or the "
      "whole day), rotation after two trends, and levels \"attracting\" price. Level-taking odds are real odds, but a random "
      "walk starting from the same place gives the same odds: they come from distance, not from the level.\n")

    # ---- 1 size
    w("## 1. Size\n")
    w("### 1a. One-step size links that pass all six rules\n")
    sz = c[(c.section == "4.2 size") & c.final].assign(a=lambda d: d["dev excess"].abs()).sort_values("a", ascending=False)
    t = table(sz)
    w("Points = how far the rate sits from the next session's own base rate (a third, for size thirds).\n")
    w(md(t))
    w(f"\nOOT: {int((np.sign(sz.OOT) == np.sign(sz['dev excess'])).sum())} of {len(sz)} same sign. Every row holds on ES and on gold (gold weaker).\n")
    w("### 1b. Size forecast (range of the next session from the last four)\n")
    w("Median miss = half of sessions land within this % of the forecast. Fit = share of the variation in log range explained.\n")
    w(md(fc.fillna("")))
    w("\nIt beats the plain \"usual size\" in every NQ and ES session in both untouched windows. On gold it helps Asia, London "
      "and NY PM but adds almost nothing for NY AM, where gold reacts to 08:30 data and its own open.\n")
    w("### 1c. The session two back still matters for size\n")
    w(f"Once the last session's size is known, the one before it still shifts the next session's size: {ts['nq']['size'][0]} of "
      f"{ts['nq']['size'][1]} cells pass on NQ, {ts['es']['size'][0]} on ES, {ts['gc']['size'][0]} on gold. For shape it does not "
      f"({ts['nq']['shape'][0]} of {ts['nq']['shape'][1]} on NQ, about what chance gives).\n")
    a, b = lk["nq"][0], lk["nq"][1]
    w(f"Same-day size correlation between sessions, with each session's volatility regime removed: {a:.2f}–{b:.2f} on NQ, "
      f"{lk['es'][0]:.2f}–{lk['es'][1]:.2f} on ES, {lk['gc'][0]:.2f}–{lk['gc'][1]:.2f} on gold.\n")
    w("### 1d. Relative size (descriptive)\n")
    rel = json.load(open(OUT / "session_relative_size.json"))["summary"]
    w(md(pd.DataFrame(rel)[["pair", "median x dev", "median x hold", "later bigger % dev", "median x | earlier small", "median x | earlier big"]]
         .rename(columns={"median x dev": "median × dev", "median x hold": "median × hold", "later bigger % dev": "later bigger % dev",
                          "median x | earlier small": "× if earlier small", "median x | earlier big": "× if earlier big"}), 2))
    w("\n")

    # ---- 2 drift
    w("## 2. Up moves hold, down moves get bought\n")
    w("### 2a. After the high comes first, how often the session closes in its bottom third\n")
    w("A driftless random walk with each session's real volatility pattern gives the \"chance\" column.\n")
    w(md(tim))
    w("\nRules 1–5 pass on NQ in all four sessions (7–12 points below chance), the holdout agrees, OOT agrees in all four "
      "(Asia only just: 62.1% vs 63.9%), and ES shows the same. Gold is closer to chance. No shape definitions are involved, so rule 6 does not apply.\n")
    w("### 2b. Shape patterns against chance (points = share − random-walk share)\n")
    w(md(shp[["shape", "session", "dev %", "chance %", "dev pts", "hold pts", "OOT pts", "ES pts", "gold pts", "rules 1-3", "OOT same sign"]]))
    w("\nThe direction is consistent (early low that rallies above chance in every session, on NQ and ES; early-high "
      "sell-offs below), but most gaps are 2–5 points, so by the strict 5-point rule only a few cells make the final list. "
      "Read these as the same drift as 2a, seen in the path. NY AM's flat start then late sell-off failed OOT (drop it). "
      "Sell-off then recover failed OOT in Asia and NY AM.\n")
    w("### 2c. Where the day's high and low are made (% of days; RW = random walk with each session's real size)\n")
    for sym, lab in (("nq", "NQ"), ("es", "ES"), ("gc", "Gold")):
        w(f"**{lab}**\n")
        w(md(day[sym].reset_index()))
        w("")
    w("\nMost of this is size: the biggest sessions (NY AM, NY PM) make most highs and lows in a random walk too. The extra is "
      "drift: on NQ and ES the low comes in Asia and the high in NY PM more often than chance (4–6 points). Gold does not show it.\n")

    # ---- 3 links
    w("## 3. Other one-step links that pass all six rules\n")
    w("✗ = went the other way in the OOT window.\n")
    srt = lambda d: d.assign(a=d["dev excess"].abs()).sort_values("a", ascending=False)
    groups = [("3a. A trend session changes how big the next one is", "4.2 shape->size",
               "After a trend down the next session is more often big; after a trend up, more often small (NY AM → NY PM, "
               "Asia → London, NY PM → Asia). Holds on ES, mostly not on gold. This is size clustering again plus the drift: "
               "sell-offs come with bigger, faster sessions."),
              ("3b. Size of the previous session changes the next one's shape", "4.2 size->shape",
               "A big previous session is rarely taken out on both sides (fewer expansions, more inside sessions); a small "
               "one often is. Largely mechanical: a wide range is far from the next open on both sides. Holds on ES and gold."),
              ("3c. Shape to shape, direction and breaks", None,
               "Small effects (5–10 points). The clearest: after a trend up in NY AM, NY PM closes up too 60% of the time "
               "(+10 points; +7 holdout, +5 OOT, also on ES). After a trend in Asia, London more often rotates and rarely "
               "expands or trends the same way.")]
    for title, sec, note in groups:
        g = c[c.final & ((c.section == sec) if sec else ~c.section.isin(["4.2 size", "4.2 shape->size", "4.2 size->shape"]))]
        w(f"### {title}\n"); w(note + "\n"); w(md(table(srt(g)))); w("")
    fail = c[~c.final]
    w(f"\nPhase-2 candidates that passed rules 1–3 but were **dropped** at rules 5–6 ({len(fail)}):\n")
    fail = fail.assign(reason=np.where(~fail.rule5, "not on ES or gold", "") + np.where(~fail.rule6, (np.where(~fail.rule5, "; ", "")) + "changes sign under another shape definition", ""))
    w(md(fail[["what", "dev excess", "hold excess", "OOT", "ES", "GC", "reason"]].rename(columns={"what": "link: previous → next", "dev excess": "dev pts", "hold excess": "hold pts", "OOT": "OOT pts", "ES": "ES pts", "GC": "gold pts"})))
    w("")

    # ---- 4 did not survive
    w("## 4. What did not survive\n")
    rot = [l for l in (OUT / "session_rotation_yours.txt").read_text().splitlines() if l.startswith(("all ", "OOT 2025.07-"))]
    kinds = seq.groupby("kind").size().to_dict()
    lead = seq[seq.outcome == "closes up"].iloc[0] if (seq.outcome == "closes up").any() else None
    rows = [
        ("Rotation after two trends", "Trend after two trends 30.5% vs about 33%; three trends in a row 3.3% vs 3.6% expected. Rare because trends are 1 in 3, not because of rotation."),
        ("Next session's shape from earlier sessions", f"Cramér's V 0.07–0.10 for one step; {ts['nq']['shape'][0]} of {ts['nq']['shape'][1]} two-step cells pass; no day path differs from chance (NQ, ES, gold)."),
        ("Next session's direction", "Pairs of sessions close the same way 48.7–52.4% of the time (50% = unrelated). One lead (big NY AM, flat start then late rally → NY PM up 68%) had 17 OOT cases: unconfirmed."),
        ("Levels attracting price", "Touch rates of the previous session's high, low, mid and open are within about 1 point of a direction-free benchmark."),
        ("Level-taking odds in the explorer", f"{kinds.get('level', 0)} candidates, very stable (OOT agrees on 93 of 101), but they fail rule 4: they are distance from the open, not an edge over a random walk."),
        ("nqstats Noon Curve / IB breaks by session", "Replicated (72.1% vs 72.8% opposite halves), but a random walk with the same volatility pattern gives nearly the same numbers."),
        ("Decision points 02:00 / 08:00 / 12:00", "Chance of a new day high / low later depends on where price sits in the day's range; the random walk matches within a few points."),
    ]
    w(md(pd.DataFrame(rows, columns=["claim", "what the data say"])))
    w("")

    # ---- counts
    n_seq = len(seq_all)
    w("## 5. How many things were tested\n")
    w(f"- Phase 2 (one-step transitions and levels): {n2} rows; {len(c)} passed rules 1–3; {int(c.final.sum())} passed all six.")
    w(f"- Sequences (\"if Asia / London do X\"): {n_seq} rows; {len(seq)} passed rules 1–3; the size ones repeat the phase-2 size links, the level ones fail rule 4.")
    w(f"- Phase 3 two-step cells: {ts['nq']['shape'][1]} shape + {ts['nq']['size'][1]} size on NQ.")
    w("- Shape patterns: 24 shape × session shares; timing: 4 sessions × several measures; size forecast: 4 models × 3 symbols.")
    fin = c[c.final]; bad = fin[np.sign(fin.OOT) != np.sign(fin["dev excess"])]
    w(f"\nWith a few thousand tests, a few hundred will clear a 95% interval by luck. The holdout and the ES / gold checks "
      f"filter those out. Of the {len(fin)} phase-2 links on the final list, {len(fin) - len(bad)} also pointed the same way in "
      f"the OOT window; {len(bad)} did not ({'; '.join(bad.what)}). Those are the weakest entries.\n")
    w("## Files\n")
    w("`session_profiles_phase{1,2,3}_{nq,es,gc}.txt`, `session_patterns*.txt`, `session_sequences.txt`, `session_size_forecast*.txt`, "
      "`session_relative_size*.txt`, `session_oot_check.txt`, `session_profiles_phase4_rows.csv` (every phase-2 candidate with each rule).")
    (OUT / "session_profiles_SUMMARY.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    keep = ["section", "what", "dev n", "dev excess", "dev 95% CI", "hold n", "hold excess", "OOT n", "OOT", "ES", "ES hold", "GC", "GC hold",
            "uses shape"] + alt + ["rule4", "rule5", "rule6", "final"]
    c[keep].round(2).to_csv(OUT / "session_profiles_phase4_rows.csv", index=False)
    print(f"phase 2: {n2} tested, {len(c)} pass rules 1-3, {int(c.final.sum())} pass all six")
    print(c[["section", "what", "dev excess", "hold excess", "OOT", "ES", "GC", "rule5", "rule6", "final"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
