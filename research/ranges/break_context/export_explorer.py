"""
Export the summaries to compact JSON for the explorer page: explorer/data/<sym>_<tf>.json plus explorer/data/meta.json.
Run from the repo root after summarise.py:  python3 research/ranges/break_context/export_explorer.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "research" / "output" / "break_context"
DST = ROOT / "research" / "ranges" / "break_context" / "explorer" / "data"
DST.mkdir(parents=True, exist_ok=True)
KEYS = ["horizon", "def", "kind", "period", "context", "bucket"]
TF_ORDER = ["daily", "asia", "london", "overnight", "rth", "4h", "1h", "30m", "15m"]

BUCKET_ORDER = {
    "rel": ["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"],
    "on_rel": ["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"],
    "w_imp": ["1.0", "2.0", "3.0", "4.0", "5.0"],
    "rv": ["1.0", "2.0", "3.0", "4.0", "5.0"],
    "vix": ["<13", "13-16", "16-20", "20-25", "25-30", "30+"],
    "prev_rel": ["<0.6x", "0.6-1x", "1-1.6x", "1.6-2.2x", ">=2.2x"],
    "used": ["<25%", "25-50%", "50-75%", "75-100%", "100-150%", ">=150%"],
    "weekday": ["Mon", "Tue", "Wed", "Thu", "Fri"],
    "close_pos": ["low third", "mid third", "high third"],
    "candle": ["down", "flat", "up"],
    "pd_loc": ["below PDL", "lower half PD", "upper half PD", "above PDH"],
}


def main():
    s = pd.read_parquet(SRC / "summary.parquet")
    s["kind"] = s["kind"].fillna("baseline").replace({"null": "baseline"})
    s["bucket"] = s.bucket.astype(str)
    drop = [c for c in s.columns if c in ("hkey",)]
    metrics = [c for c in s.columns if c not in KEYS + ["symbol", "tf"] + drop]
    meta = {"metrics": metrics, "keys": KEYS, "files": {}, "horizons": {}, "buckets": BUCKET_ORDER, "width_pts": {}}
    for (sym, tf), d in s.groupby(["symbol", "tf"]):
        d = d.copy()
        vals = d[metrics].astype(float).round(4)
        rows = [list(k) + [None if not np.isfinite(v) else (round(v, 3) if abs(v) < 1000 else round(v)) for v in r]
                for k, r in zip(d[KEYS].itertuples(index=False, name=None), vals.to_numpy())]
        name = f"{sym}_{tf}.json"
        (DST / name).write_text(json.dumps({"cols": KEYS + metrics, "rows": rows}, separators=(",", ":")))
        meta["files"].setdefault(sym, []).append(tf)
        hz = d.drop_duplicates("horizon")[["hkey", "horizon"]] if "hkey" in d else d.drop_duplicates("horizon")[["horizon"]]
        order = {"h1": 0, "h2": 1, "h4": 2, "n1": 3, "n2": 4}
        meta["horizons"][f"{sym}_{tf}"] = [h for _, h in sorted(zip(hz.get("hkey", hz.horizon).map(order.get), hz.horizon))]
    # recent median width in points, to translate widths
    for sym in ("nq", "es", "gc"):
        ev = pd.read_parquet(SRC / f"events_{sym}.parquet", columns=["tf", "sess", "width", "valid_sess"])
        ev = ev[ev.valid_sess & (ev.sess > ev.sess.max() - pd.Timedelta(days=365))]
        meta["width_pts"][sym] = {str(k): round(float(v), 2) for k, v in ev.groupby("tf", observed=True).width.median().items()}
        meta["last_session"] = meta.get("last_session", {}) | {sym: str(ev.sess.max().date())}
    for sym in meta["files"]:
        meta["files"][sym] = [t for t in TF_ORDER if t in meta["files"][sym]]
    (DST / "meta.json").write_text(json.dumps(meta, separators=(",", ":")))
    sizes = sorted((p.stat().st_size for p in DST.glob("*.json")), reverse=True)
    print(f"{len(sizes)} files, largest {sizes[0] / 1e6:.2f} MB, total {sum(sizes) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
