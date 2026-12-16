"""
Build research/data/econ_calendar.csv: US scheduled releases used to tag event days.

    python3 research/scripts/build_econ_calendar.py

FOMC  scheduled meetings 2010 -> 2027 from federalreserve.gov (fomchistoricalYYYY.htm to 2020, fomccalendars.htm
      after). Unscheduled meetings and conference calls are left out (2020 has 7: the March 17-18 meeting was cancelled). The statement comes on the LAST day of the
      meeting: 14:15 ET until 2012 (12:30 on the 2011-2012 press-conference days), 14:00 ET from 2013.
NFP: added by build_nfp_dates.py (release rule + checked exceptions). CPI: not available yet (bls.gov refuses
      automated downloads and has no fixed rule).
Columns: event, date (YYYY-MM-DD, New York), time_et (HH:MM), source.
"""
import re
import sys
import urllib.request
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research" / "data" / "econ_calendar.csv"
FED = "https://www.federalreserve.gov/monetarypolicy/"
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}
ABBR = {k[:3]: v for k, v in MONTHS.items()}
# 2011-2012 meetings with a press conference: statement at 12:30
PRESS_1230 = {"2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20", "2012-09-13",
              "2012-12-12"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


def last_day(year, month_txt, days_txt):
    """'April' '27-28' -> 2010-04-28; 'April/May' or 'Apr/May' '30-1' -> 05-01."""
    months = [m.strip() for m in month_txt.split("/")]
    mon = months[-1]
    m = MONTHS.get(mon) or ABBR[mon[:3]]
    d = int(re.findall(r"\d+", days_txt)[-1])
    return pd.Timestamp(year, m, d)


def fomc():
    rows = []
    for y in range(2010, 2021):
        html = get(f"{FED}fomchistorical{y}.htm")
        for head in re.findall(r"<h5[^>]*>([^<]+?)\s+Meeting\s+-\s+\d{4}", html):
            if "unscheduled" in head or "cancelled" in head:
                continue
            words = re.findall(r"[A-Za-z]+", head)            # 'July 31-August 1' -> month = August
            rows.append(last_day(y, words[-1], head))
    html = get(f"{FED}fomccalendars.htm")
    for block in re.split(r"<h4><a[^>]*>", html)[1:]:
        y = int(re.match(r"(\d{4}) FOMC Meetings", block).group(1))
        pairs = re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<',
                           block, re.S)
        for mon, days in pairs:
            if "unscheduled" in days.lower() or "notation" in days.lower() or "call" in days.lower():
                continue
            rows.append(last_day(y, mon, days))
    d = pd.DataFrame({"date": sorted(set(rows))})
    ds = d.date.dt.strftime("%Y-%m-%d")
    d["time_et"] = ["12:30" if x in PRESS_1230 else ("14:15" if x < "2013" else "14:00") for x in ds]
    d["date"] = ds
    d["event"] = "FOMC"
    d["source"] = "federalreserve.gov"
    return d[["event", "date", "time_et", "source"]]


def main():
    cal = fomc()
    per_year = cal.groupby(cal.date.str[:4]).size()
    bad = per_year[(per_year != 8) & (per_year.index < "2027")]
    if len(bad):
        print("WARNING: years without 8 scheduled FOMC meetings:", bad.to_dict(), file=sys.stderr)
    cal.to_csv(OUT, index=False)
    print(f"wrote {OUT} ({len(cal)} rows)")
    print(per_year.to_string())


if __name__ == "__main__":
    main()
