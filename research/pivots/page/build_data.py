"""Data files for the levels playbook page, from results/play_*.csv and pwhl_*.csv.

    python3 research/pivots/page/build_data.py      # writes page/data/{levels,distance,time,next,week}.json
"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
K = ["symbol", "years", "level"]
ORDER = ["PWH", "PWL", "PDH", "PDL", "PP", "R1", "S1", "R2", "S2", "H3", "L3", "H4", "L4"]


def load(n):
    return pd.read_csv(RES / f"{n}.csv")


def write(name, rows, note):
    rows = json.loads(pd.DataFrame(rows).round(4).to_json(orient="records"))
    meta = [{"label": "Method", "value": note}]
    if name == "levels":
        meta.append({"label": "levels_playbook.py", "type": "code", "lang": "python",
                     "value": (HERE.parent / "levels_playbook.py").read_text()})
    (HERE / "data" / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, allow_nan=False))
    print(name, len(rows), (HERE / "data" / f"{name}.json").stat().st_size)


def main():
    lk, ag, tm, nx = (load("play_" + n) for n in ("likelihood", "again", "time", "next"))
    sc = load("play_scale").set_index("symbol").median_range_60d
    base = nx[nx.when == "all"].set_index(K + ["arrives"])
    t0 = tm[tm.arrives == "both"].set_index(K)
    a = ag.set_index(K)
    lv, ds, ti = [], [], []
    for _, r in lk.iterrows():
        k = (r.symbol, r.years, r.level)
        q, t = a.loc[k], t0.loc[k]
        d = dict(zip(K, k), rank=ORDER.index(r.level), days=r.days, on=r.on, no_on=1 - r.on, rth=r.rth, day=r.day,
                 rth_on=q.rth_on, n_on=q.n_on, rth_no_on=q.rth_no_on, n_no_on=q.n_no_on, median_time=t["median"],
                 by1000=t["by 10:00"], by1200=t["by 12:00"], range_pts=sc[r.symbol],
                 rth_earlier=r["rth earlier"], n_earlier=r["n earlier"], rth_fresh=r["rth fresh"], n_fresh=r["n fresh"])
        for side, p in (("below", "b_"), ("above", "a_")):
            x = base.loc[k + (side,)]
            d |= {p + "n": x.n, p + "on": x["thf0.25"], p + "back": x["bkf0.25"],
                  p + "neither": 1 - x["thf0.25"] - x["bkf0.25"], p + "close_on": x.close_through,
                  p + "close_back": x.close_back, p + "opp": x.opp_later}
        lv.append(d)
        for i, b in enumerate(("0-0.1", "0.1-0.25", "0.25-0.5", "0.5-1", "1+")):
            ds.append(dict(zip(K, k), i=i, distance=b, days=r["n " + b], rth=r["rth " + b], n_on=q["n_on " + b],
                           rth_on=q["rth_on " + b], n_no_on=q["n_no_on " + b], rth_no_on=q["rth_no_on " + b]))
        for i in range(13):
            m = 570 + 30 * i
            s = f"{m // 60:02d}:{m % 60:02d}"
            ti.append(dict(zip(K, k), slot=s, first_hit=t[s], by_then=t.get("by " + s), left=t.get("n_left " + s),
                           later=t.get("later " + s)))
    cols = {"when": "when", "n": "n", "close_through": "close_on", "close_back": "close_back", "thf0.25": "on_first",
            "bkf0.25": "back_first", "th0.1": "on10", "th0.25": "on25", "th0.5": "on50", "bk0.1": "back10",
            "bk0.25": "back25", "bk0.5": "back50", "th_max_med": "on_med", "bk_max_med": "back_med"}
    n2 = nx[K + ["arrives"] + list(cols)].rename(columns=cols)

    wk = load("pwhl_when").set_index(["symbol", "years", "side"])
    ws = load("pwhl_summary")
    ws = ws[ws.open == "all"].set_index(["symbol", "years", "side"])
    we = []
    for k, r in wk.iterrows():
        s = ws.loc[k]
        for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
            we.append(dict(symbol=k[0], years=k[1], level=k[2], day=d, i=i, first=r[d], by=r["by_" + d],
                           later=r["later_if_not_by_" + d], week_beyond=r["week_beyond_first_" + d], weeks=s.weeks,
                           taken=s.taken, closed_beyond=s.closed_beyond_if_taken, both=s.both,
                           if_day_beyond=s.week_beyond_if_day1_beyond, if_day_back=s.week_beyond_if_day1_back,
                           more_than_one=1 - s.v1, next_day=s.next_day_hit))
    src = "Counted from 1-minute futures prices to 2026-12-09. Contract-roll and holiday days are left out."
    write("levels", lv, src + " One row per market, period and level.")
    write("distance", ds, src + " Distance is from the 09:30 open to the level, in prior-day ranges.")
    write("time", ti, src + " Half hour of the first hit between 09:30 and 16:00 ET.")
    write("next", n2, src + " Moves are after the first hit bar, up to 16:00, in prior-day ranges.")
    write("week", we, src + " Weeks run Sunday 18:00 to Friday 17:00 ET.")


if __name__ == "__main__":
    main()
