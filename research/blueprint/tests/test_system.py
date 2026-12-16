"""Scale-out exit (system/core._scale): 3 of 5 at 1R, 2 at the runner target, stop to break-even after 1R."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.data import COST_PTS, SLIP, TICK          # noqa: E402
from system.core import _scale                         # noqa: E402
from test_engine import bars                           # noqa: E402


def test_scale_both_targets_long():
    # fill 100.25, stop 95 -> risk 5.25, 1R = 105.5, runner 110
    _, B = bars([(100, 101, 99.5, 100.5), (100.5, 106, 100, 105.8), (105.8, 111, 105, 110.5)])
    x = _scale(B, 0, 1, 95.0, 110.0, 30)
    assert x["gross"] == pytest.approx((3 * 5.25 + 2 * 9.75) / 5)
    assert x["net"] == pytest.approx(x["gross"] - COST_PTS)
    assert x["slip_n"] == 1


def test_scale_runner_stopped_at_break_even_short():
    # short: fill 99.75, stop 105 -> risk 5.25, 1R = 94.5; then back above the fill -> runner out at BE + slip
    _, B = bars([(100, 100.5, 99, 99.2), (99.2, 99.5, 94, 94.3), (94.3, 100.5, 94.2, 100.2)])
    x = _scale(B, 0, -1, 105.0, 85.0, 30)
    assert x["gross"] == pytest.approx((3 * 5.25 + 2 * (-SLIP)) / 5)
    assert x["slip_n"] == pytest.approx(1 + 2 / 5)


def test_scale_stop_first_all_legs():
    _, B = bars([(100, 106, 94, 100)])        # 1R and stop in the same bar: stop first
    x = _scale(B, 0, 1, 95.0, 110.0, 30)
    assert x["gross"] == pytest.approx(95.0 - SLIP - (100 + SLIP))
