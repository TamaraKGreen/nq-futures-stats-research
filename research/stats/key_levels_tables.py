"""
Historic numbers for the stats tables of the Session & HTF Key Levels indicator, printed as Pine arrays.

    python3 research/stats/key_levels_tables.py

Run session_direction.py, level_hits.py and prior_hl_closes.py first (reads their CSVs). -1 = not available.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.stats import level_hits as lh

SD = ROOT / "research" / "output" / "session_direction"
CONDS = [("pd_gp", v) for v in ("above", "inside", "below")] + [("pw_gp", v) for v in ("above", "inside", "below")] + \
        [("rel", v) for v in ("London partial up", "London partial down", "London engulfs Asia", "Asia engulfs London")] + \
        [("loc", v) for v in ("above both highs", "above London, inside Asia", "inside London", "below London, inside Asia",
                              "below both lows")]
LEVELS = ["PDH", "PDL", "PWH", "PWL", "PD GP 50%", "PW GP 50%", "Asia H", "Asia L", "London H", "London L", "Midnight Open",
          "IB H", "IB L", "IB 50%", "NY AM H", "NY AM L"]


def closes_above():
    """% of hits after which RTH closes above the level, every level."""
    n, k = np.zeros((2, len(lh.LEVELS)))
    for x in lh.build("nq"):
        for start, names in lh.STARTS:
            i = int(np.searchsorted(x["mi"], start))
            for q in names:
                j = lh.LEVELS.index(q); p, o = x["p"][j], x["o"][i]
                if np.isfinite(p) and p != o and ((x["h"][i:] >= p).any() if p > o else (x["l"][i:] <= p).any()):
                    n[j] += 1; k[j] += x["c"][-1] > p
    return dict(zip(lh.LEVELS, k / n * 100))


def main():
    f = lambda name, v: print(f"var {name} = array.from({', '.join(str(int(round(z))) if z == z else '-1' for z in v)})")
    s = pd.read_csv(SD / "single.csv"); d = pd.read_csv(SD / "days.csv.gz")
    for nm, w in (("h_ib", "IB"), ("h_am", "NY AM"), ("h_rth", "RTH")):
        g = s[s.window == w].set_index(["condition", "value"]).bull
        f(nm, [d[d.window == w].bull.mean() * 100] + [g.get(c, np.nan) for c in CONDS])
    a = pd.read_csv(lh.OUT / "levels.csv").set_index("level").hit; c = closes_above()
    p = pd.read_csv(lh.OUT / "prior_hl_closes.csv").set_index(["scope", "level"])
    more = [("full day", k) for k in ("PDH", "PDL", "PWH", "PWL")] + [("full week", k) for k in ("PWH", "PWL")]
    f("h_hit", [a[k] for k in LEVELS] + [p.hit[k] for k in more])
    f("h_cls", [c[k] for k in LEVELS] + [p.hit_close_above[k] for k in more])
    q = pd.read_csv(lh.OUT / "prior_hl_pairs.csv").set_index(["scope", "pair"])
    pairs = [("RTH", "PDH / PDL"), ("full day", "PDH / PDL"), ("full week", "PWH / PWL")]
    f("h_eth", [q.either[k] for k in pairs])
    f("h_bth", [q.both[k] for k in pairs])
    b = pd.read_csv(lh.OUT / "by_side.csv").set_index(["level", "from"])
    f("h_aft", [b.sym_out["PDH", "above"], b.sym_out["Asia H", "below"], b.rejected["Midnight Open", "below"]])
    f("h_aft_rnd", [b.sym_out_base["PDH", "above"], b.sym_out_base["Asia H", "below"], b.rejected_base["Midnight Open", "below"]])


if __name__ == "__main__":
    main()
