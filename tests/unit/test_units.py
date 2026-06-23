import math

import pytest

from aeroroute_optimizer.units import kt_to_mps, m_to_nm, mps_to_kt, nm_to_m


def test_nautical_mile_round_trip() -> None:
    assert m_to_nm(nm_to_m(123.4)) == pytest.approx(123.4)


def test_knot_round_trip() -> None:
    assert mps_to_kt(kt_to_mps(250.0)) == pytest.approx(250.0)


def test_nan_is_rejected() -> None:
    with pytest.raises(ValueError):
        nm_to_m(math.nan)
