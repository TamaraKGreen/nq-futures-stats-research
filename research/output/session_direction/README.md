# Session direction by where NQ opened

`python3 research/stats/session_direction.py` -> `single.csv`, `combo.csv`. NQ 1-minute, 4,018 days, 7 Jun 2010 to 9 Dec 2026.
Definitions, exclusions and column meanings are in the script's docstring. % bullish = closed above its open; n in brackets.

| Condition | IB | NY AM | AM from 09:30 | RTH |
|---|---|---|---|---|
| **All days** | 51.6% (4018) | 52.9% (4017) | 53.6% (4018) | 53.7% (4018) |
| **Open vs previous day golden pocket** | | | | |
| above | 50.0% (2035) | 52.2% (2032) | 52.5% (2035) | 52.7% (2035) |
| inside | 52.5% (316) | 55.6% (331) | 56.0% (316) | 57.9% (316) |
| below | 53.4% (1552) | 52.9% (1539) | 54.3% (1552) | 53.7% (1552) |
| **Open vs previous week golden pocket** | | | | |
| above | 51.8% (1968) | 54.0% (1951) | 54.3% (1968) | 55.0% (1968) |
| inside | 50.2% (241) | 48.5% (268) | 51.9% (241) | 53.1% (241) |
| below | 52.9% (1243) | 52.6% (1232) | 53.2% (1243) | 53.5% (1243) |
| **London vs Asia** | | | | |
| London partial up | 50.5% (1629) | 52.3% (1628) | 53.6% (1629) | 53.6% (1629) |
| London partial down | 52.7% (1194) | 53.8% (1194) | 52.9% (1194) | 52.3% (1194) |
| London engulfs Asia | 50.3% (864) | 52.7% (864) | 53.5% (864) | 55.3% (864) |
| Asia engulfs London | 56.2% (331) | 52.9% (331) | 56.5% (331) | 55.3% (331) |
| **Open vs Asia / London** | | | | |
| above both highs | 49.0% (683) | - | 50.5% (683) | 50.5% (683) |
| above London, inside Asia | 56.8% (95) | - | 54.7% (95) | 46.3% (95) |
| inside London | 50.5% (2645) | - | 53.8% (2645) | 54.5% (2645) |
| below London, inside Asia | 49.0% (145) | - | 56.6% (145) | 50.3% (145) |
| below both lows | 61.3% (450) | - | 56.0% (450) | 56.9% (450) |

`-`: at 08:00 price is inside London on 4,015 of 4,017 days, so that condition cannot split NY AM. AM from 09:30 (09:30-12:00) asks it from the cash open.

## Reading it

- **One condition separates from chance: IB after an open below both the Asia and London lows.** 61.3% bullish vs 50.4% on other days (n 450, range 57-66%, q 0.0007 across the single-condition cells).
  Dev 60% / holdout 62% / OOT 77% (OOT n only 31); above that year's IB rate in 15 of 17 years. Median move +0.12%, average loss slightly larger than average win.
  ES agrees in direction but is weaker: 56.2% (n 372) vs 51.0% on all days. By the RTH close the NQ edge is down to 56.9% vs 53.3% (not significant).
- **Golden pockets and the London / Asia pattern do not predict direction.** No cell has q < 0.10.
- **Combinations:** 517 cells with n >= 50, 33 with p < 0.05 where chance gives about 26. Only one passes: London partial up, then a 09:30 open below both lows, IB 76% bullish (n 76). It is a subset of the result above and has no OOT days.
- The conditions overlap heavily and no trading costs are included. This is a description of direction, not a tested entry.
- Periods: dev to 2022, holdout 2023 to 9 Jul 2025, OOT after. They were all looked at together here, so they show stability and are not a clean out-of-sample test.
