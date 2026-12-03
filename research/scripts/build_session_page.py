"""Build the session page from its template and the JSON outputs of the session scripts.

    python3 research/scripts/build_session_page.py [out.html]

Inputs (research/output/): session_patterns_template.html, session_patterns.json, session_sequences.json,
session_size_forecast.json, session_relative_size.json, session_profiles_nq.parquet (last price and ATR for defaults).
Writes research/output/session_patterns.html (and a copy to out.html if given).
"""
import json
import sys
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "research" / "output"
t = (OUT / "session_patterns_template.html").read_text()
q = json.load(open(OUT / "session_sequences.json")); q.pop("candidates", None)
f = json.load(open(OUT / "session_size_forecast.json"))
last = pd.read_parquet(OUT / "session_profiles_nq.parquet").sort_values(["sess", "slot"]).iloc[-1]
f["price"], f["atr"] = round(float(last.c)), round(float(last.atr))
h = (t.replace("__DATA__", (OUT / "session_patterns.json").read_text()).replace("__SEQ__", json.dumps(q))
      .replace("__SIZE__", json.dumps(f)).replace("__REL__", (OUT / "session_relative_size.json").read_text()))
(OUT / "session_patterns.html").write_text(h)
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(h)
print(f"built, {len(h):,} bytes")
