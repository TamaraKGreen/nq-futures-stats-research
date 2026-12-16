"""Corrected numbers for the Daily Floor Pivots indicator's two tables, NQ / ES / GC.

    python3 research/pivots/indicator_tables.py [path/to/Daily Floor Pivots.txt]

The indicator's tables were typed in from the NQ notebook (research/prior_work/notebooks/
HODLOD_IB_Time_Based_Ranges__Session_Analysis_6.ipynb, cells 23-24). That notebook skipped Mondays, didn't handle
roll days and only covered NQ 2013-2025 (see README section 2). This script recomputes each figure the tables
show with the same day handling as validate_prior.corrected(): every futures day whose session is complete and
not a roll day, levels from the previous futures day (18:00-17:00), NY RTH = the 09:30 to 16:00 1-minute bars.

Definitions (zones exactly as the indicator classifies them, default "from bottom" golden zones):
    touched          an RTH bar's high-low range contains the level
    closed beyond    RTH close (16:00 bar) beyond the level, on all days
    first touch      the first of R3..S3 touched in RTH (ties in one bar: the level nearest the RTH open);
                     % of all days, and the median minutes after 09:30 when it is that level
    golden zones     main: prior day low + 0.5..0.618 of its range; between pivots: 0.5..0.618 of the way from the
                     inner level outwards for PP-R1, R1-R2, R2-R3 and 0.382..0.5 up from the outer level for the
                     support side; touched = any RTH bar overlaps the zone
    close zones      where the RTH close sits
    highest / lowest the furthest resistance / support level touched in RTH (% of all days)
    opening zone     the indicator's zone of the RTH open (AT_PP = within 0.1% of PP first, then IN_GZ, ...)
    gap context      RTH open above the prior futures day's high / below its low / inside
The notebook's "continue / reject", "1st -> continue" and "multi-touch" rows are dropped: they measure the rest of
the day's range, not a reaction (a pivot behaves like any level at the same distance; README appendix).

Writes research/pivots/results/indicator_tables.json and, if given the indicator file, rewrites its table section.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, Market, floor_levels  # noqa: E402

LV = ["R3", "R2", "R1", "PP", "S1", "S2", "S3"]
ZONES = ["ABOVE_R3", "R2_TO_R3", "R1_TO_R2", "GZ_TO_R1", "GZ_PP_R1", "PP_TO_R1", "AT_PP", "IN_GZ",
         "PP_TO_S1", "GZ_PP_S1", "S1_TO_GZ", "S2_TO_S1", "S3_TO_S2", "BELOW_S3"]
GAPS = ["ABOVE_PREV_HIGH", "WITHIN_PREV_RANGE", "BELOW_PREV_LOW"]
NAMES = {"nq": "NQ", "es": "ES", "gc": "GC"}


def zone_of(p, x):
    """The indicator's opening-zone rule for price p and level dict x."""
    if abs(p - x["PP"]) <= x["PP"] * 0.001:
        return "AT_PP"
    if x["GZ_L"] <= p <= x["GZ_H"]:
        return "IN_GZ"
    if p > x["PP"]:
        if p >= x["R3"]:
            return "ABOVE_R3"
        if p >= x["R2"]:
            return "R2_TO_R3"
        if p >= x["R1"]:
            return "R1_TO_R2"
        if p > x["GZPR1_H"]:
            return "GZ_TO_R1"
        if p >= x["GZPR1_L"]:
            return "GZ_PP_R1"
        return "PP_TO_R1"
    if p <= x["S3"]:
        return "BELOW_S3"
    if p <= x["S2"]:
        return "S3_TO_S2"
    if p <= x["S1"]:
        return "S2_TO_S1"
    if p < x["GZPS1_L"]:
        return "S1_TO_GZ"
    if p <= x["GZPS1_H"]:
        return "GZ_PP_S1"
    return "PP_TO_S1"


def day_rows(m):
    D = m.day
    idx = np.flatnonzero(D.ok.to_numpy())
    idx = idx[idx > 0]
    pH, pL, pC = (D[k].to_numpy()[idx - 1] for k in ("H", "L", "C"))
    F = floor_levels(pH, pL, pC)[:, 2:9]               # S3, S2, S1, PP, R1, R2, R3
    rows = []
    for k, i in enumerate(idx):
        s, e = D.start.iat[i], D.end.iat[i]
        mm = m.mins[s:e]
        r = (mm >= 570) & (mm <= 960)
        if not r.any():
            continue
        h, l, c, o, t = m.h[s:e][r], m.l[s:e][r], m.c[s:e][r], m.o[s:e][r], mm[r]
        S3, S2, S1, PP, R1, R2, R3 = F[k]
        rng = pH[k] - pL[k]
        x = dict(R3=R3, R2=R2, R1=R1, PP=PP, S1=S1, S2=S2, S3=S3,
                 GZ_L=pL[k] + 0.5 * rng, GZ_H=pL[k] + 0.618 * rng,
                 GZPR1_L=PP + 0.5 * (R1 - PP), GZPR1_H=PP + 0.618 * (R1 - PP),
                 GZR1R2_L=R1 + 0.5 * (R2 - R1), GZR1R2_H=R1 + 0.618 * (R2 - R1),
                 GZR2R3_L=R2 + 0.5 * (R3 - R2), GZR2R3_H=R2 + 0.618 * (R3 - R2),
                 GZPS1_L=PP - 0.618 * (PP - S1), GZPS1_H=PP - 0.5 * (PP - S1),
                 GZS1S2_L=S1 - 0.618 * (S1 - S2), GZS1S2_H=S1 - 0.5 * (S1 - S2),
                 GZS2S3_L=S2 - 0.618 * (S2 - S3), GZS2S3_H=S2 - 0.5 * (S2 - S3))
        op, cl = o[0], c[-1]
        lv = np.array([x[n] for n in LV])
        hit = (l[:, None] <= lv) & (h[:, None] >= lv)          # bars x levels
        touched = hit.any(0)
        first, ftime = None, np.nan
        if touched.any():
            b = np.flatnonzero(hit.any(1))[0]
            cand = np.flatnonzero(hit[b])
            j = cand[np.argmin(np.abs(lv[cand] - op))]
            first, ftime = LV[j], int(t[b]) - 570
        rec = dict(date=D.index[i], op=op, cl=cl, first=first, ftime=ftime,
                   zone=zone_of(op, x),
                   gap="ABOVE_PREV_HIGH" if op > pH[k] else "BELOW_PREV_LOW" if op < pL[k] else "WITHIN_PREV_RANGE")
        for j, n in enumerate(LV):
            rec["t_" + n] = touched[j]
            if n != "PP":
                rec["c_" + n] = cl > lv[j] if n.startswith("R") else cl < lv[j]
        for g in ("GZ", "GZPR1", "GZR1R2", "GZR2R3", "GZPS1", "GZS1S2", "GZS2S3"):
            rec["t_" + g] = bool(((l <= x[g + "_H"]) & (h >= x[g + "_L"])).any())
        rec["cz_abovePP"] = cl > PP
        rec["cz_inGZ"] = x["GZ_L"] <= cl <= x["GZ_H"]
        hi = [n for n in ("R3", "R2", "R1") if rec["t_" + n]]
        lo = [n for n in ("S3", "S2", "S1") if rec["t_" + n]]
        rec["highest"] = hi[0] if hi else None
        rec["lowest"] = lo[0] if lo else None
        rows.append(rec)
    return pd.DataFrame(rows)


def pc(x):
    return f"{100 * float(np.mean(x)):.1f}%"


def hm(minutes):
    if not np.isfinite(minutes):
        return "-"
    minutes = int(round(minutes))
    return f"{minutes // 60}h {minutes % 60:02d}m" if minutes >= 60 else f"{minutes}m"


def stats(d, sym):
    out = {"days": len(d), "from": str(d.date.min().date()), "to": str(d.date.max().date())}
    out["touch"] = {n: pc(d["t_" + n]) for n in LV}
    out["close"] = {n: pc(d["c_" + n]) for n in LV if n != "PP"}
    out["first"] = {n: pc(d["first"] == n) for n in LV}
    out["first_none"] = pc(d["first"].isna())
    out["first_time"] = {n: hm(d.loc[d["first"] == n, "ftime"].median()) for n in LV}
    out["gz"] = {g: pc(d["t_" + g]) for g in ("GZ", "GZPR1", "GZR1R2", "GZR2R3", "GZPS1", "GZS1S2", "GZS2S3")}
    out["close_zone"] = {"above_PP": pc(d.cz_abovePP), "below_PP": pc(~d.cz_abovePP), "in_GZ": pc(d.cz_inGZ),
                         **{"above_" + n: pc(d["c_" + n]) for n in ("R1", "R2", "R3")},
                         **{"below_" + n: pc(d["c_" + n]) for n in ("S1", "S2", "S3")}}
    out["highest"] = {n: pc(d.highest == n) for n in ("R1", "R2", "R3")}
    out["lowest"] = {n: pc(d.lowest == n) for n in ("S1", "S2", "S3")}
    out["zone"], out["gap"] = {}, {}
    for z in ZONES:
        g = d[d.zone == z]
        out["zone"][z] = {"n": len(g), "share": pc(d.zone == z),
                          "up": pc(g.cl > g.op) if len(g) else "-", "down": pc(g.cl < g.op) if len(g) else "-",
                          "gz": pc(g.t_GZ) if len(g) else "-",
                          "touch": {n: (pc(g["t_" + n]) if len(g) else "-") for n in LV}}
    for z in GAPS:
        g = d[d.gap == z]
        out["gap"][z] = {"n": len(g), "share": pc(d.gap == z), "up": pc(g.cl > g.op), "gz": pc(g.t_GZ),
                         "touch": {n: pc(g["t_" + n]) for n in LV}}
    return out


# ---------------------------------------------------------------- Pine generation
def q(s):
    return '"' + s.replace('"', "'") + '"'


def pick(S, f):
    """Pine expression choosing the per-symbol string."""
    return f"f_pick({q(f(S['nq']))}, {q(f(S['es']))}, {q(f(S['gc']))})"


def cell(tab, col, row, txt, size, hdr=False, align="center", bg=None):
    """Pine call to one of the helper functions f_hd / f_lt / f_ct / f_bg defined in the generated code."""
    if bg:
        return f"f_bg({tab}, {col}, {row}, {txt}, {size}, {bg})"
    fn = "f_hd" if hdr else "f_lt" if align == "left" else "f_ct"
    return f"{fn}({tab}, {col}, {row}, {txt}, {size})"


def pine(S):
    T, R, Z = "overall_t", "overall_row", "overall_table_size"
    CT, CR, CZ = "context_t", "context_row", "context_table_size"
    I1, I2, I3 = " " * 4, " " * 8, " " * 12
    L = []
    a = L.append

    def hdr_levels(tab, row, size, ind, first=""):
        a(ind + cell(tab, 0, row, q(first), size, hdr=True, align="left"))
        for j, n in enumerate(LV):
            a(ind + cell(tab, j + 1, row, q(n), size, hdr=True))
        a(f"{ind}{row} += 1")

    def merged(tab, row, size, ind, txt, hdr=False, bg=None, align="center"):
        a(f"{ind}table.merge_cells({tab}, 0, {row}, 7, {row})")
        a(ind + cell(tab, 0, row, txt, size, hdr=hdr, bg=bg, align=align))
        a(f"{ind}{row} += 1")

    a("// ==================================================================================")
    a("// TABLE 1: OVERALL STATISTICS")
    a("// Numbers from research/pivots/indicator_tables.py in nq-futures-stats-research (corrected: Mondays")
    a("// included, roll days and partial sessions out, NY RTH 09:30-16:00, levels from the prior futures day).")
    a("// Shown for NQ / MNQ, ES / MES and GC / MGC; other symbols get no statistics.")
    a("// ==================================================================================")
    a("")
    a('stat_set = syminfo.root == "NQ" or syminfo.root == "MNQ" ? 0 : syminfo.root == "ES" or syminfo.root == "MES" ? 1 : '
      'syminfo.root == "GC" or syminfo.root == "MGC" ? 2 : -1')
    a("f_pick(string nq, string es, string gc) => stat_set == 0 ? nq : stat_set == 1 ? es : stat_set == 2 ? gc : \"-\"")
    for fn, bgc, tc, al in (("f_hd", "t_bg_header", "t_text_header", "center"), ("f_lt", "t_bg_cell", "t_text_cell", "left"),
                            ("f_ct", "t_bg_cell", "t_text_cell", "center")):
        a(f"{fn}(table t, int c, int r, string s, string sz) => table.cell(t, c, r, s, bgcolor = {bgc}, "
          f"text_color = {tc}, text_halign = text.align_{al}, text_size = sz)")
    a("f_bg(table t, int c, int r, string s, string sz, color b) => table.cell(t, c, r, s, bgcolor = b, "
      "text_color = t_text_cell, text_halign = text.align_center, text_size = sz)")
    a("")
    a("overall_row_count = 1")
    for flag, n in (("overall_show_current", 3), ("overall_show_touch_close", 3), ("overall_show_continue_reject", 1),
                    ("overall_show_first_touch", 3), ("overall_show_gz", 4), ("overall_show_close_dist", 3),
                    ("overall_show_highest_lowest", 3)):
        a(f"if {flag}\n    overall_row_count += {n}")
    a("")
    a("var table overall_t = table.new(position = overall_pos, columns = 8, rows = overall_row_count, bgcolor = t_bg_cell, "
      "frame_color = t_border, frame_width = 1, border_color = t_border, border_width = 1)")
    a("")
    a("if barstate.islast and overall_table_show")
    a(f"{I1}{R} = 0")
    title = pick(S, lambda s: f"RTH PIVOT STATISTICS · {s['sym']} {s['from'][:4]}-{s['to'][:4]} ({s['days']:,} days)")
    a(f"{I1}table.merge_cells({T}, 0, {R}, 7, {R})")
    a(I1 + cell(T, 0, R, f'stat_set < 0 ? "Statistics cover NQ, ES and GC futures only" : {title}', Z, hdr=True))
    a(f"{I1}{R} += 1")
    a("")
    a("    if overall_show_current")
    a('        open_label = look_back == 1 ? "Open (Current):" : "Open (Previous):"')
    for lab, val in (("open_label", 'na(opening_zone) ? "N/A" : opening_zone'), ('"Now:"', "current_zone"),
                     ('"Direction:"', "session_direction")):
        a(f"{I2}table.merge_cells({T}, 0, {R}, 1, {R})")
        a(I2 + cell(T, 0, R, lab, Z, align="left"))
        a(f"{I2}table.merge_cells({T}, 2, {R}, 7, {R})")
        a(I2 + cell(T, 2, R, val, Z, align="left"))
        a(f"{I2}{R} += 1")
    a("")
    a("    if overall_show_touch_close")
    hdr_levels(T, R, Z, I2)
    a(I2 + cell(T, 0, R, q("Touch %"), Z, align="left"))
    for j, n in enumerate(LV):
        a(I2 + cell(T, j + 1, R, pick(S, lambda s, n=n: s["touch"][n]), Z))
    a(f"{I2}{R} += 1")
    a(I2 + cell(T, 0, R, q("Close beyond %"), Z, align="left"))
    for j, n in enumerate(LV):
        a(I2 + cell(T, j + 1, R, q("-") if n == "PP" else pick(S, lambda s, n=n: s["close"][n]), Z))
    a(f"{I2}{R} += 1")
    a("")
    a("    if overall_show_continue_reject")
    merged(T, R, Z, I2, q("Reaching a pivot isn't a reaction: price behaves at a pivot as at any level the same distance away"))
    a("")
    a("    if overall_show_first_touch")
    hdr_levels(T, R, Z, I2)
    a(I2 + cell(T, 0, R, q("1st touch %"), Z, align="left"))
    for j, n in enumerate(LV):
        a(I2 + cell(T, j + 1, R, pick(S, lambda s, n=n: s["first"][n]), Z))
    a(f"{I2}{R} += 1")
    a(I2 + cell(T, 0, R, q("Median time"), Z, align="left"))
    for j, n in enumerate(LV):
        a(I2 + cell(T, j + 1, R, pick(S, lambda s, n=n: s["first_time"][n]), Z))
    a(f"{I2}{R} += 1")
    a("")
    a("    if overall_show_gz")
    merged(T, R, Z, I2, q("GOLDEN ZONE TOUCH RATES (RTH)"), hdr=True)
    a(f"{I2}table.merge_cells({T}, 1, {R}, 7, {R})")
    a(I2 + cell(T, 0, R, q("Main GZ"), Z, align="left"))
    a(I2 + cell(T, 1, R, pick(S, lambda s: s["gz"]["GZ"] + " of days"), Z, align="left"))
    a(f"{I2}{R} += 1")
    pairs = [("PP-R1", "GZPR1"), ("PP-S1", "GZPS1"), ("R1-R2", "GZR1R2"), ("S1-S2", "GZS1S2"),
             ("R2-R3", "GZR2R3"), ("S2-S3", "GZS2S3")]
    for row in (pairs[:3], pairs[3:]):
        a(I2 + cell(T, 0, R, q("Inter-pivot"), Z, align="left"))
        for j, (lab, key) in enumerate(row):
            a(I2 + cell(T, 1 + 2 * j, R, q(lab), Z))
            a(I2 + cell(T, 2 + 2 * j, R, pick(S, lambda s, key=key: s["gz"][key]), Z))
        a(I2 + cell(T, 7, R, q(""), Z))
        a(f"{I2}{R} += 1")
    a("")
    a("    if overall_show_close_dist")
    merged(T, R, Z, I2, q("RTH CLOSE DISTRIBUTION"), hdr=True)
    for row in ((("Above PP", "above_PP"), ("Above R1", "above_R1"), ("Above R2", "above_R2"), ("Above R3", "above_R3")),
                (("Below PP", "below_PP"), ("Below S1", "below_S1"), ("Below S2", "below_S2"), ("In GZ", "in_GZ"))):
        for j, (lab, key) in enumerate(row):
            a(I2 + cell(T, 2 * j, R, q(lab), Z, align="left"))
            a(I2 + cell(T, 2 * j + 1, R, pick(S, lambda s, key=key: s["close_zone"][key]), Z))
        a(f"{I2}{R} += 1")
    a("")
    a("    if overall_show_highest_lowest")
    merged(T, R, Z, I2, q("FURTHEST LEVEL TOUCHED IN RTH (% of days)"), hdr=True)
    for lab, key, names in (("Highest", "highest", ("R1", "R2", "R3")), ("Lowest", "lowest", ("S1", "S2", "S3"))):
        a(I2 + cell(T, 0, R, q(lab), Z, align="left"))
        for j, n in enumerate(names):
            a(I2 + cell(T, 1 + 2 * j, R, q(n), Z))
            a(I2 + cell(T, 2 + 2 * j, R, pick(S, lambda s, key=key, n=n: s[key][n]), Z))
        a(I2 + cell(T, 7, R, q(""), Z))
        a(f"{I2}{R} += 1")
    a("")
    a("// ==================================================================================")
    a("// TABLE 2: CONTEXT STATISTICS")
    a("// ==================================================================================")
    a("")
    a("context_row_count = 1")
    a("if context_show_current_zone\n    context_row_count += 1")
    a("if context_show_zone_stats\n    context_row_count += 3")
    a("if context_show_gap_context\n    context_row_count += 4")
    a("")
    a("var table context_t = table.new(position = context_pos, columns = 8, rows = context_row_count, bgcolor = t_bg_cell, "
      "frame_color = t_border, frame_width = 1, border_color = t_border, border_width = 1)")
    a("")
    a("if barstate.islast and context_table_show")
    a(f"{I1}{CR} = 0")
    merged(CT, CR, CZ, I1, q("CONTEXT STATISTICS (RTH)"), hdr=True)
    a("")
    a("    if context_show_current_zone")
    a('        zone_display = na(opening_zone) ? "N/A" : opening_zone')
    merged(CT, CR, CZ, I2, '"OPENING ZONE: " + zone_display', bg="color.new(color.blue, 90)")
    a("")
    a("    if context_show_zone_stats and not na(opening_zone) and stat_set >= 0")
    for k, z in enumerate(ZONES):
        a(f"{I2}{'if' if k == 0 else 'else if'} opening_zone == {q(z)}")
        a(I3 + cell(CT, 0, CR, q("Days:"), CZ, align="left"))
        a(I3 + cell(CT, 1, CR, pick(S, lambda s, z=z: f"{s['zone'][z]['share']} ({s['zone'][z]['n']})"), CZ))
        a(I3 + cell(CT, 2, CR, q("Up close:"), CZ))
        a(I3 + cell(CT, 3, CR, pick(S, lambda s, z=z: s["zone"][z]["up"]), CZ))
        a(I3 + cell(CT, 4, CR, q("Down:"), CZ))
        a(I3 + cell(CT, 5, CR, pick(S, lambda s, z=z: s["zone"][z]["down"]), CZ))
        a(I3 + cell(CT, 6, CR, q("GZ:"), CZ))
        a(I3 + cell(CT, 7, CR, pick(S, lambda s, z=z: s["zone"][z]["gz"]), CZ))
        a(f"{I3}{CR} += 1")
        hdr_levels(CT, CR, CZ, I3)
        a(I3 + cell(CT, 0, CR, q("Touch %"), CZ, align="left"))
        for j, n in enumerate(LV):
            a(I3 + cell(CT, j + 1, CR, pick(S, lambda s, z=z, n=n: s["zone"][z]["touch"][n]), CZ))
        a(f"{I3}{CR} += 1")
    a("")
    a("    if context_show_gap_context and not na(gap_context) and stat_set >= 0")
    a('        gap_label = gap_context == "ABOVE_PREV_HIGH" ? "GAP UP: opened above the prior day\'s high" : '
      'gap_context == "BELOW_PREV_LOW" ? "GAP DOWN: opened below the prior day\'s low" : "NO GAP: opened inside the prior day\'s range"')
    merged(CT, CR, CZ, I2, "gap_label", bg="color.new(color.orange, 90)")
    for k, z in enumerate(GAPS):
        a(f"{I2}{'if' if k == 0 else 'else if'} gap_context == {q(z)}")
        a(I3 + cell(CT, 0, CR, q("Days:"), CZ, align="left"))
        a(I3 + cell(CT, 1, CR, pick(S, lambda s, z=z: f"{s['gap'][z]['share']} ({s['gap'][z]['n']})"), CZ))
        a(I3 + cell(CT, 2, CR, q("Up close:"), CZ))
        a(I3 + cell(CT, 3, CR, pick(S, lambda s, z=z: s["gap"][z]["up"]), CZ))
        a(I3 + cell(CT, 4, CR, q("GZ:"), CZ))
        a(I3 + cell(CT, 5, CR, pick(S, lambda s, z=z: s["gap"][z]["gz"]), CZ))
        a(I3 + cell(CT, 6, CR, q(""), CZ))
        a(I3 + cell(CT, 7, CR, q(""), CZ))
        a(f"{I3}{CR} += 1")
        hdr_levels(CT, CR, CZ, I3)
        a(I3 + cell(CT, 0, CR, q("Touch %"), CZ, align="left"))
        for j, n in enumerate(LV):
            a(I3 + cell(CT, j + 1, CR, pick(S, lambda s, z=z, n=n: s["gap"][z]["touch"][n]), CZ))
        a(f"{I3}{CR} += 1")
    return "\n".join(L) + "\n"


def main():
    S = {}
    for sym in ("nq", "es", "gc"):
        d = day_rows(Market(sym))
        S[sym] = stats(d, sym)
        S[sym]["sym"] = NAMES[sym]
        print(sym, S[sym]["days"], S[sym]["from"], S[sym]["to"], "touch", S[sym]["touch"])
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "indicator_tables.json").write_text(json.dumps(S, indent=1))
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        txt = p.read_text()
        cut = txt.index("// TABLE 1: OVERALL STATISTICS")
        cut = txt.rindex("// ====", 0, cut)
        crlf = b"\r\n" in p.read_bytes()
        out = txt[:cut] + pine(S)
        p.write_bytes((out.replace("\n", "\r\n") if crlf else out).encode())
        print("rewrote tables in", p)


if __name__ == "__main__":
    main()
