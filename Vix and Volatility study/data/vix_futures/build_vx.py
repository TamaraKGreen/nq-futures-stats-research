"""Combine Cboe VX (VIX futures) daily settlement files into one CSV.

    python3 "Vix and Volatility study/data/vix_futures/build_vx.py" <raw_dir>

<raw_dir>/new/YYYY-MM-DD.csv  (cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_<expiry>.csv)
<raw_dir>/arch/<M><YY>.csv    (cdn.cboe.com/resources/futures/archive/volume-and-price/CFE_<M><YY>_VX.csv, 2004-2012)

Writes Vix and Volatility study/data/vix_futures/vx_settlements.csv.gz: date, contract, expiry, settle, volume, open_interest.
- Rows with a zero settle (listed but untraded) are dropped.
- Before 2007-03-26 VX was quoted on 10x VIX; those settles are divided by 10.
- expiry = final settlement date: from the file name for current-format files (VX_<expiry>.csv); for archive files
  (all long expired) the day after the last settle. A contract trades on dates before its expiry.
"""
import glob
import os
import sys
from pathlib import Path

import pandas as pd

raw = Path(sys.argv[1])
out = Path(__file__).resolve().parent / "vx_settlements.csv.gz"
COLS = ["Trade Date", "Futures", "Open", "High", "Low", "Close", "Settle", "Change", "Total Volume", "EFP", "Open Interest"]
frames = []
for f in sorted(glob.glob(str(raw / "new" / "*.csv"))) + sorted(glob.glob(str(raw / "arch" / "*.csv"))):
    d = pd.read_csv(f, usecols=range(11), names=COLS, header=0)  # some 2004-05 rows carry a trailing comma
    d.columns = [c.strip() for c in d.columns]
    if d.empty or "Settle" not in d:
        continue
    d["date"] = pd.to_datetime(d["Trade Date"], format="mixed")
    d["settle"] = pd.to_numeric(d["Settle"], errors="coerce")
    d = d[d.settle > 0]
    if d.empty:
        continue
    d["contract"] = d["Futures"].astype(str).str.strip().iloc[-1]
    d["volume"] = pd.to_numeric(d["Total Volume"], errors="coerce")
    d["open_interest"] = pd.to_numeric(d["Open Interest"], errors="coerce")
    name = os.path.basename(f)
    exp = pd.Timestamp(name[:-4]) if "/new/" in f.replace(os.sep, "/") else d.date.max() + pd.Timedelta(days=1)
    frames.append(d[["date", "contract", "settle", "volume", "open_interest"]].assign(src=name, expiry=exp))
vx = pd.concat(frames)
vx.loc[vx.date < "2007-03-26", "settle"] /= 10.0
# one contract can appear in both sources around 2013: keep one row per (date, contract)
vx = vx.sort_values(["contract", "date", "src"]).drop_duplicates(["date", "contract"], keep="first")
vx = vx[vx.date < vx.expiry].sort_values(["date", "expiry"])
vx[["date", "contract", "expiry", "settle", "volume", "open_interest"]].to_csv(out, index=False, date_format="%Y-%m-%d")
print(f"wrote {out.name}: {len(vx):,} rows, {vx.contract.nunique()} contracts, {vx.date.min().date()} -> {vx.date.max().date()}")
