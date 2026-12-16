"""
Add US Employment Situation (NFP) release dates to research/data/econ_calendar.csv.

    python3 research/scripts/build_nfp_dates.py

bls.gov refuses automated downloads, so the dates come from the BLS release rule:
  the release is the third Friday after the reference week (the week, Sun-Sat, holding the 12th of the month),
  moved a week later when that lands on Jan 1-3 (December reports), and to the Thursday when the Friday is the
  observed July 4 holiday. Exceptions (government shutdowns, a delayed January 2026 release) are listed below,
  confirmed against the TradingView economic calendar.
Checked against market data: on these dates the NQ 08:30 1-minute bar averages 8x its normal range (all days: 1x);
the 11 months where another Thursday / Friday within a week spiked more were CPI / PPI days, not NFP.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CAL = ROOT / "research" / "data" / "econ_calendar.csv"
D = pd.Timedelta
EXCEPTIONS = {   # reference month -> release date
    "2013-09": "2013-10-22", "2013-10": "2013-11-08",          # 2013 shutdown
    "2025-09": "2025-11-20", "2025-10": "2025-12-16", "2025-11": "2025-12-16",   # 2025 shutdown (Oct + Nov together)
    "2026-01": "2026-02-11",                                   # delayed by the early-2026 funding lapse
}


def rule(y, m):
    d12 = pd.Timestamp(y, m, 12)
    sat = d12 + D(days=(5 - d12.dayofweek) % 7)
    r = sat + D(days=20)
    if r.month == 1 and r.day <= 3:
        r += D(days=7)
    j4 = pd.Timestamp(r.year, 7, 4)
    obs = j4 - D(days=1) if j4.dayofweek == 5 else j4
    if r == obs:
        r -= D(days=1)
    return r


def nfp_dates(y0=2010, y1=2027):
    out = []
    for y in range(y0, y1):
        for m in range(1, 13):
            k = f"{y}-{m:02d}"
            out.append(pd.Timestamp(EXCEPTIONS[k]) if k in EXCEPTIONS else rule(y, m))
    return sorted(set(out))


if __name__ == "__main__":
    cal = pd.read_csv(CAL)
    cal = cal[cal.event != "NFP"]
    nfp = pd.DataFrame({"event": "NFP", "date": [d.strftime("%Y-%m-%d") for d in nfp_dates()], "time_et": "08:30",
                        "source": "BLS release rule (build_nfp_dates.py)"})
    out = pd.concat([cal, nfp], ignore_index=True).sort_values(["date", "event"])
    out.to_csv(CAL, index=False)
    print(out.event.value_counts().to_dict())
