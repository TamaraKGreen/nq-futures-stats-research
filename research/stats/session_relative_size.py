"""
Relative size: each session's range against the EARLIER sessions of the same futures day. NQ.

    python3 research/stats/session_relative_size.py

Pairs (later / earlier, same trading day; Asia 19-02, London 02-08, NY AM 08-12, NY PM 12-17 ET):
    London / Asia;  NY AM / London, NY AM / Asia, NY AM / overnight (Asia + London high-low together);
    NY PM / NY AM, NY PM / London, NY PM / Asia.
Ratio    later range / earlier range (points; same day, so the price level is the same and % would give the same ratio).
Shown    median and middle half of the ratio, share where the later session is bigger, the ratio in bands, and the
         ratio split by how big the EARLIER session was (its ATR third: small / normal / big, from session_profiles.py)
         - a small Asia is easy for London to outgrow, a big one is not.
Also     per hour: sessions differ in length (Asia 7 h, London 6 h, NY AM 4 h, NY PM 5 h), so the ratio of range per
         hour is given too.
Periods  dev 2010-06 -> 2022, holdout 2023 -> 2025-07-09. The OOT window (2025-07-10 ->) is NOT used: it was looked at
         once already (session_oot_check.py) and is not reopened for new questions.
Output   research/output/session_relative_size.txt and .json
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

OUT = ROOT / "research" / "output"
HOURS = {"Asia": 7, "London": 6, "NY AM": 4, "NY PM": 5, "overnight": 13}
PAIRS = [("London", "Asia"), ("NY AM", "London"), ("NY AM", "Asia"), ("NY AM", "overnight"),
         ("NY PM", "NY AM"), ("NY PM", "London"), ("NY PM", "Asia")]
BANDS = [0, 0.5, 0.75, 1, 1.5, 2, 3, np.inf]
BLAB = ["<0.5x", "0.5-0.75x", "0.75-1x", "1-1.5x", "1.5-2x", "2-3x", ">3x"]
pd.set_option("display.width", 220)


SYM = "nq"


def main():
    global SYM
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--symbol", default="nq"); SYM = ap.parse_known_args()[0].symbol
    d = pd.read_parquet(OUT / f"session_profiles_{SYM}.parquet")
    d = d[d.period.isin(["dev", "holdout"]) & (d.rng > 0)]
    w = d.pivot(index="sess", columns="name", values="rng")
    hi = d.pivot(index="sess", columns="name", values="h"); lo = d.pivot(index="sess", columns="name", values="l")
    w["overnight"] = hi[["Asia", "London"]].max(1) - lo[["Asia", "London"]].min(1)
    sz = d.pivot(index="sess", columns="name", values="size")
    on_q = w["overnight"].rolling(250, min_periods=100).apply(lambda s: (s[:-1] < s[-1]).mean(), raw=True)
    sz["overnight"] = pd.cut(on_q, [-0.01, 1 / 3, 2 / 3, 1.01], labels=["small", "normal", "big"]).astype(object)
    per = d.groupby("sess").period.first()
    txt, page = [__doc__], {"pairs": []}
    summary = []
    for later, earlier in PAIRS:
        z = pd.DataFrame({"r": w[later] / w[earlier], "esz": sz[earlier], "lsz": sz[later], "period": per}).dropna(subset=["r"])
        z["rh"] = z.r * HOURS[earlier] / HOURS[later]
        txt.append("\n" + "=" * 110 + f"\n{later} / {earlier}")
        rows, res = [], {"later": later, "earlier": earlier}
        for p_ in ["dev", "holdout"]:
            q = z[z.period == p_]
            r = {"period": p_, "n": len(q), "median x": q.r.median(), "25%": q.r.quantile(.25), "75%": q.r.quantile(.75),
                 "mean x": q.r.mean(), f"{later} bigger %": 100 * (q.r > 1).mean(), "2x+ %": 100 * (q.r >= 2).mean(),
                 "per hour median x": q.rh.median()}
            rows.append(r); res[p_] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}
            res[p_]["bands"] = (pd.cut(q.r, BANDS, labels=BLAB, right=False).value_counts(normalize=True).reindex(BLAB) * 100).round(1).tolist()
        txt.append(pd.DataFrame(rows).round(2).to_string(index=False))
        bd = pd.DataFrame({p_: res[p_]["bands"] for p_ in ["dev", "holdout"]}, index=BLAB)
        txt.append(f"\nRatio in bands (% of days):\n" + bd.T.to_string())
        g = z[z.esz.notna()].groupby(["esz", "period"]).r.agg(n="size", median="median", q25=lambda s: s.quantile(.25),
                                                              q75=lambda s: s.quantile(.75), bigger=lambda s: 100 * (s > 1).mean())
        g = g.reindex(pd.MultiIndex.from_product([["small", "normal", "big"], ["dev", "holdout"]], names=["esz", "period"]))
        txt.append(f"\nBy how big {earlier} was (its ATR third):\n" + g.round(2).to_string())
        res["by_earlier_size"] = {f"{a}|{b}": {k: (None if pd.isna(v) else round(float(v), 3)) for k, v in r.items()}
                                  for (a, b), r in g.iterrows()}
        page["pairs"].append(res)
        dv = z[z.period == "dev"]; ho = z[z.period == "holdout"]
        summary.append({"pair": f"{later} / {earlier}", "median x dev": dv.r.median(), "median x hold": ho.r.median(),
                        "middle half dev": f"{dv.r.quantile(.25):.2f}-{dv.r.quantile(.75):.2f}",
                        "later bigger % dev": 100 * (dv.r > 1).mean(), "later bigger % hold": 100 * (ho.r > 1).mean(),
                        "per hour x dev": dv.rh.median(),
                        f"median x | earlier small": dv[dv.esz == "small"].r.median(),
                        f"median x | earlier big": dv[dv.esz == "big"].r.median()})
    s = pd.DataFrame(summary)
    txt.insert(1, "\nSUMMARY (dev 2010-22 unless marked hold = 2023-25)\n" + s.round(2).to_string(index=False))
    page["summary"] = s.round(3).to_dict("records")
    (OUT / ("session_relative_size" + ("" if SYM == "nq" else "_" + SYM) + ".txt")).write_text("\n".join(txt) + "\n")
    (OUT / ("session_relative_size" + ("" if SYM == "nq" else "_" + SYM) + ".json")).write_text(json.dumps(page))
    print("\n".join(txt[1:]))


if __name__ == "__main__":
    main()
