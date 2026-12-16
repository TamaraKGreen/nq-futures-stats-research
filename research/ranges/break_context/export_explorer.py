"""
Export summaries, importance and pairs to compact JSON for the explorer page (explorer/data/):
  Data files are gzip-compressed JSON stored as base64 text (.gzb64.txt): the artifact host serves text types only
  and caps a version at 256 MiB; plain JSON would be ~490 MiB, gzip + base64 is ~200 MB.
  <sym>_<tf>.gzb64.txt          full measures for actual (all years) and baseline; key measures for 2010-21 / 2022-26
  <sym>_<tf>_s<HHMM>.gzb64.txt  the same for one time-of-day slot (15m-4h), full sample
  <sym>_<tf>_pairs.gzb64.txt    two-way splits of the most informative variables
  meta.json              labels, bucket order, horizons, importance ranking, recent widths
Run from the repo root after summarise.py and rank.py:  python3 research/ranges/break_context/export_explorer.py
"""
import base64
import gzip
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np
import pandas as pd

from research.ranges.break_context.context3 import ORDER3

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "research" / "output" / "break_context"
DST = ROOT / "research" / "ranges" / "break_context" / "explorer" / "data"
DST.mkdir(parents=True, exist_ok=True)
KEYS = ["horizon", "def", "context", "bucket"]
INTRADAY = ("4h", "1h", "30m", "15m")
TF_ORDER = ["daily", "asia", "london", "overnight", "rth", "ib", "4h", "1h", "30m", "15m"]
FULL = ["n", "n_brk", "p_brk", "p_amb", "p_up", "tb_p25", "tb_p50", "tb_p75", "p_rej",
        "ext_p25", "ext_p50", "ext_p75", "ext_p90", "p_ext025", "p_ext05", "p_ext1", "p_ext2",
        "p_ext_ge0.1", "p_ext_ge0.25", "p_ext_ge0.5", "p_ext_ge0.75", "p_ext_ge1.0", "p_ext_ge1.5", "p_ext_ge2.0", "p_ext_ge3.0",
        "p_ret_edge", "p_ret_q75", "p_ret_mid", "p_ret_q25", "p_ret_far", "p_ret_open", "p_ret_close", "t_mid_p50",
        "dep_p50", "dep_p75", "dep_p90",
        "p_dep_ge0.0", "p_dep_ge0.25", "p_dep_ge0.5", "p_dep_ge0.75", "p_dep_ge1.0", "p_dep_ge1.25", "p_dep_ge1.5", "p_dep_ge2.0",
        "p_mid_first", "p_ext1_first", "p_same_bar", "p_neither", "ext_before_mid_p50", "ext_before_mid_p75",
        "dep_before_ext1_p50", "dep_before_ext1_p75", "p_both", "opp_ext_p50",
        "p_end_beyond", "p_end_inside", "p_end_far", "end_pos_p50",
        "room_w_p50", "p_lvl", "p_lvl_before_mid", "ext_past_lvl_p50", "ext_past_lvl_p75", "p_lvl_back",
        "exc_max_p50", "exc_up_p50", "exc_dn_p50", "p_up1_first", "p_dn1_first", "p_both1",
        "p_tk_hi", "p_tk_lo", "p_tk_any", "p_tk_both", "p_tk_none", "p_tk_near", "p_tk_far", "p_tk_near_only",
        "p_tk_far_only", "p_tk_far_first", "t_near_p50", "t_far_p50",
        "p_rt_go05", "p_rt_go1", "p_rt_go1_c", "p_go_noretest", "t_mfe_p25", "t_mfe_p50", "t_mfe_p75", "mfe_frac_p50",
        "p_mfe_early", "p_mfe_late", "visits_p50", "visits_p75", "visits_p90", "p_vis2", "p_vis3",
        "se_up", "se_mid", "se_ext1", "se_far", "yc_up", "yc_mid", "yc_ext1", "yc_far"]
KEYM = ["n", "n_brk", "p_brk", "p_up", "ext_p50", "p_ext1", "p_ret_mid", "p_ret_far", "dep_p50", "p_mid_first",
        "p_ext1_first", "p_both", "p_lvl", "p_lvl_back", "p_rej", "tb_p50", "exc_max_p50", "p_end_beyond",
        "p_tk_near", "p_tk_far", "p_tk_both", "p_tk_none"]
BUCKET_ORDER = {
    "rel": ["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"],
    "on_rel": ["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"],
    "vol_rel": ["<0.6x", "0.6-0.8x", "0.8-1.0x", "1.0-1.25x", "1.25-1.6x", ">=1.6x"],
    "w_imp": ["1", "2", "3", "4", "5", "1.0", "2.0", "3.0", "4.0", "5.0"], "rv": ["1.0", "2.0", "3.0", "4.0", "5.0"],
    "vix": ["<13", "13-16", "16-20", "20-25", "25-30", "30+"],
    "prev_rel": ["<0.6x", "0.6-1x", "1-1.6x", "1.6-2.2x", ">=2.2x"],
    "used": ["<25%", "25-50%", "50-75%", "75-100%", "100-150%", ">=150%"],
    "weekday": ["Mon", "Tue", "Wed", "Thu", "Fri"],
    "close_pos": ["low third", "mid third", "high third"], "candle": ["down", "flat", "up"],
    "pd_loc": ["below PDL", "lower half PD", "upper half PD", "above PDH"],
    "pw_loc": ["below PWL", "lower half PW", "upper half PW", "above PWH"],
    "pm_loc": ["below PML", "lower half PM", "upper half PM", "above PMH"],
    "on_loc": ["below ONL", "lower half ON", "upper half ON", "above ONH"],
    "asia_loc": ["below Asia L", "lower half Asia", "upper half Asia", "above Asia H"],
    "lon_loc": ["below London L", "lower half London", "upper half London", "above London H"],
    "va_loc": ["below VAL", "VA lower half", "VA upper half", "above VAH"],
    "pd_taken": ["neither taken", "PDH taken", "PDL taken", "both taken"],
    "pd_clv": ["closed low third", "closed mid third", "closed high third"],
    "day_pos": ["low third of day", "middle third", "top third of day"],
    "day_ext": ["inside day range", "made day high", "made day low", "made day high and low"],
    "open18": ["below", "above"], "open00": ["below", "above"], "openRTH": ["below", "above"], "openWk": ["below", "above"],
    "displace": ["< -1 ATR", "-1 to -0.5", "-0.5 to -0.15", "near open", "+0.15 to +0.5", "+0.5 to +1", "> +1 ATR"],
    "vwap_z": ["<-2sd", "-2 to -1sd", "-1 to 0sd", "0 to +1sd", "+1 to +2sd", ">+2sd"],
    "rvwap_z": ["<-2sd", "-2 to -1sd", "-1 to 0sd", "0 to +1sd", "+1 to +2sd", ">+2sd"],
    "ema_pos": ["below both", "between", "above both"],
    "ema20_dist": ["< -2 ATR", "-2 to -1", "-1 to -0.25", "near", "+0.25 to +1", "+1 to +2", "> +2 ATR"],
    "sma20_dist": ["< -2 ATR", "-2 to -1", "-1 to -0.25", "near", "+0.25 to +1", "+1 to +2", "> +2 ATR"],
    "ema20_slope": ["falling", "flat", "rising"], "sma50_slope": ["falling", "flat", "rising"],
    "sma_above": ["below all 3", "above 1 of 3", "above 2 of 3", "above all 3"], "sma200": ["below 200", "above 200"],
    "inside": ["inside", "outside", "higher", "lower"], "compress": ["none", "3 narrowing", "NR4", "NR7"],
    "trend10": ["down > 3 ATR", "down 1-3", "flat", "up 1-3", "up > 3 ATR"],
    "prev_brk": ["previous broke down", "previous no break", "previous broke up"],
    "brk_run": ["last 3 broke down", "mixed", "last 3 broke up"],
    "flow": ["strong sell (< -10%)", "sell (-10 to -3%)", "balanced", "buy (+3 to +10%)", "strong buy (> +10%)"],
    "vix_ts": ["< 0.85 (steep contango)", "0.85-0.92", "0.92-1.00", ">= 1.00 (inverted)"],
    "tb_rel": ["first 5% of length", "5-25%", "25-50%", "0.5-1x", "1-2x", "after 2x"],
    "speed": ["< 0.75x normal", "0.75-1.25x", "1.25-2x", "2-3x", "> 3x normal"],
    "bvol": ["< 0.75x normal", "0.75-1.25x", "1.25-2x", "2-3x", "> 3x normal"],
    "room": ["< 0.25 w", "0.25-0.5 w", "0.5-1 w", "1-2 w", ">= 2 w", "no level"],
    "room_vwap": ["< 0.25 w", "0.25-0.5 w", "0.5-1 w", "1-2 w", ">= 2 w"],
    "lvl_type": ["prior day", "prior week / month", "session high / low", "no level"],
    "htf_align": ["4h & 1h bull", "mixed", "4h & 1h bear"],
    "h4_dir": ["bull", "doji", "bear"], "h1_dir": ["bull", "doji", "bear"],
    "htf_own": ["HTF bull, range up", "HTF bull, range down", "HTF mixed", "HTF bear, range up", "HTF bear, range down"],
    "htf_side": ["break with HTF", "break against HTF", "HTF mixed"],
    "ib_rej": ["rejected", "accepted"],
    "ib_test": ["IB high rejected", "IB high accepted", "IB low rejected", "IB low accepted"],
    "h4_side": ["break with 4h", "break against 4h", "4h doji"],
    "h1_side": ["break with 1h", "break against 1h", "1h doji"],
    "other": ["other broke same side first", "other not yet broken", "other broke opposite first"],
    **ORDER3,
}


def put(name, obj):
    """Gzip-compressed JSON as base64 text (the page decodes it and inflates it with DecompressionStream);
    mtime 0 keeps the bytes reproducible."""
    raw = gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), compresslevel=9, mtime=0)
    (DST / name).write_bytes(base64.b64encode(raw))


def pack(d, cols, pct1=False):
    """pct1: proportions (p_*) to 1 decimal (slot files)."""
    v = d[cols].astype(float).to_numpy()
    p1 = [pct1 and c.startswith("p_") for c in cols]
    out = []
    for k, r in zip(d[KEYS].itertuples(index=False, name=None), v):
        out.append(list(k) + [None if not np.isfinite(x) else (round(x, 1) if q else round(x, 2) if abs(x) < 100 else round(x, 1) if abs(x) < 1e4 else round(x))
                              for x, q in zip(r, p1)])
    return out


def main():
    t0 = time.time()
    s = pd.read_parquet(SRC / "summary.parquet")
    s["kind"] = s["kind"].fillna("baseline").replace({"null": "baseline"})
    s["bucket"] = s.bucket.astype(str)
    full = [c for c in FULL if c in s]
    keym = [c for c in KEYM if c in s]
    imp = pd.read_csv(SRC / "importance.csv.gz")
    meta = {"keys": KEYS, "full": full, "key": keym, "files": {}, "horizons": {}, "buckets": BUCKET_ORDER,
            "width_pts": {}, "pairs": (SRC / "pair_contexts.txt").read_text().split()}
    order = {"h1": 0, "h2": 1, "h4": 2, "n1": 3, "n2": 4, "n3": 5}
    order_intr = {"h1": 0, "h2": 1, "h4": 2, "n3": 3, "n2": 4, "n1": 5}       # 11:00, RTH close, session end
    for (sym, tf), d in s.groupby(["symbol", "tf"]):
        js = {"full": {"cols": KEYS + full}, "key": {"cols": KEYS + keym}}
        js["full"]["real"] = pack(d[(d.kind == "real") & (d.period == "all")], full)
        js["full"]["base"] = pack(d[(d.kind == "baseline") & (d.period == "all")], full)
        js["key"]["dev"] = pack(d[(d.kind == "real") & (d.period == "dev")], keym)
        js["key"]["test"] = pack(d[(d.kind == "real") & (d.period == "test")], keym)
        im = imp[(imp.symbol == sym) & (imp.tf == tf)]
        js["imp"] = [[r.horizon, r[3], r.measure, r.context, round(r.beyond, 2), round(r.raw, 2), (round(r.holds) if r.holds == r.holds else None), int(r.n)]
                     for r in im.itertuples(index=False)]
        put(f"{sym}_{tf}.gzb64.txt", js)
        meta["files"].setdefault(sym, []).append(tf)
        hz = d.drop_duplicates("horizon")[["hkey", "horizon"]]
        o = order_intr if tf in INTRADAY else order
        meta["horizons"][f"{sym}_{tf}"] = [h for _, h in sorted(zip(hz.hkey.map(o.get), hz.horizon))]
    # time-of-day slots (15m-4h): full sample, actual and baseline, every context but time of day
    slot_cols = [c for c in full if not c.startswith(("se_", "yc_"))]      # gzip keeps the full set small
    for f in sorted(SRC.glob("summary_slots_*.csv.gz")):
        sl = pd.read_csv(f, low_memory=False)
        sl["kind"] = sl["kind"].fillna("baseline").replace({"null": "baseline"})
        sl["bucket"], sl["slot"] = sl.bucket.astype(str), sl.slot.astype(str)
        sl = sl[(sl.n > 0) & (sl.horizon != "4x")]
        for (sym, tf, slot), d in sl.groupby(["symbol", "tf", "slot"]):
            sk = slot.replace(":", "")
            js = {"full": {"cols": KEYS + slot_cols,
                           "real": pack(d[d.kind == "real"], slot_cols, True), "base": pack(d[d.kind == "baseline"], slot_cols, True)}}
            put(f"{sym}_{tf}_s{sk}.gzb64.txt", js)
            meta.setdefault("slots", {}).setdefault(f"{sym}_{tf}", []).append(slot)
            hz = d.drop_duplicates("horizon")[["hkey", "horizon"]]
            meta["horizons"][f"{sym}_{tf}_{slot}"] = [h for _, h in sorted(zip(hz.hkey.map(order_intr.get), hz.horizon))]
    for k in meta.get("slots", {}):
        meta["slots"][k] = sorted(meta["slots"][k], key=lambda x: (int(x[:2]) - 18) % 24 * 60 + int(x[3:]))
    for f in sorted(SRC.glob("pairs_*.csv.gz")):
        p = pd.read_csv(f, low_memory=False)
        p = p.rename(columns={"p_mid": "p_ret_mid", "p_far": "p_ret_far"})
        pc = [c for c in p.columns if c.startswith("p_") or c in ("n", "n_brk", "ext_p50", "dep_p50")]
        for (sym, tf), d in p.groupby(["symbol", "tf"]):
            rows = []
            for k, r in zip(d[["horizon", "def", "kind", "a_ctx", "b_ctx", "a_bucket", "b_bucket"]].astype(str).itertuples(index=False, name=None),
                            d[pc].astype(float).to_numpy()):
                rows.append(list(k) + [None if not np.isfinite(x) else round(x, 2) for x in r])
            put(f"{sym}_{tf}_pairs.gzb64.txt",
                {"cols": ["horizon", "def", "kind", "a_ctx", "b_ctx", "a_bucket", "b_bucket"] + pc, "rows": rows})
    for sym in ("nq", "es", "gc"):
        ev = pd.read_parquet(SRC / f"events_{sym}.parquet", columns=["tf", "sess", "width", "valid_sess"])
        ev = ev[ev.valid_sess & (ev.sess > ev.sess.max() - pd.Timedelta(days=365))]
        meta["width_pts"][sym] = {str(k): round(float(v), 2) for k, v in ev.groupby("tf", observed=True).width.median().items()}
        meta.setdefault("last_session", {})[sym] = str(ev.sess.max().date())
    for sym in meta["files"]:
        meta["files"][sym] = [t for t in TF_ORDER if t in meta["files"][sym]]
    (DST / "meta.json").write_text(json.dumps(meta, separators=(",", ":")))
    for f in list(DST.glob("*.gzb64.txt")) + list(DST.glob("*.json.gz")) + [f for f in DST.glob("*.json") if f.name != "meta.json"]:   # stale files
        if f.stat().st_mtime < t0:
            f.unlink()
    sizes = sorted(((p.stat().st_size, p.name) for p in DST.glob("*.*")), reverse=True)
    print(f"{len(sizes)} files, largest {sizes[0][0] / 1e6:.2f} MB ({sizes[0][1]}), total {sum(x for x, _ in sizes) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
