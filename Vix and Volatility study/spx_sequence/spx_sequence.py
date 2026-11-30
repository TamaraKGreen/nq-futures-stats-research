"""SPX after a -2.5% / +2.5% / -5% / +5% weekly sequence (X competition table, Nov 2026).

    python3 "Vix and Volatility study/spx_sequence/spx_sequence.py"

Data: data/vol_indexes/SPX.csv (Cboe daily SPX closes, 1975 on; source
https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv). Weekly = Friday close to Friday close.
- Exact matches of the sequence since 1975 (2008-10-31 and 2026-11-27).
- "Similar swings": four-week sum of |weekly returns| in the top 3% of history with the last week up; setups at
  least 4 weeks apart. Median forward 1wk / 2wk / 1mo / 3mo (5 / 10 / 21 / 63 trading days) returns vs all days.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
c = pd.read_csv(HERE.parent / "data" / "vol_indexes" / "SPX.csv", parse_dates=["date"], index_col="date").close
w = c.resample("W-FRI").last().dropna()
wd = pd.Series(c.groupby(c.index.to_period("W-FRI")).apply(lambda x: x.index[-1]).values, index=w.index)
r = w.pct_change() * 100
s4 = r.abs().rolling(4).sum()
H = {"1wk": 5, "2wk": 10, "1mo": 21, "3mo": 63}
fwd = {k: (c.shift(-h) / c - 1) * 100 for k, h in H.items()}

exact = r[(r.shift(3) <= -2.5) & (r.shift(2) >= 2.5) & (r.shift(1) <= -5) & (r >= 5)].index
print("exact matches:", [str(x.date()) for x in exact])

keep, last = [], None
for t in map(pd.Timestamp, wd[((s4 >= s4.quantile(0.97)) & (r > 0)).fillna(False)].values):
    if t >= c.index[-1]:
        continue
    if last is None or (t - last).days >= 28:
        keep.append(t)
        last = t
rows = []
for t in keep:
    rows.append({"week_ending": t.date(), **{k: round(fwd[k].get(t, np.nan), 2) for k in H}})
tab = pd.DataFrame(rows)
print(tab.to_string(index=False))
print(f"\nsimilar swings n={len(keep)}")
for k in H:
    v = fwd[k].reindex(keep).dropna()
    b = fwd[k].dropna()
    est = c.iloc[-1] * (1 + v.median() / 100)
    print(f"{k}: median {v.median():+.2f}%  up {(v > 0).mean() * 100:.0f}%  | all days {b.mean():+.2f}%  "
          f"-> estimate {est:,.0f} from {c.iloc[-1]:,.2f}")
tab.to_csv(HERE / "similar_swings.csv", index=False)
